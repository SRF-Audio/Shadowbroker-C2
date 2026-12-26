import hashlib
import json
import os
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
from unittest import mock

import mirror
import registry

INDEX = registry.INDEX_TYPES[0]
MANIFEST = "application/vnd.oci.image.manifest.v1+json"


def digest_of(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def make_image(label):
    config = json.dumps({"os": "linux", "architecture": label}).encode()
    layer = (label * 50).encode()
    manifest = json.dumps(
        {
            "schemaVersion": 2,
            "mediaType": MANIFEST,
            "config": {"mediaType": "application/vnd.oci.image.config.v1+json", "digest": digest_of(config), "size": len(config)},
            "layers": [{"mediaType": "application/vnd.oci.image.layer.v1.tar", "digest": digest_of(layer), "size": len(layer)}],
        }
    ).encode()
    return manifest, {digest_of(config): config, digest_of(layer): layer}


def make_index(labels):
    manifests, blobs = {}, {}
    entries = []
    for label in labels:
        body, found = make_image(label)
        manifests[digest_of(body)] = (body, MANIFEST)
        blobs.update(found)
        entries.append({"mediaType": MANIFEST, "digest": digest_of(body), "size": len(body), "platform": {"os": "linux", "architecture": label}})
    index = json.dumps({"schemaVersion": 2, "mediaType": INDEX, "manifests": entries}).encode()
    manifests[digest_of(index)] = (index, INDEX)
    return digest_of(index), manifests, blobs


def handler_class(state):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, code, body=b"", headers=None):
            self.send_response(code)
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def lookup(self):
            path = self.path.split("?")[0]
            if "/manifests/" in path:
                return "manifest", path.rsplit("/manifests/", 1)[1]
            if "/blobs/uploads/" in path or path.endswith("/blobs/uploads"):
                return "upload", ""
            return "blob", path.rsplit("/", 1)[1]

        def do_GET(self):
            if state.get("throttle", 0) > 0 and "/manifests/" in self.path:
                state["throttle"] -= 1
                return self.send(429, b"{}", {"Retry-After": "0"})
            if self.path.startswith("/token") and state.get("no_token"):
                return self.send(404, b"not json")
            if self.path.startswith("/token"):
                state["token_auth"].append(self.headers.get("Authorization"))
                return self.send(200, json.dumps({"token": "t"}).encode())
            kind, reference = self.lookup()
            if kind == "manifest":
                entry = state["manifests"].get(reference)
                if entry is None:
                    return self.send(404)
                return self.send(200, entry[0], {"Content-Type": entry[1]})
            body = state["blobs"].get(reference)
            self.send(200 if body is not None else 404, body or b"")

        do_HEAD = do_GET

        def do_POST(self):
            self.send(202, b"", {"Location": f"/v2/upload/{len(state['uploads'])}"})
            state["uploads"].append(None)

        def do_PUT(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            if "/v2/upload/" in self.path:
                wanted = self.path.split("digest=", 1)[1].replace("%3A", ":")
                if digest_of(body) != wanted:
                    return self.send(400)
                state["blobs"][wanted] = body
                return self.send(201)
            reference = self.path.rsplit("/", 1)[1]
            for item in json.loads(body).get("manifests", []):
                if item["digest"] not in state["manifests"]:
                    return self.send(404)
            state["manifests"][reference] = (body, self.headers["Content-Type"])
            state["puts"].append(reference)
            self.send(201)

    return Handler


def serve(state):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_class(state))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class MirrorCopy(unittest.TestCase):
    def setUp(self):
        self.index, manifests, blobs = make_index(["amd64", "arm64"])
        self.source = {"manifests": manifests, "blobs": blobs, "uploads": [], "puts": [], "token_auth": []}
        self.target = {"manifests": {}, "blobs": {}, "uploads": [], "puts": [], "token_auth": []}
        self.source_server = serve(self.source)
        self.target_server = serve(self.target)
        self.addCleanup(self.source_server.shutdown)
        self.addCleanup(self.target_server.shutdown)
        source_host = f"127.0.0.1:{self.source_server.server_port}"
        self.image = f"{source_host}/docker/library/node:24-alpine@{self.index}"
        self.mirror = f"127.0.0.1:{self.target_server.server_port}/owner/mirror"
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.dockerfile = os.path.join(self.directory.name, "Dockerfile")
        with open(self.dockerfile, "w", encoding="utf-8") as handle:
            handle.write(f"FROM {self.image} AS base\nFROM base AS final\n")
        patcher = mock.patch.dict(
            os.environ,
            {"REGISTRY_INSECURE": "1", "REGISTRY_USER": "user", "REGISTRY_TOKEN": "secret"},
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        allowed = mock.patch.object(mirror, "ALLOWED_SOURCES", (f"127.0.0.1:{self.source_server.server_port}/docker/library/",))
        allowed.start()
        self.addCleanup(allowed.stop)

    def run_ensure(self, *extra):
        return mirror.main(["ensure", "--mirror", self.mirror, *extra, self.dockerfile])

    def test_copy_keeps_every_digest_and_the_manifest_bytes(self):
        self.assertEqual(self.run_ensure(), 0)
        for digest, entry in self.source["manifests"].items():
            self.assertEqual(self.target["manifests"][digest], entry)
            self.assertEqual(digest_of(self.target["manifests"][digest][0]), digest)
        self.assertEqual(self.target["blobs"], self.source["blobs"])

    def test_the_source_is_read_without_credentials(self):
        self.run_ensure()
        self.assertTrue(self.source["token_auth"])
        self.assertTrue(all(value is None for value in self.source["token_auth"]))
        self.assertTrue(all(value for value in self.target["token_auth"]))

    def test_a_throttled_source_is_retried(self):
        self.source["throttle"] = 3
        self.assertEqual(self.run_ensure(), 0)
        self.assertEqual(self.target["blobs"], self.source["blobs"])

    def test_a_registry_without_a_token_endpoint_is_read_anonymously(self):
        self.source["no_token"] = True
        self.assertEqual(self.run_ensure(), 0)
        self.assertEqual(self.target["blobs"], self.source["blobs"])

    def test_a_second_run_does_not_read_the_source(self):
        self.run_ensure()
        self.source["throttle"] = 100
        self.assertEqual(self.run_ensure(), 0)

    def test_a_second_run_copies_nothing(self):
        self.run_ensure()
        before = list(self.target["puts"])
        self.run_ensure()
        self.assertEqual(self.target["puts"], before)

    def test_a_missing_blob_is_repaired(self):
        self.run_ensure()
        removed = next(iter(self.target["blobs"]))
        del self.target["blobs"][removed]
        self.run_ensure()
        self.assertIn(removed, self.target["blobs"])

    def test_check_only_fails_when_the_mirror_lacks_the_image(self):
        with self.assertRaises(SystemExit):
            self.run_ensure("--check-only")
        self.assertEqual(self.target["puts"], [])

    def test_a_source_serving_other_bytes_is_refused(self):
        digest = next(iter(self.source["blobs"]))
        self.source["blobs"][digest] = b"tampered"
        with self.assertRaises(SystemExit):
            self.run_ensure()

    def test_a_tampered_target_manifest_fails_verification(self):
        self.run_ensure()
        child = next(d for d in self.target["manifests"] if d != self.index)
        self.target["manifests"][child] = (b"{}", MANIFEST)
        with self.assertRaises(SystemExit):
            self.run_ensure("--check-only")

    def test_sources_outside_the_allowed_list_are_refused(self):
        with open(self.dockerfile, "w", encoding="utf-8") as handle:
            handle.write(f"FROM docker.io/library/node:24@{self.index}\n")
        with self.assertRaises(SystemExit):
            self.run_ensure()


class Rewrite(unittest.TestCase):
    def test_only_external_images_are_pointed_at_the_mirror(self):
        digest = "sha256:" + "a" * 64
        text = f"FROM --platform=$BUILDPLATFORM public.ecr.aws/docker/library/rust:1-bookworm@{digest} AS wasm\nFROM wasm AS last\nCOPY --from=wasm /a /b\n"
        with tempfile.TemporaryDirectory() as directory:
            source, target = os.path.join(directory, "in"), os.path.join(directory, "out")
            with open(source, "w", encoding="utf-8") as handle:
                handle.write(text)
            mirror.main(["rewrite", "--mirror", "ghcr.io/o/mirror", source, target])
            with open(target, encoding="utf-8") as handle:
                result = handle.read()
        self.assertEqual(
            result,
            f"FROM --platform=$BUILDPLATFORM ghcr.io/o/mirror/public.ecr.aws/docker/library/rust:1-bookworm@{digest} AS wasm\nFROM wasm AS last\nCOPY --from=wasm /a /b\n",
        )

    def test_the_committed_dockerfiles_rewrite_to_the_same_digests(self):
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        for name in ("backend/Dockerfile", "frontend/Dockerfile", "tooling/status/Dockerfile", "tooling/toolchain/Dockerfile"):
            with tempfile.TemporaryDirectory() as directory:
                target = os.path.join(directory, "out")
                mirror.main(["rewrite", "--mirror", "ghcr.io/o/mirror", os.path.join(root, name), target])
                with open(target, encoding="utf-8") as handle:
                    rewritten = mirror.external_images(handle.read())
            original = mirror.pinned_images([os.path.join(root, name)])
            self.assertEqual([image.split("@")[1] for image in rewritten], [image.split("@")[1] for image in original])
            self.assertTrue(all(image.startswith("ghcr.io/o/mirror/") for image in rewritten))


if __name__ == "__main__":
    unittest.main()
