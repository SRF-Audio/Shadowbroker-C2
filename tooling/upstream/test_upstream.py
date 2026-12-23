import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


clean = load("clean_check")
body = load("build_body")
record = load("record")

ISSUE = """### Problem

The tools header clips AI Intel.

### Steps to reproduce

1. Open Tools

### Expected behavior

All tabs visible

### Actual behavior

AI Intel is cut off

### Upstream issue

https://github.com/BigBodyCobain/Shadowbroker/issues/782

### Scope

Upstream-bound
"""

PR = """## Summary

Let tabs shrink. See #22 and Fixes #22.

## Test plan

- [x] vitest

## Production hardening (data path / fetchers / unattended deploys only)

- [x] N/A, UI only
"""


class Branches(unittest.TestCase):
    def test_every_fix_branch_is_upstream_bound(self):
        self.assertTrue(clean.is_upstream_branch("fix/tools-header-upstream"))
        self.assertTrue(clean.is_upstream_branch("fix/tools-header"))
        self.assertFalse(clean.is_upstream_branch("feature/x-upstream"))
        self.assertFalse(clean.is_upstream_branch("docs/register-pr-81"))

    def test_clean_branch_name_is_derived_from_the_pr_head(self):
        self.assertEqual(clean.clean_branch_for("fix/a"), "fix/a-upstream")
        self.assertEqual(clean.clean_branch_for("fix/a-upstream"), "fix/a-upstream")

    def test_fork_paths_match_files_and_directories(self):
        patterns = ["tooling/", "AGENTS.md"]
        self.assertTrue(clean.is_fork_path("tooling/bin/setup", patterns))
        self.assertTrue(clean.is_fork_path("AGENTS.md", patterns))
        self.assertFalse(clean.is_fork_path("frontend/src/tooling/x.ts", patterns))
        self.assertFalse(clean.is_fork_path("AGENTS.md.bak", patterns))

    def test_shipped_denylist_has_no_blank_or_comment_lines(self):
        for line in clean.load_fork_paths():
            self.assertFalse(line.startswith("#"))


class GitFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.run_git("init", "-q", "-b", "upstream-main")
        self.run_git("config", "user.email", "t@example.com")
        self.run_git("config", "user.name", "t")
        self.run_git("config", "commit.gpgsign", "false")
        self.commit("base.txt", "base")
        self.run_git("branch", "main")
        clean.ROOT = self.root

    def run_git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def commit(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        self.run_git("add", name)
        self.run_git("commit", "-q", "-m", name)


class Cleanliness(GitFixture):
    def test_clean_branch_passes(self):
        self.run_git("checkout", "-q", "-b", "fix/a-upstream", "upstream-main")
        self.commit("frontend/a.ts", "a")
        found = clean.problems(
            "fix/a-upstream", "HEAD", "upstream-main", "main", clean.load_fork_paths(), ""
        )
        self.assertEqual(found, [])

    def test_branch_cut_from_main_with_fork_code_fails(self):
        self.run_git("checkout", "-q", "main")
        self.commit("fork.txt", "fork only")
        self.run_git("checkout", "-q", "-b", "fix/b-upstream")
        self.commit("frontend/b.ts", "b")
        found = clean.problems(
            "fix/b-upstream", "HEAD", "upstream-main", "main", clean.load_fork_paths(), ""
        )
        self.assertEqual(len(found), 1)
        self.assertIn("fork-only commits", found[0])

    def test_touching_fork_owned_path_fails(self):
        self.run_git("checkout", "-q", "-b", "fix/c-upstream", "upstream-main")
        self.commit("AGENTS.md", "rules")
        found = clean.problems(
            "fix/c-upstream", "HEAD", "upstream-main", "main", clean.load_fork_paths(), ""
        )
        self.assertEqual(len(found), 1)
        self.assertIn("AGENTS.md", found[0])

    def test_fork_brand_directory_is_fork_owned(self):
        patterns = clean.load_fork_paths()
        self.assertTrue(clean.is_fork_path("frontend/public/brand-fork/emblem-512.webp", patterns))
        self.assertFalse(clean.is_fork_path("frontend/public/brand/sb-mark.webp", patterns))

    def test_touching_fork_brand_asset_fails(self):
        self.run_git("checkout", "-q", "-b", "fix/h-upstream", "upstream-main")
        self.commit("frontend/public/brand-fork/emblem-64.webp", "logo")
        found = clean.problems(
            "fix/h-upstream", "HEAD", "upstream-main", "main", clean.load_fork_paths(), ""
        )
        self.assertEqual(len(found), 1)
        self.assertIn("frontend/public/brand-fork/emblem-64.webp", found[0])

    def test_runner_configuration_is_fork_owned(self):
        patterns = clean.load_fork_paths()
        for path in (
            ".github/workflows/ci.yml",
            ".github/workflows/docker-publish.yml",
            ".github/workflows/new-job.yml",
            ".github/actions/toolchain/action.yml",
        ):
            self.assertTrue(clean.is_fork_path(path, patterns), path)

    def test_touching_a_workflow_fails(self):
        self.run_git("checkout", "-q", "-b", "fix/w-upstream", "upstream-main")
        self.commit(".github/workflows/ci.yml", "jobs: {}")
        found = clean.problems(
            "fix/w-upstream", "HEAD", "upstream-main", "main", clean.load_fork_paths(), ""
        )
        self.assertEqual(len(found), 1)
        self.assertIn(".github/workflows/ci.yml", found[0])

    def test_non_upstream_branch_is_not_checked(self):
        self.run_git("checkout", "-q", "main")
        self.commit("fork.txt", "fork only")
        found = clean.problems(
            "docs/d", "HEAD", "upstream-main", "main", clean.load_fork_paths(), ""
        )
        self.assertEqual(found, [])

    def test_integration_branch_containing_the_clean_branch_passes(self):
        self.run_git("checkout", "-q", "-b", "fix/e-upstream", "upstream-main")
        self.commit("frontend/e.ts", "e")
        self.run_git("checkout", "-q", "-b", "fix/e", "main")
        self.run_git("merge", "-q", "--no-ff", "-m", "merge clean", "fix/e-upstream")
        found = clean.problems(
            "fix/e", "HEAD", "upstream-main", "main", clean.load_fork_paths(), ""
        )
        self.assertEqual(found, [])

    def test_integration_branch_missing_the_clean_head_fails(self):
        self.run_git("checkout", "-q", "-b", "fix/f-upstream", "upstream-main")
        self.commit("frontend/f.ts", "f")
        self.run_git("checkout", "-q", "-b", "fix/f", "main")
        found = clean.problems(
            "fix/f", "HEAD", "upstream-main", "main", clean.load_fork_paths(), ""
        )
        self.assertEqual(len(found), 1)
        self.assertIn("does not contain the head", found[0])

    def test_fix_branch_without_a_clean_sibling_fails(self):
        self.run_git("checkout", "-q", "-b", "fix/g", "main")
        found = clean.problems(
            "fix/g", "HEAD", "upstream-main", "main", clean.load_fork_paths(), ""
        )
        self.assertEqual(len(found), 1)
        self.assertIn("does not exist", found[0])


class MergedPullRequests(GitFixture):
    def rev(self, ref):
        return subprocess.run(
            ["git", "rev-parse", ref], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout.strip()

    def merge_into_main(self, branch):
        self.run_git("checkout", "-q", "main")
        self.run_git("merge", "-q", "--no-ff", "-m", "merge " + branch, branch)
        return self.rev("HEAD")

    def pr(self, head_ref, head_sha, merge_sha):
        return {
            "merged": True,
            "merge_commit_sha": merge_sha,
            "head": {"ref": head_ref, "sha": head_sha},
            "base": {"ref": "main"},
        }

    def check(self, pr):
        clean_name, ref = clean.resolve_clean_branch(pr["head"]["ref"], pr["head"]["sha"], "")
        self.assertIsNotNone(clean_name)
        return clean.problems_for(
            clean_name,
            ref,
            pr["head"]["sha"],
            pr["head"]["ref"],
            "upstream-main",
            clean.merge_base_main(pr),
            clean.load_fork_paths(),
        )

    def test_clean_branch_passes_after_its_own_merge(self):
        self.run_git("checkout", "-q", "-b", "fix/m-upstream", "upstream-main")
        self.commit("frontend/m.ts", "m")
        head = self.rev("HEAD")
        merge = self.merge_into_main("fix/m-upstream")
        self.assertEqual(self.check(self.pr("fix/m-upstream", head, merge)), [])

    def test_clean_branch_with_fork_code_fails_after_merge(self):
        self.run_git("checkout", "-q", "main")
        self.commit("fork.txt", "fork only")
        self.run_git("checkout", "-q", "-b", "fix/n-upstream")
        self.commit("frontend/n.ts", "n")
        head = self.rev("HEAD")
        merge = self.merge_into_main("fix/n-upstream")
        found = self.check(self.pr("fix/n-upstream", head, merge))
        self.assertEqual(len(found), 1)
        self.assertIn("fork-only commits", found[0])

    def test_fork_path_still_fails_after_merge(self):
        self.run_git("checkout", "-q", "-b", "fix/p-upstream", "upstream-main")
        self.commit("tooling/x.py", "x")
        head = self.rev("HEAD")
        merge = self.merge_into_main("fix/p-upstream")
        found = self.check(self.pr("fix/p-upstream", head, merge))
        self.assertTrue(any("fork-owned paths" in line for line in found))

    def test_later_main_commits_do_not_matter(self):
        self.run_git("checkout", "-q", "-b", "fix/q-upstream", "upstream-main")
        self.commit("frontend/q.ts", "q")
        head = self.rev("HEAD")
        merge = self.merge_into_main("fix/q-upstream")
        self.commit("fork-later.txt", "later")
        self.assertEqual(self.check(self.pr("fix/q-upstream", head, merge)), [])

    def test_clean_branch_numbered_suffix_is_its_own_clean_branch(self):
        self.run_git("checkout", "-q", "-b", "fix/r-upstream-2", "upstream-main")
        self.commit("frontend/r.ts", "r")
        head = self.rev("HEAD")
        merge = self.merge_into_main("fix/r-upstream-2")
        name, ref = clean.resolve_clean_branch("fix/r-upstream-2", head, "")
        self.assertEqual((name, ref), ("fix/r-upstream-2", head))
        self.assertEqual(self.check(self.pr("fix/r-upstream-2", head, merge)), [])

    def test_numbered_integration_branch_finds_its_clean_sibling(self):
        self.run_git("checkout", "-q", "-b", "fix/s-2-upstream", "upstream-main")
        self.commit("frontend/s.ts", "s")
        self.run_git("checkout", "-q", "-b", "fix/s-2", "main")
        self.run_git("merge", "-q", "--no-ff", "-m", "merge clean", "fix/s-2-upstream")
        head = self.rev("HEAD")
        merge = self.merge_into_main("fix/s-2")
        name, _ = clean.resolve_clean_branch("fix/s-2", head, "")
        self.assertEqual(name, "fix/s-2-upstream")
        self.assertEqual(self.check(self.pr("fix/s-2", head, merge)), [])

    def test_numbered_head_with_its_own_clean_sibling_uses_the_sibling(self):
        self.run_git("checkout", "-q", "-b", "fix/u-upstream-2-upstream", "upstream-main")
        self.commit("frontend/u.ts", "u")
        self.run_git("checkout", "-q", "-b", "fix/u-upstream-2", "main")
        self.run_git("merge", "-q", "--no-ff", "-m", "merge clean", "fix/u-upstream-2-upstream")
        head = self.rev("HEAD")
        merge = self.merge_into_main("fix/u-upstream-2")
        name, _ = clean.resolve_clean_branch("fix/u-upstream-2", head, "")
        self.assertEqual(name, "fix/u-upstream-2-upstream")
        self.assertEqual(self.check(self.pr("fix/u-upstream-2", head, merge)), [])

    def test_missing_clean_branch_resolves_to_none(self):
        self.run_git("checkout", "-q", "-b", "fix/t", "main")
        self.assertEqual(clean.resolve_clean_branch("fix/t", self.rev("HEAD"), ""), (None, None))


class Body(unittest.TestCase):
    def test_builds_full_description_with_disclosure_and_issue_link(self):
        title, text = body.build(ISSUE, "Let Tools tabs shrink", PR)
        self.assertEqual(title, "Let Tools tabs shrink")
        for needle in (
            "## Problem",
            "The tools header clips AI Intel.",
            "## Steps to reproduce",
            "## Expected behavior",
            "## Actual behavior",
            "## Fix",
            "## Test plan",
            "## Production hardening",
            "Fixes BigBodyCobain/Shadowbroker#782",
            body.DISCLOSURE,
        ):
            self.assertIn(needle, text)

    def test_fork_issue_numbers_never_resolve_against_upstream(self):
        _, text = body.build(ISSUE, "t", PR)
        self.assertNotIn("Fixes #22", text)
        self.assertNotIn("Fixes SRF-Audio", text)
        self.assertIn("Refs SRF-Audio/ShadowBroker-C2#22", text)
        self.assertIn("SRF-Audio/ShadowBroker-C2#22", text)

    def test_missing_upstream_issue_omits_closing_line(self):
        _, text = body.build(ISSUE.replace("https://github.com/BigBodyCobain/Shadowbroker/issues/782", "_No response_"), "t", PR)
        self.assertNotIn("Fixes BigBodyCobain", text)

    def test_missing_summary_is_an_error(self):
        with self.assertRaises(SystemExit):
            body.build(ISSUE, "t", "## Test plan\n\nx")

    def test_upstream_issue_forms(self):
        self.assertEqual(body.upstream_issue("782"), 782)
        self.assertEqual(body.upstream_issue("#782"), 782)
        self.assertEqual(body.upstream_issue("https://github.com/BigBodyCobain/Shadowbroker/issues/782"), 782)
        self.assertIsNone(body.upstream_issue("_No response_"))



class Payload(unittest.TestCase):
    def test_upstream_payload_blocks_maintainer_edits_and_targets_main(self):
        data = body.payload("t", "b", "SRF-Audio", "fix/x-upstream")
        self.assertEqual(data["head"], "SRF-Audio:fix/x-upstream")
        self.assertEqual(data["base"], "main")
        self.assertIs(data["maintainer_can_modify"], False)
        self.assertIs(data["draft"], False)


class Record(unittest.TestCase):
    def test_shipped_manifest_round_trips_byte_for_byte(self):
        path = HERE.parent / "fork-changes" / "changes.json"
        text = path.read_text()
        self.assertEqual(record.render(json.loads(text)), text)

    def test_sets_upstream_fields_on_the_matching_entry(self):
        data = {"ignore": {"prs": [], "commits": []}, "changes": [{"title": "x", "kind": "fix", "pr": 5}]}
        record.record(data, 5, "fix/x-upstream", 900, "ignored", 7)
        self.assertEqual(len(data["changes"]), 1)
        self.assertEqual(data["changes"][0]["upstream_branch"], "fix/x-upstream")
        self.assertEqual(data["changes"][0]["upstream_pr"], 900)
        self.assertEqual(data["changes"][0]["title"], "x")

    def test_adds_an_entry_when_the_fork_pr_has_none(self):
        data = {"ignore": {"prs": [], "commits": []}, "changes": []}
        record.record(data, 93, "fix/y-upstream", 901, "Clear lint", 92)
        self.assertEqual(
            data["changes"],
            [
                {
                    "title": "Clear lint",
                    "kind": "fix",
                    "pr": 93,
                    "fork_issues": [92],
                    "upstream_branch": "fix/y-upstream",
                    "upstream_pr": 901,
                }
            ],
        )

    def test_rewritten_manifest_still_round_trips(self):
        data = {"ignore": {"prs": [1], "commits": ["a"]}, "changes": []}
        record.record(data, 2, "fix/z-upstream", 3, "t", None)
        text = record.render(data)
        self.assertEqual(record.render(json.loads(text)), text)


if __name__ == "__main__":
    unittest.main()
