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
            tags = re.findall(r"^FROM\s+(?:--\S+\s+)*rust:(\S+)", text, re.MULTILINE)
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


if __name__ == "__main__":
    unittest.main()
