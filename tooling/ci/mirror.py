#!/usr/bin/env python3
"""Mirror the pinned base images of the fork's Dockerfiles into the fork's own registry namespace.

Dockerfiles keep the public reference with its digest, so anyone can build them without access to the
mirror. Fork CI builds from a rewritten copy whose registry prefix points at the mirror. The mirror holds
byte-identical manifests: every manifest is stored under the digest it has at the source, so the digest in
the Dockerfile resolves to the same content in both places. A copy is verified against both registries'
own manifests and blob lists, never by comparing text.
"""

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile

import registry

ALLOWED_SOURCES = ("public.ecr.aws/docker/library/", "mcr.microsoft.com/playwright")
PINNED = re.compile(r"@sha256:[0-9a-f]{64}$")
FROM = re.compile(r"^(FROM\s+(?:--\S+\s+)*)(\S+)(.*)$")


def default_mirror():
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "srf-audio").lower()
    return f"ghcr.io/{owner}/mirror"


def external_images(text):
    stages = set()
    images = []
    for line in text.splitlines():
        match = re.match(r"FROM\s+(?:--\S+\s+)*(\S+)(?:\s+AS\s+(\S+))?", line)
        if not match:
            continue
        if match.group(1) not in stages:
            images.append(match.group(1))
        if match.group(2):
            stages.add(match.group(2))
    return images


def check_source(image):
    if not image.startswith(ALLOWED_SOURCES):
        raise SystemExit(f"not an allowed mirror source: {image}")
    if not PINNED.search(image):
        raise SystemExit(f"not pinned by digest: {image}")


def mirror_ref(image, mirror):
    check_source(image)
    return f"{mirror}/{image}"


def pinned_images(paths):
    found = []
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            for image in external_images(handle.read()):
                if image not in found:
                    found.append(image)
    return found


def children(body, content_type):
    if content_type in registry.INDEX_TYPES:
        return [item["digest"] for item in json.loads(body)["manifests"]]
    return []


def blobs(body):
    document = json.loads(body)
    items = [document["config"]] if "config" in document else []
    return items + document.get("layers", [])


def fetch_verified(reg, repo, digest):
    body, content_type, actual = reg.manifest(repo, digest)
    if actual != digest:
        raise SystemExit(f"{reg.host}/{repo} served {actual} for {digest}")
    return body, content_type


def copy_blob(source, source_repo, target, target_repo, item):
    digest = item["digest"]
    if target.has(target_repo, "blobs", digest):
        return 0
    with tempfile.TemporaryFile() as spool:
        size = source.download_blob(source_repo, digest, spool)
        if size != item["size"]:
            raise SystemExit(f"blob {digest} is {size} bytes, manifest says {item['size']}")
        spool.seek(0)
        target.upload_blob(target_repo, digest, spool, size)
    return size


def copy_image(source, source_repo, target, target_repo, digest):
    body, content_type = fetch_verified(source, source_repo, digest)
    moved = 0
    for child in children(body, content_type):
        moved += copy_image(source, source_repo, target, target_repo, child)
    if content_type not in registry.INDEX_TYPES:
        for item in blobs(body):
            moved += copy_blob(source, source_repo, target, target_repo, item)
    if not target.has(target_repo, "manifests", digest):
        target.put_manifest(target_repo, digest, body, content_type)
    return moved


def verify_image(source, source_repo, target, target_repo, digest):
    body, content_type = fetch_verified(source, source_repo, digest)
    copied, copied_type = fetch_verified(target, target_repo, digest)
    if copied != body or copied_type != content_type:
        raise SystemExit(f"{target.host}/{target_repo}@{digest} differs from the source manifest")
    for child in children(body, content_type):
        verify_image(source, source_repo, target, target_repo, child)
    if content_type not in registry.INDEX_TYPES:
        for item in blobs(body):
            if not target.has(target_repo, "blobs", item["digest"]):
                raise SystemExit(f"{target.host}/{target_repo} is missing blob {item['digest']}")


def locate(image, mirror):
    source = registry.REF.match(image)
    target = registry.REF.match(mirror_ref(image, mirror))
    return source["host"], source["repo"], target["host"], target["repo"], source["digest"], source["tag"] or "latest"


def command_ensure(args):
    mirror = args.mirror or default_mirror()
    for image in pinned_images(args.dockerfiles):
        source_host, source_repo, target_host, target_repo, digest, tag = locate(image, mirror)
        source = registry.connect(source_host, authenticated=False)
        target = registry.connect(target_host)
        if args.check_only:
            verify_image(source, source_repo, target, target_repo, digest)
            print(f"verified {image}")
            continue
        try:
            verify_image(source, source_repo, target, target_repo, digest)
            print(f"present {image}")
            continue
        except SystemExit:
            pass
        moved = copy_image(source, source_repo, target, target_repo, digest)
        verify_image(source, source_repo, target, target_repo, digest)
        body, content_type = fetch_verified(target, target_repo, digest)
        target.put_manifest(target_repo, f"{tag}-{digest[7:19]}", body, content_type)
        print(f"mirrored {image} ({moved} bytes copied)")
    return 0


def command_rewrite(args):
    mirror = args.mirror or default_mirror()
    with open(args.source, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    stages = set()
    out = []
    for line in lines:
        match = FROM.match(line)
        if match:
            image = match.group(2)
            alias = re.search(r"\sAS\s+(\S+)", match.group(3), re.IGNORECASE)
            if image not in stages:
                line = f"{match.group(1)}{mirror_ref(image, mirror)}{match.group(3)}"
            if alias:
                stages.add(alias.group(1))
        out.append(line)
    with open(args.target, "w", encoding="utf-8") as handle:
        handle.write("\n".join(out) + "\n")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    item = sub.add_parser("ensure")
    item.add_argument("dockerfiles", nargs="+")
    item.add_argument("--mirror")
    item.add_argument("--check-only", action="store_true")
    item.set_defaults(handler=command_ensure)
    item = sub.add_parser("rewrite")
    item.add_argument("source")
    item.add_argument("target")
    item.add_argument("--mirror")
    item.set_defaults(handler=command_rewrite)
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    sys.exit(main())
