import subprocess
import tempfile
import unittest
from pathlib import Path

import deploy_pins

APP = """controllers:
  backend:
    containers:
      main:
        image:
          repository: ghcr.io/srf-audio/shadowbroker-c2-backend
          tag: sha-56eacd628eb8@sha256:{b}
  frontend:
    containers:
      main:
        image:
          repository: ghcr.io/srf-audio/shadowbroker-c2-frontend
          tag: sha-1da3abb56255@sha256:{f}
"""
STATUS = "          image: ghcr.io/srf-audio/shadowbroker-c2-status:sha-21d9ee1f4d67@sha256:{s}\n"
B, F, S, N = "b" * 64, "f" * 64, "5" * 64, "a" * 64


class Pins(unittest.TestCase):
    def test_reads_each_component(self):
        text = APP.format(b=B, f=F)
        self.assertEqual(deploy_pins.read_pin(text, "backend"), ("56eacd628eb8", "sha256:" + B))
        self.assertEqual(deploy_pins.read_pin(text, "frontend"), ("1da3abb56255", "sha256:" + F))
        self.assertEqual(deploy_pins.read_pin(STATUS.format(s=S), "status"), ("21d9ee1f4d67", "sha256:" + S))

    def test_writes_only_the_named_component(self):
        text = APP.format(b=B, f=F)
        updated = deploy_pins.write_pin(text, "frontend", "0123456789ab", "sha256:" + N)
        self.assertEqual(deploy_pins.read_pin(updated, "frontend"), ("0123456789ab", "sha256:" + N))
        self.assertEqual(deploy_pins.read_pin(updated, "backend"), deploy_pins.read_pin(text, "backend"))
        self.assertEqual(updated.count("\n"), text.count("\n"))

    def test_refuses_a_missing_or_duplicated_pin(self):
        with self.assertRaises(SystemExit):
            deploy_pins.read_pin("nothing", "backend")
        with self.assertRaises(SystemExit):
            deploy_pins.read_pin(APP.format(b=B, f=F) * 2, "backend")


class Decisions(unittest.TestCase):
    def test_newer_commit_is_pinned(self):
        self.assertEqual(deploy_pins.decide("a", "b", "ahead", False)[0], "pin")

    def test_same_digest_under_another_commit_is_already_deployed(self):
        self.assertEqual(deploy_pins.decide("a", "b", "ahead", True, "sha256:x", "sha256:x"), ("keep", "already deployed"))

    def test_same_commit_is_kept(self):
        self.assertEqual(deploy_pins.decide("a", "a", "identical", False)[0], "keep")

    def test_older_or_diverged_commit_is_kept(self):
        for ordering in ("behind", "diverged", "unknown"):
            self.assertEqual(deploy_pins.decide("a", "b", ordering, False)[0], "keep")

    def test_reverted_image_is_never_pinned_again(self):
        self.assertEqual(deploy_pins.decide("a", "b", "ahead", True)[0], "keep")


class History(unittest.TestCase):
    def git(self, *args):
        subprocess.run(["git", "-C", self.dir, *args], check=True, capture_output=True)

    def test_a_digest_from_history_counts_as_deployed(self):
        with tempfile.TemporaryDirectory() as directory:
            self.dir = directory
            path = Path(directory) / "app.yml"
            self.git("init", "-q")
            self.git("config", "user.name", "t")
            self.git("config", "user.email", "t@example.com")
            path.write_text("tag: sha-1@sha256:" + B + "\n")
            self.git("add", ".")
            self.git("commit", "-q", "-m", "one")
            path.write_text("tag: sha-2@sha256:" + F + "\n")
            self.git("commit", "-q", "-a", "-m", "two")
            self.assertTrue(deploy_pins.deployed_before(Path(directory), "app.yml", "sha256:" + B))
            self.assertFalse(deploy_pins.deployed_before(Path(directory), "app.yml", "sha256:" + N))


if __name__ == "__main__":
    unittest.main()
