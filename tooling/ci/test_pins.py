import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def pinned_rust_version():
    text = (ROOT / "tooling" / "versions.env").read_text(encoding="utf-8")
    return re.search(r"^RUST_VERSION=(\S+)$", text, re.MULTILINE).group(1)


class RustToolchainPin(unittest.TestCase):
    def test_dockerfiles_use_the_pinned_rust_version(self):
        wanted = pinned_rust_version()
        for dockerfile in ("backend/Dockerfile", "frontend/Dockerfile"):
            text = (ROOT / dockerfile).read_text(encoding="utf-8")
            tags = re.findall(r"^FROM\s+(?:--\S+\s+)*(?:public\.ecr\.aws/docker/library/)?rust:([^@\s]+)", text, re.MULTILINE)
            self.assertTrue(tags, dockerfile)
            for tag in tags:
                self.assertTrue(tag.startswith(wanted + "-"), f"{dockerfile}: {tag} != {wanted}")


class WasmBindgenPin(unittest.TestCase):
    def test_pinned_cli_matches_the_lockfile(self):
        versions = (ROOT / "tooling" / "versions.env").read_text(encoding="utf-8")
        pinned = re.search(r"^WASM_BINDGEN_VERSION=(\S+)$", versions, re.MULTILINE).group(1)
        lock = (ROOT / "privacy-core" / "Cargo.lock").read_text(encoding="utf-8")
        locked = re.search(r'name = "wasm-bindgen"\nversion = "([^"]+)"', lock).group(1)
        self.assertEqual(pinned, locked)


DOCKERFILES = ("backend/Dockerfile", "frontend/Dockerfile", "tooling/status/Dockerfile", "tooling/toolchain/Dockerfile")
OFFICIAL_REGISTRY = "public.ecr.aws/docker/library/"
EXCEPTIONS = {"mcr.microsoft.com/playwright"}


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


class BaseImageDigests(unittest.TestCase):
    def test_every_base_image_is_pinned_by_digest(self):
        for dockerfile in DOCKERFILES:
            images = external_images((ROOT / dockerfile).read_text(encoding="utf-8"))
            self.assertTrue(images, dockerfile)
            for image in images:
                self.assertRegex(image, r"@sha256:[0-9a-f]{64}$", f"{dockerfile}: {image}")

    def test_base_images_come_from_the_official_mirror_or_a_listed_exception(self):
        for dockerfile in DOCKERFILES:
            for image in external_images((ROOT / dockerfile).read_text(encoding="utf-8")):
                name = image.split("@", 1)[0].rsplit(":", 1)[0]
                self.assertTrue(
                    image.startswith(OFFICIAL_REGISTRY) or name in EXCEPTIONS,
                    f"{dockerfile}: {image}",
                )

    def test_toolchain_playwright_tag_matches_the_pinned_version(self):
        versions = (ROOT / "tooling" / "versions.env").read_text(encoding="utf-8")
        pinned = re.search(r"^PLAYWRIGHT_VERSION=(\S+)$", versions, re.MULTILINE).group(1)
        text = (ROOT / "tooling/toolchain/Dockerfile").read_text(encoding="utf-8")
        self.assertIn(f"mcr.microsoft.com/playwright:v{pinned}-noble@sha256:", text)


if __name__ == "__main__":
    unittest.main()
