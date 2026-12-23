import json
import os
import sys
import threading
import time
import traceback
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import project_sync
import snapshot as snap

CACHE_SECONDS = 45
SYNC_SECONDS = 300


FAVICON = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'>"
    "<rect width='32' height='32' rx='6' fill='#040912'/>"
    "<circle cx='16' cy='16' r='9' fill='none' stroke='#45d8ff' stroke-width='3'/>"
    "<circle cx='16' cy='16' r='3' fill='#45d8ff'/></svg>"
)

REFRESH_SECONDS = 60
REFRESH_ERRORS = (RuntimeError, OSError, ValueError, LookupError, TypeError, AttributeError)
CLIENT_LOG_LIMIT = 4096
CLIENT_LOG_PER_MINUTE = 30
CLIENT_FIELDS = {"event", "page_version", "server_page_version", "visible", "url", "missing", "in_tab", "in_response", "reloading", "status", "message"}


def log(event, level="info", **fields):
    record = {"ts": datetime.now(UTC).isoformat(), "level": level, "event": event, **fields}
    sys.stdout.write(json.dumps(record, default=str) + "\n")
    sys.stdout.flush()


def clean_client_report(raw):
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    return {key: (value[:300] if isinstance(value, str) else value) for key, value in data.items() if key in CLIENT_FIELDS}


class Service:
    def __init__(self, config, client, kubernetes, refresh_seconds=REFRESH_SECONDS):
        self.config = config
        self.client = client
        self.kubernetes = kubernetes
        self.refresh_seconds = refresh_seconds
        self.lock = threading.Lock()
        self.latest = None
        self.error = None
        self.client_log_minute = 0
        self.client_log_count = 0
        self.snapshot = None
        self.sync_mode = config.get("sync")
        self.sync_error = None
        self.sync_plan = None
        self.sync_at = 0.0

    def deploy(self):
        namespace = self.config["namespace"]
        return snap.load("cluster").deploy_facts(
            self.kubernetes.pods(namespace),
            self.kubernetes.replicasets(namespace),
            self.kubernetes.deployments(namespace),
        )

    def compute(self):
        now = datetime.now(UTC)
        snapshot = snap.build(self.client, self.deploy, self.config)
        snapshot["heartbeat_at"] = now.isoformat()
        self.snapshot = snapshot
        ancestor = snap.collect.ancestry(self.client, self.config["fork"])
        rows = snap.table.build_rows(snapshot, ancestor, self.config["owner"], now)
        committed = self.committed()
        meta = {
            "generated_at": now.isoformat(),
            "warnings": [],
            "fork": self.config["fork"],
            "upstream": self.config["upstream"],
            "sources": snapshot["sources"],
            "coverage": snap.table.coverage(rows, snapshot),
        }
        return rows, committed, meta

    def committed(self):
        try:
            import base64

            data = self.client.get(f"repos/{self.config['fork']}/contents/docs/fork-status.json")
            return json.loads(base64.b64decode(data["content"]))
        except RuntimeError:
            return None

    def refresh(self):
        started = time.time()
        try:
            result = self.compute()
        except REFRESH_ERRORS as error:
            with self.lock:
                self.error = {"message": str(error), "at": datetime.now(UTC).isoformat()}
            log(
                "refresh_failed",
                level="error",
                error_type=type(error).__name__,
                message=str(error),
                seconds=round(time.time() - started, 1),
                limits=dict(getattr(self.client, "limits", {})),
                traceback=traceback.format_exc(limit=8),
            )
            return
        self.client.sweep()
        with self.lock:
            self.latest = result
            self.error = None
            self.took = round(time.time() - started, 1)
        rows, _, meta = result
        log(
            "refresh_ok",
            seconds=self.took,
            rows=len(rows),
            generated_at=meta["generated_at"],
            limits=dict(getattr(self.client, "limits", {})),
        )

    def sync(self):
        if self.sync_mode not in ("write", "dry") or self.snapshot is None or time.time() - self.sync_at < SYNC_SECONDS:
            return
        with self.lock:
            latest = self.latest
        if latest is None:
            return
        self.sync_at = time.time()
        try:
            change, done = project_sync.run(self.client, self.snapshot, latest[0], self.config, datetime.now(UTC), self.sync_mode == "write")
        except REFRESH_ERRORS as error:
            with self.lock:
                self.sync_error = {"message": str(error), "at": datetime.now(UTC).isoformat()}
            log("sync_failed", level="error", error_type=type(error).__name__, message=str(error))
            return
        with self.lock:
            self.sync_error = None
            self.sync_plan = {"mode": self.sync_mode, "plan": change, "done": done}
        log("sync_ok", mode=self.sync_mode, added=len(change["add_items"]), in_project=change["items_in_project"], wanted=change["wanted_items"], left_out=change["left_out"], set=len(change["set_status"]), cleared=len(change["clear_status"]), without_status=len(change["unsorted"]), counts=change["counts"], problems=change["problems"])

    def run(self):
        while True:
            self.refresh()
            self.sync()
            time.sleep(self.refresh_seconds)

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()

    def current(self):
        with self.lock:
            if self.latest is None:
                return None
            rows, committed, meta = self.latest
            meta = dict(meta, limits=dict(self.client.limits))
            if self.error:
                meta["warnings"] = [f"Refresh failed at {self.error['at']}: {self.error['message']}. Showing data from {meta['generated_at']}."]
            if self.sync_error:
                meta["warnings"] = meta["warnings"] + [f"Project sync failed at {self.sync_error['at']}: {self.sync_error['message']}."]
            return rows, committed, meta


def handler(service):
    render = snap.load("render")

    class Handler(BaseHTTPRequestHandler):
        def send(self, status, content_type, body):
            payload = body.encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            if self.path == "/healthz":
                return self.send(200, "text/plain", "ok")
            if self.path == "/favicon.ico":
                return self.send(200, "image/svg+xml", FAVICON)
            current = service.current()
            if current is None:
                detail = service.error["message"] if service.error else "first load in progress"
                return self.send(503, "text/plain", f"no data yet: {detail}")
            rows, committed, meta = current
            if self.path == "/api/sync.json":
                with service.lock:
                    plan = service.sync_plan
                if plan is None:
                    return self.send(503, "text/plain", "no sync run yet")
                return self.send(200, "application/json", json.dumps(plan, indent=2))
            if self.path == "/api/status.json":
                return self.send(200, "application/json", json.dumps({"meta": meta, "rows": rows}))
            if self.path == "/api/document.json":
                return self.send(200, "application/json", render.document(rows))
            if self.path == "/":
                return self.send(200, "text/html", render.page(rows, committed, meta))
            self.send(404, "text/plain", "not found")

        def do_POST(self):
            if self.path != "/api/client-log":
                return self.send(404, "text/plain", "not found")
            length = int(self.headers.get("Content-Length") or 0)
            if length > CLIENT_LOG_LIMIT:
                return self.send(413, "text/plain", "too large")
            minute = int(time.time() // 60)
            with service.lock:
                if service.client_log_minute != minute:
                    service.client_log_minute = minute
                    service.client_log_count = 0
                service.client_log_count += 1
                allowed = service.client_log_count <= CLIENT_LOG_PER_MINUTE
            if not allowed:
                return self.send(429, "text/plain", "slow down")
            report = clean_client_report(self.rfile.read(length))
            if report is None:
                return self.send(400, "text/plain", "bad report")
            log(
                "client_report",
                level="warning",
                server_page_version=render.page_version(),
                user_agent=(self.headers.get("User-Agent") or "")[:200],
                client_event=report.get("event"),
                client_seen_server_version=report.get("server_page_version"),
                **{k: v for k, v in report.items() if k not in ("event", "server_page_version")},
            )
            self.send(204, "text/plain", "")

        def log_message(self, fmt, *args):
            status = args[1] if len(args) > 1 else ""
            if str(status).startswith(("4", "5")):
                log("http_error", level="warning", status=str(status), request=self.requestline)

    return Handler


def main():
    from cluster import Kubernetes
    from collect import GitHub

    config = json.loads(os.environ["STATUS_CONFIG"])
    client = GitHub(os.environ["GITHUB_TOKEN"])
    service = Service(config, client, Kubernetes())
    log("startup", page_version=snap.load("render").page_version(), fork=config["fork"], upstream=config["upstream"])
    service.start()
    ThreadingHTTPServer(("0.0.0.0", 8080), handler(service)).serve_forever()


if __name__ == "__main__":
    main()
