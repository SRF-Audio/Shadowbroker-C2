#!/usr/bin/env python3
"""Read and retag images in an OCI registry over its HTTP API, with no container engine.

Self-hosted runners have no Docker daemon, so manifest inspection, retagging and multi-platform index
creation talk to the registry directly. Credentials come from REGISTRY_USER and REGISTRY_TOKEN; without
them the registry is read anonymously.
"""

import argparse
import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

INDEX_TYPES = (
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
)
ACCEPT = ", ".join(
    INDEX_TYPES
    + (
        "application/vnd.oci.image.manifest.v1+json",
        "application/vnd.docker.distribution.manifest.v2+json",
    )
)
REF = re.compile(r"^(?P<host>[^/]+)/(?P<repo>[^@:]+(?:/[^@:]+)*)(?::(?P<tag>[^@]+))?(?:@(?P<digest>sha256:[0-9a-f]{64}))?$")


class NoAuthRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urllib.parse.urlsplit(newurl).netloc != urllib.parse.urlsplit(req.full_url).netloc:
            new.headers.pop("Authorization", None)
        return new


OPENER = urllib.request.build_opener(NoAuthRedirect)
RETRY_CODES = (429, 500, 502, 503, 504)
ATTEMPTS = 6


def open_with_retry(request, timeout, body=None):
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return OPENER.open(request, timeout=timeout)
        except urllib.error.HTTPError as error:
            if error.code not in RETRY_CODES or attempt == ATTEMPTS or hasattr(body, "read"):
                raise
            wait = error.headers.get("Retry-After", "")
            time.sleep(min(int(wait), 120) if wait.isdigit() else attempt * 10)
        except urllib.error.URLError:
            if attempt == ATTEMPTS or hasattr(body, "read"):
                raise
            time.sleep(attempt * 10)


def parse_ref(ref):
    match = REF.match(ref)
    if not match or not (match["tag"] or match["digest"]):
        raise SystemExit(f"not an image reference with a tag or digest: {ref}")
    return match["host"], match["repo"], match["digest"] or match["tag"]


class Registry:
    def __init__(self, host, scheme="https", authenticated=True):
        self.host = host
        self.base = f"{scheme}://{host}"
        self.authenticated = authenticated
        self.tokens = {}

    def token(self, repo, push):
        key = (repo, push)
        if key in self.tokens:
            return self.tokens[key]
        scope = f"repository:{repo}:pull,push" if push else f"repository:{repo}:pull"
        query = urllib.parse.urlencode({"service": self.host, "scope": scope})
        request = urllib.request.Request(f"{self.base}/token?{query}")
        user, secret = os.environ.get("REGISTRY_USER"), os.environ.get("REGISTRY_TOKEN")
        if self.authenticated and user and secret:
            raw = base64.b64encode(f"{user}:{secret}".encode()).decode()
            request.add_header("Authorization", f"Basic {raw}")
        try:
            with open_with_retry(request, 30) as response:
                value = json.load(response)["token"]
        except (urllib.error.HTTPError, ValueError, KeyError):
            value = None
        self.tokens[key] = value
        return value

    def authorize(self, request, repo, push):
        value = self.token(repo, push)
        if value:
            request.add_header("Authorization", f"Bearer {value}")

    def request(self, method, repo, path, body=None, content_type=None, accept=None, push=False):
        request = urllib.request.Request(f"{self.base}/v2/{repo}/{path}", data=body, method=method)
        self.authorize(request, repo, push)
        if accept:
            request.add_header("Accept", accept)
        if content_type:
            request.add_header("Content-Type", content_type)
        try:
            with open_with_retry(request, 60) as response:
                return response.read(), dict(response.headers)
        except urllib.error.HTTPError as error:
            raise SystemExit(f"{method} {request.full_url}: HTTP {error.code} {error.read()[:300]!r}")

    def manifest(self, repo, reference):
        body, headers = self.request("GET", repo, f"manifests/{reference}", accept=ACCEPT)
        content_type = headers.get("Content-Type", "").split(";")[0]
        return body, content_type, "sha256:" + hashlib.sha256(body).hexdigest()

    def blob(self, repo, digest):
        body, _ = self.request("GET", repo, f"blobs/{digest}")
        return json.loads(body)

    def put_manifest(self, repo, reference, body, content_type):
        self.request("PUT", repo, f"manifests/{reference}", body=body, content_type=content_type, push=True)

    def has(self, repo, kind, reference):
        request = urllib.request.Request(f"{self.base}/v2/{repo}/{kind}/{reference}", method="HEAD")
        self.authorize(request, repo, False)
        request.add_header("Accept", ACCEPT)
        try:
            with open_with_retry(request, 60):
                return True
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return False
            raise SystemExit(f"HEAD {request.full_url}: HTTP {error.code}")

    def download_blob(self, repo, digest, target):
        request = urllib.request.Request(f"{self.base}/v2/{repo}/blobs/{digest}")
        self.authorize(request, repo, False)
        hasher = hashlib.sha256()
        size = 0
        try:
            with open_with_retry(request, 120) as response:
                while chunk := response.read(1 << 20):
                    hasher.update(chunk)
                    size += len(chunk)
                    target.write(chunk)
        except urllib.error.HTTPError as error:
            raise SystemExit(f"GET {request.full_url}: HTTP {error.code}")
        if "sha256:" + hasher.hexdigest() != digest:
            raise SystemExit(f"blob {digest} from {self.host}/{repo} hashes to sha256:{hasher.hexdigest()}")
        return size

    def upload_blob(self, repo, digest, source, size):
        start = urllib.request.Request(f"{self.base}/v2/{repo}/blobs/uploads/", data=b"", method="POST")
        self.authorize(start, repo, True)
        try:
            with open_with_retry(start, 60) as response:
                location = urllib.parse.urljoin(self.base + "/", response.headers["Location"])
        except urllib.error.HTTPError as error:
            raise SystemExit(f"POST {start.full_url}: HTTP {error.code} {error.read()[:300]!r}")
        separator = "&" if "?" in location else "?"
        finish = urllib.request.Request(
            f"{location}{separator}digest={urllib.parse.quote(digest)}", data=source, method="PUT"
        )
        self.authorize(finish, repo, True)
        finish.add_header("Content-Type", "application/octet-stream")
        finish.add_header("Content-Length", str(size))
        try:
            with open_with_retry(finish, 600, source):
                return
        except urllib.error.HTTPError as error:
            raise SystemExit(f"PUT {finish.full_url}: HTTP {error.code} {error.read()[:300]!r}")


def connect(host, authenticated=True):
    scheme = "http" if os.environ.get("REGISTRY_INSECURE") == "1" else "https"
    return Registry(host, scheme, authenticated)


def first_image_manifest(registry, repo, body, content_type):
    if content_type in INDEX_TYPES:
        child = json.loads(body)["manifests"][0]["digest"]
        body, content_type, _ = registry.manifest(repo, child)
    return json.loads(body)


def command_digest(args):
    host, repo, reference = parse_ref(args.ref)
    _, _, digest = connect(host).manifest(repo, reference)
    print(digest)


def command_label(args):
    host, repo, reference = parse_ref(args.ref)
    registry = connect(host)
    body, content_type, _ = registry.manifest(repo, reference)
    image = first_image_manifest(registry, repo, body, content_type)
    config = registry.blob(repo, image["config"]["digest"])
    value = (config.get("config", {}).get("Labels") or {}).get(args.label)
    if value:
        print(value)


def command_exists(args):
    host, repo, reference = parse_ref(args.ref)
    registry = connect(host)
    try:
        registry.manifest(repo, reference)
    except SystemExit:
        return 1
    return 0


def command_tag(args):
    host, repo, reference = parse_ref(args.ref)
    registry = connect(host)
    body, content_type, digest = registry.manifest(repo, reference)
    for tag in args.tags:
        registry.put_manifest(repo, tag, body, content_type)
    print(digest)


def command_index(args):
    host, repo, tag = parse_ref(args.image + ":placeholder")
    registry = connect(host)
    manifests = []
    for digest in args.digests:
        body, content_type, actual = registry.manifest(repo, digest)
        if actual != digest:
            raise SystemExit(f"registry returned {actual} for {digest}")
        config = registry.blob(repo, json.loads(body)["config"]["digest"])
        manifests.append(
            {
                "mediaType": content_type,
                "digest": digest,
                "size": len(body),
                "platform": {"os": config["os"], "architecture": config["architecture"]},
            }
        )
    manifests.sort(key=lambda item: (item["platform"]["os"], item["platform"]["architecture"]))
    document = json.dumps(
        {"schemaVersion": 2, "mediaType": INDEX_TYPES[0], "manifests": manifests}, separators=(",", ":")
    ).encode()
    for name in args.tags:
        registry.put_manifest(repo, name, document, INDEX_TYPES[0])
    print("sha256:" + hashlib.sha256(document).hexdigest())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, handler in (("digest", command_digest), ("exists", command_exists)):
        item = sub.add_parser(name)
        item.add_argument("ref")
        item.set_defaults(handler=handler)
    item = sub.add_parser("label")
    item.add_argument("ref")
    item.add_argument("label")
    item.set_defaults(handler=command_label)
    item = sub.add_parser("tag")
    item.add_argument("ref")
    item.add_argument("tags", nargs="+")
    item.set_defaults(handler=command_tag)
    item = sub.add_parser("index")
    item.add_argument("image")
    item.add_argument("--tag", dest="tags", action="append", required=True)
    item.add_argument("digests", nargs="+")
    item.set_defaults(handler=command_index)
    args = parser.parse_args(argv)
    return args.handler(args) or 0


if __name__ == "__main__":
    sys.exit(main())
