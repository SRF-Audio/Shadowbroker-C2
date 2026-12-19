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


if __name__ == "__main__":
    unittest.main()
