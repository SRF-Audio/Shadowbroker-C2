import json
import os
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import snapshot as snap

CACHE_SECONDS = 45


class Service:
    def __init__(self, config, client, kubernetes):
        self.config = config
        self.client = client
        self.kubernetes = kubernetes
        self.lock = threading.Lock()
        self.cached = None
        self.cached_at = 0.0

    def deploy(self):
        application = self.kubernetes.application(self.config["argo_namespace"], self.config["argo_app"])
        pods = self.kubernetes.pods(self.config["app_namespace"])

        def images_at(revision):
            return snap.collect.pinned_images_at(self.client, self.config["gitops"], self.config["gitops_path"], revision)

        return snap.load("cluster").deploy_facts(application, pods, images_at)

    def compute(self):
        now = datetime.now(timezone.utc)
        snapshot = snap.build(self.client, self.deploy, self.config)
        snapshot["heartbeat_at"] = now.isoformat()
        ancestor = snap.collect.ancestry(self.client, self.config["fork"])
        rows = snap.table.build_rows(snapshot, ancestor, self.config["owner"], now)
        committed = self.committed()
        return rows, committed, {"generated_at": now.isoformat(), "warnings": []}

    def committed(self):
        try:
            import base64

            data = self.client.run([f"repos/{self.config['fork']}/contents/docs/fork-status.json"])
            return json.loads(base64.b64decode(data["content"]))
        except RuntimeError:
            return None

    def current(self):
        with self.lock:
            if self.cached is None or time.time() - self.cached_at > CACHE_SECONDS:
                self.cached = self.compute()
                self.cached_at = time.time()
            return self.cached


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
            try:
                rows, committed, meta = service.current()
            except Exception as error:
                return self.send(502, "text/plain", f"sources unavailable: {error}")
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
    ThreadingHTTPServer(("0.0.0.0", 8080), handler(service)).serve_forever()


if __name__ == "__main__":
    main()
