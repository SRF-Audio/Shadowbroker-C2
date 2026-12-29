import importlib.util
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("content_sync", HERE / "content_sync.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


def run(repo, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    return subprocess.run(["git", *args], cwd=repo, env=env, capture_output=True, text=True, check=True).stdout.strip()


class ContentSync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        run(self.repo, "init", "-q", "-b", "upstream-main")
        self.write("a.txt", "one\n")
        self.write("b.txt", "base\n")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-q", "-m", "base")
        self.base = run(self.repo, "rev-parse", "HEAD")
        run(self.repo, "branch", "main")
        self.cwd = os.getcwd()
        os.chdir(self.repo)

    def tearDown(self):
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def write(self, name, text):
        Path(self.repo, name).write_text(text)

    def upstream_commit(self, name, text):
        run(self.repo, "checkout", "-q", "upstream-main")
        self.write(name, text)
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-q", "-m", f"upstream {name}")

    def test_up_to_date(self):
        self.assertEqual(sync.pending(self.base, "upstream-main", "main"), ([], []))

    def test_missing_upstream_file_is_reported(self):
        self.upstream_commit("c.txt", "new\n")
        files, conflicted = sync.pending(self.base, "upstream-main", "main")
        self.assertEqual(files, ["c.txt"])
        self.assertEqual(conflicted, [])

    def test_ancestry_without_content_still_fails(self):
        self.upstream_commit("c.txt", "new\n")
        run(self.repo, "checkout", "-q", "main")
        run(self.repo, "merge", "-s", "ours", "--no-ff", "-q", "-m", "record", "upstream-main")
        self.assertEqual(run(self.repo, "merge-base", "--is-ancestor", "upstream-main", "main"), "")
        files, _ = sync.pending(self.base, "upstream-main", "main")
        self.assertEqual(files, ["c.txt"])

    def test_content_present_passes(self):
        self.upstream_commit("c.txt", "new\n")
        run(self.repo, "checkout", "-q", "main")
        run(self.repo, "merge", "-q", "-m", "sync", "upstream-main")
        self.assertEqual(sync.pending(self.base, "upstream-main", "main"), ([], []))

    def test_fork_edit_of_other_file_passes(self):
        self.upstream_commit("c.txt", "new\n")
        run(self.repo, "checkout", "-q", "main")
        self.write("b.txt", "fork\n")
        run(self.repo, "commit", "-qam", "fork edit")
        run(self.repo, "merge", "-q", "-m", "sync", "upstream-main")
        self.assertEqual(sync.pending(self.base, "upstream-main", "main"), ([], []))

    def test_conflict_is_listed(self):
        self.upstream_commit("b.txt", "upstream\n")
        run(self.repo, "checkout", "-q", "main")
        self.write("b.txt", "fork\n")
        run(self.repo, "commit", "-qam", "fork edit")
        files, conflicted = sync.pending(self.base, "upstream-main", "main")
        self.assertEqual(files, ["b.txt"])
        self.assertEqual(conflicted, ["b.txt"])

    def test_base_must_be_ancestor(self):
        self.upstream_commit("c.txt", "new\n")
        tip = run(self.repo, "rev-parse", "upstream-main")
        with self.assertRaises(ValueError):
            sync.pending(tip, "main", "main")

    def test_marker_is_read(self):
        marker = Path(self.repo, "m.txt")
        marker.write_text(f"{self.base}\n")
        self.assertEqual(sync.recorded(marker), self.base)
        marker.write_text("\n")
        with self.assertRaises(ValueError):
            sync.recorded(marker)


if __name__ == "__main__":
    unittest.main()
