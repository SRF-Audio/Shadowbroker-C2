import hashlib
import io
import json
import os
import threading
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer

import registry

OCI_MANIFEST = "application/vnd.oci.image.manifest.v1+json"


def digest_of(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


class FakeRegistry(BaseHTTPRequestHandler):
    manifests = {}
    blobs = {}
    puts = []

    def log_message(self, *args):
        pass

    def send(self, code, body=b"", headers=None):
        self.send_response(code)
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/token"):
            return self.send(200, json.dumps({"token": "t"}).encode())
        name, _, reference = self.path.removeprefix("/v2/").partition("/manifests/")
        if "/blobs/" in self.path:
            digest = self.path.rsplit("/", 1)[1]
            body = self.blobs.get(digest)
            return self.send(200 if body else 404, body or b"")
        entry = self.manifests.get(reference)
        if entry is None:
            return self.send(404)
        body, content_type = entry
        self.send(200, body, {"Content-Type": content_type})

    def do_PUT(self):
        reference = self.path.rsplit("/", 1)[1]
        body = self.rfile.read(int(self.headers["Content-Length"]))
        type(self).manifests[reference] = (body, self.headers["Content-Type"])
        type(self).puts.append(reference)
        self.send(201)


class RegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), FakeRegistry)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.host = f"127.0.0.1:{cls.server.server_port}"
        os.environ["REGISTRY_INSECURE"] = "1"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        os.environ.pop("REGISTRY_INSECURE", None)

    def setUp(self):
        FakeRegistry.manifests = {}
        FakeRegistry.blobs = {}
        FakeRegistry.puts = []
        self.children = {}
        for arch in ("amd64", "arm64"):
            config = json.dumps(
                {"os": "linux", "architecture": arch, "config": {"Labels": {"org.opencontainers.image.revision": f"rev-{arch}"}}}
            ).encode()
            FakeRegistry.blobs[digest_of(config)] = config
            manifest = json.dumps({"config": {"digest": digest_of(config)}, "layers": []}).encode()
            self.children[arch] = digest_of(manifest)
            FakeRegistry.manifests[digest_of(manifest)] = (manifest, OCI_MANIFEST)

    def run_main(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = registry.main(list(argv))
        return code, out.getvalue().strip()

    def test_index_lists_every_child_with_its_platform_and_is_tagged(self):
        image = f"{self.host}/o/img"
        code, printed = self.run_main(
            "index", image, "--tag", "latest", "--tag", "sha-abc", self.children["arm64"], self.children["amd64"]
        )
        self.assertEqual(code, 0)
        body, content_type = FakeRegistry.manifests["latest"]
        self.assertEqual(printed, digest_of(body))
        self.assertEqual(content_type, "application/vnd.oci.image.index.v1+json")
        entries = json.loads(body)["manifests"]
        self.assertEqual([e["platform"]["architecture"] for e in entries], ["amd64", "arm64"])
        self.assertEqual([e["digest"] for e in entries], [self.children["amd64"], self.children["arm64"]])
        self.assertEqual(FakeRegistry.manifests["sha-abc"], FakeRegistry.manifests["latest"])

    def test_label_reads_the_first_child_of_an_index(self):
        image = f"{self.host}/o/img"
        self.run_main("index", image, "--tag", "latest", self.children["amd64"], self.children["arm64"])
        code, printed = self.run_main("label", f"{image}:latest", "org.opencontainers.image.revision")
        self.assertEqual(printed, "rev-amd64")

    def test_missing_label_prints_nothing(self):
        image = f"{self.host}/o/img"
        self.run_main("index", image, "--tag", "latest", self.children["amd64"])
        code, printed = self.run_main("label", f"{image}:latest", "no.such.label")
        self.assertEqual(printed, "")

    def test_tag_copies_the_manifest_byte_for_byte(self):
        image = f"{self.host}/o/img"
        self.run_main("index", image, "--tag", "latest", self.children["amd64"])
        code, printed = self.run_main("tag", f"{image}:latest", "1.2.3-c2.7", "sha-def")
        self.assertEqual(printed, digest_of(FakeRegistry.manifests["latest"][0]))
        self.assertEqual(FakeRegistry.manifests["1.2.3-c2.7"], FakeRegistry.manifests["latest"])

    def test_exists_is_false_for_a_missing_tag(self):
        code, _ = self.run_main("exists", f"{self.host}/o/img:nope")
        self.assertEqual(code, 1)

    def test_digest_of_a_tag(self):
        image = f"{self.host}/o/img"
        self.run_main("index", image, "--tag", "latest", self.children["amd64"])
        code, printed = self.run_main("digest", f"{image}:latest")
        self.assertEqual(printed, digest_of(FakeRegistry.manifests["latest"][0]))

    def test_reference_needs_a_tag_or_digest(self):
        with self.assertRaises(SystemExit):
            registry.parse_ref("ghcr.io/o/img")


if __name__ == "__main__":
    unittest.main()
