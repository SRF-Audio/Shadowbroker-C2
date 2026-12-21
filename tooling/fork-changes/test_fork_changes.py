import importlib.machinery
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "bin" / "fork-changes"
loader = importlib.machinery.SourceFileLoader("fork_changes", str(SCRIPT))
spec = importlib.util.spec_from_loader("fork_changes", loader)
fc = importlib.util.module_from_spec(spec)
loader.exec_module(fc)
REAL_GIT, REAL_OUT, REAL_ROOT = fc.git, fc.out, fc.ROOT


def described(title, merged_at=None, kind="fix", **extra):
    return {
        "title": title,
        "kind": kind,
        "merge": "a" * 40,
        "head": "b" * 40,
        "fork_base": "c" * 40,
        "upstream_base": "d" * 40,
        "upstream_base_version": "0.9.86",
        "merged_at": merged_at,
        "merged_version": "0.9.87" if merged_at else None,
        "pr": 1,
        **extra,
    }


class Splice(unittest.TestCase):
    def test_replaces_only_between_headings(self):
        text = f"top\n{fc.START}\nold\n{fc.END}\nrest\n"
        self.assertEqual(
            fc.splice(text, f"{fc.START}\nnew\n\n"),
            f"top\n{fc.START}\nnew\n\n{fc.END}\nrest\n",
        )

    def test_idempotent(self):
        text = f"top\n{fc.START}\nold\n{fc.END}\nrest\n"
        once = fc.splice(text, f"{fc.START}\nnew\n\n")
        self.assertEqual(fc.splice(once, f"{fc.START}\nnew\n\n"), once)


class Status(unittest.TestCase):
    def test_fork_only(self):
        self.assertEqual(fc.upstream_status({}), "Fork only")

    def test_open_pr_wins_over_branch(self):
        text = fc.upstream_status({"upstream_pr": 5, "upstream_branch": "fix/x"})
        self.assertIn("Upstream PR #5", text)

    def test_branch_ready(self):
        self.assertIn(
            "not yet opened", fc.upstream_status({"upstream_branch": "fix/x"})
        )


class Resolve(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name
        fc.git, fc.out, fc.ROOT = REAL_GIT, REAL_OUT, self.root
        self.addCleanup(self.restore)
        self.sh("init", "-q", "-b", "origin/upstream-main")
        self.sh("config", "user.email", "t@example.com")
        self.sh("config", "user.name", "t")
        self.sh("config", "commit.gpgsign", "false")
        self.sh("commit", "-q", "--allow-empty", "-m", "base")

    def restore(self):
        fc.git, fc.out, fc.ROOT = REAL_GIT, REAL_OUT, REAL_ROOT

    def sh(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def merge_pr(self, number, owner, branch):
        self.sh("checkout", "-q", "-b", branch)
        self.sh("commit", "-q", "--allow-empty", "-m", branch)
        self.sh("checkout", "-q", "-")
        self.sh("merge", "-q", "--no-ff", "-m", f"Merge pull request #{number} from {owner}/{branch}", branch)

    def test_upstream_pr_with_the_same_number_is_ignored(self):
        self.merge_pr(33, "someone", "feat/theirs")
        self.sh("branch", "origin/main")
        self.sh("checkout", "-q", "origin/main")
        self.merge_pr(33, "SRF-Audio", "fix/ours")
        found = fc.resolve_commit({"pr": 33})
        self.assertEqual(
            fc.out("log", "-1", "--format=%s", found),
            "Merge pull request #33 from SRF-Audio/fix/ours",
        )

    def test_two_fork_merges_of_one_number_are_still_an_error(self):
        self.sh("branch", "origin/main")
        self.sh("checkout", "-q", "origin/main")
        self.merge_pr(33, "SRF-Audio", "fix/a")
        self.merge_pr(33, "SRF-Audio", "fix/b")
        with self.assertRaises(SystemExit):
            fc.resolve_commit({"pr": 33})


class Bookkeeping(unittest.TestCase):
    def test_register_prs_are_never_reported_missing(self):
        for subject in (
            "Merge pull request #135 from SRF-Audio/bot/register-upstream-pr-126",
            "Merge pull request #134 from SRF-Audio/docs/register-pr-126",
        ):
            self.assertTrue(fc.BOOKKEEPING.match(subject))

    def test_other_merges_still_need_a_manifest_entry(self):
        self.assertFalse(
            fc.BOOKKEEPING.match("Merge pull request #136 from SRF-Audio/fix/other")
        )
        self.assertFalse(
            fc.BOOKKEEPING.match(
                "Merge pull request #5 from someone/docs/register-pr-1"
            )
        )


class Summary(unittest.TestCase):
    def render(self, items):
        fc.git = lambda *a, **k: None
        fc.out = lambda *a: "e" * 40 if a[0] == "rev-parse" else '{"version": "0.9.86"}'
        return fc.render(items)

    def test_counts_merged(self):
        text = self.render([described("A"), described("B", merged_at="f" * 40)])
        self.assertIn("adds 2 changes, 1 of which are integrated upstream.", text)
        self.assertIn("<summary><h2>Merged into upstream</h2></summary>", text)
        self.assertEqual(text.count("<details>"), text.count("</details>"))

    def test_none_merged(self):
        self.assertIn(
            "Nothing has been merged upstream yet.", self.render([described("A")])
        )

    def test_merged_change_leaves_open_tables(self):
        text = self.render([described("Done", merged_at="f" * 40)])
        self.assertIn("Nothing outstanding.", text)


if __name__ == "__main__":
    unittest.main()
