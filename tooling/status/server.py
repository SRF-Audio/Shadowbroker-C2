import json
import os
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import snapshot as snap

CACHE_SECONDS = 45


FAVICON = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'>"
    "<rect width='32' height='32' rx='6' fill='#040912'/>"
    "<circle cx='16' cy='16' r='9' fill='none' stroke='#45d8ff' stroke-width='3'/>"
    "<circle cx='16' cy='16' r='3' fill='#45d8ff'/></svg>"
)

REFRESH_SECONDS = 60


class Service:
    def __init__(self, config, client, kubernetes, refresh_seconds=REFRESH_SECONDS):
        self.config = config
        self.client = client
        self.kubernetes = kubernetes
        self.refresh_seconds = refresh_seconds
        self.lock = threading.Lock()
        self.latest = None
        self.error = None

    def deploy(self):
        namespace = self.config["namespace"]
        return snap.load("cluster").deploy_facts(
            self.kubernetes.pods(namespace),
            self.kubernetes.replicasets(namespace),
            self.kubernetes.deployments(namespace),
        )

    def compute(self):
        now = datetime.now(timezone.utc)
        snapshot = snap.build(self.client, self.deploy, self.config)
        snapshot["heartbeat_at"] = now.isoformat()
        ancestor = snap.collect.ancestry(self.client, self.config["fork"])
        rows = snap.table.build_rows(snapshot, ancestor, self.config["owner"], now)
        committed = self.committed()
        meta = {
            "generated_at": now.isoformat(),
            "warnings": [],
            "fork": self.config["fork"],
            "upstream": self.config["upstream"],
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
        except Exception as error:
            with self.lock:
                self.error = {"message": str(error), "at": datetime.now(timezone.utc).isoformat()}
            return
        with self.lock:
            self.latest = result
            self.error = None
            self.took = round(time.time() - started, 1)

    def run(self):
        while True:
            self.refresh()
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
            if self.path == "/api/status.json":
                return self.send(200, "application/json", json.dumps({"meta": meta, "rows": rows}))
            if self.path == "/api/document.json":
                return self.send(200, "application/json", render.document(rows))
            if self.path == "/":
                return self.send(200, "text/html", render.page(rows, committed, meta))
            self.send(404, "text/plain", "not found")

        def log_message(self, *args):
            return

    return Handler


def main():
    from collect import GitHub
    from cluster import Kubernetes

    config = json.loads(os.environ["STATUS_CONFIG"])
    client = GitHub(os.environ["GITHUB_TOKEN"])
    service = Service(config, client, Kubernetes())
    service.start()
    ThreadingHTTPServer(("0.0.0.0", 8080), handler(service)).serve_forever()


if __name__ == "__main__":
    main()
