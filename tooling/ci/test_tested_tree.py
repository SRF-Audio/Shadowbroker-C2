import subprocess
import tempfile
import unittest
from pathlib import Path

import tested_tree


class Repo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.run_git("init", "-q", "-b", "main")
        self.run_git("config", "user.name", "t")
        self.run_git("config", "user.email", "t@example.com")
        self.cwd = __import__("os").getcwd()
        __import__("os").chdir(self.dir)

    def tearDown(self):
        __import__("os").chdir(self.cwd)
        self.tmp.cleanup()

    def run_git(self, *args):
        return subprocess.run(["git", "-C", str(self.dir), *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, name, text):
        (self.dir / name).write_text(text)
        self.run_git("add", ".")
        self.run_git("commit", "-q", "-m", name)
        return self.run_git("rev-parse", "HEAD")


class MergedTree(Repo):
    def test_same_base_gives_the_tree_that_main_gets(self):
        base = self.commit("a", "1")
        self.run_git("checkout", "-q", "-b", "pr")
        head = self.commit("b", "2")
        self.run_git("checkout", "-q", "main")
        self.run_git("merge", "-q", "--no-ff", "-m", "merge", "pr")
        self.assertEqual(tested_tree.merged_tree(base, head), self.run_git("rev-parse", "HEAD^{tree}"))

    def test_a_base_that_moved_gives_another_tree(self):
        base = self.commit("a", "1")
        self.run_git("checkout", "-q", "-b", "pr")
        head = self.commit("b", "2")
        self.run_git("checkout", "-q", "main")
        self.commit("c", "3")
        self.run_git("merge", "-q", "--no-ff", "-m", "merge", "pr")
        self.assertNotEqual(tested_tree.merged_tree(base, head), self.run_git("rev-parse", "HEAD^{tree}"))

    def test_unknown_objects_answer_none(self):
        self.commit("a", "1")
        self.assertIsNone(tested_tree.merged_tree("0" * 40, "1" * 40))


class Runs(Repo):
    def test_only_passing_runs_of_this_pull_request_count(self):
        runs = [
            {"conclusion": "success", "pull_requests": [{"number": 7, "base": {"sha": "x"}}]},
            {"conclusion": "failure", "pull_requests": [{"number": 7, "base": {"sha": "y"}}]},
            {"conclusion": "success", "pull_requests": [{"number": 8, "base": {"sha": "z"}}]},
            {"conclusion": "success", "pull_requests": []},
        ]
        self.assertEqual(tested_tree.passing_runs(runs, 7), [runs[0], runs[3]])

    def test_candidates_are_the_main_commits_before_the_run_started(self):
        self.commit("a", "1")
        first = self.run_git("rev-parse", "HEAD")
        found = tested_tree.candidate_bases({"created_at": "2037-01-01T00:00:00Z"}, 1, first)
        self.assertEqual(found, [first])
        self.assertEqual(tested_tree.candidate_bases({"created_at": "2000-01-01T00:00:00Z"}, 1, first), [])


if __name__ == "__main__":
    unittest.main()
