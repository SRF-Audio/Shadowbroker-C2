import tempfile
import unittest
from pathlib import Path

import engine

IDENT = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
TEXT = "\n".join(f"line {n}" for n in range(1, 41)) + "\n"


def fork_only(path):
    return path.startswith("tooling/")


REPOS = []


def tearDownModule():
    for repo in REPOS:
        repo.dir.cleanup()


class Repo:
    def __init__(self):
        self.dir = tempfile.TemporaryDirectory()
        REPOS.append(self)
        self.git = engine.Git(self.dir.name, IDENT)
        self.git.run("init", "-q", "-b", "main")
        self.git.run("config", "commit.gpgsign", "false")

    def write(self, path, text):
        full = Path(self.dir.name) / path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(text)

    def commit(self, message="c"):
        self.git.run("add", "-A")
        self.git.run("commit", "-q", "--allow-empty", "-m", message)
        return self.git.out("rev-parse", "HEAD")

    def branch(self, name, start=None):
        self.git.run("checkout", "-q", "-B", name, *([start] if start else []))

    def checkout(self, name):
        self.git.run("checkout", "-q", name)

    def pr(self, name, edit, base="main"):
        self.branch(name, base)
        edit()
        self.commit(name)
        self.checkout("main")
        self.git.run("merge", "-q", "--no-ff", "-m", f"merge {name}", name)
        return self.git.out("rev-parse", "HEAD")

    def head(self, name):
        return self.git.out("rev-parse", name)

    def read(self, path):
        return (Path(self.dir.name) / path).read_text()


def replace_line(repo, path, number, new):
    lines = repo.read(path).splitlines()
    lines[number - 1] = new
    repo.write(path, "\n".join(lines) + "\n")


def setup():
    repo = Repo()
    repo.write("app/a.py", TEXT)
    repo.write("app/b.py", TEXT)
    repo.write("tooling/x.py", "x\n")
    base = repo.commit("base")
    repo.branch("upstream")
    repo.checkout("main")
    return repo, base


def judge(repo, merge_sha, tip, heads=None, merged=None, marked=False, blocked=()):
    change = engine.define_change(repo.git, merge_sha, fork_only, tip)
    return engine.evaluate(repo.git, change, tip, heads or {}, marked, blocked, merged or {}, engine.Cache())


class Definition(unittest.TestCase):
    def test_only_app_paths_enter_the_change(self):
        repo, _ = setup()

        def edit():
            replace_line(repo, "app/a.py", 3, "edited")
            repo.write("tooling/x.py", "changed\n")

        merge = repo.pr("p1", edit)
        change = engine.define_change(repo.git, merge, fork_only)
        self.assertEqual((change.files, len(change.steps)), (("app/a.py",), 1))

    def test_change_with_only_fork_paths_is_fork_only(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: repo.write("tooling/x.py", "changed\n"))
        self.assertEqual(judge(repo, merge, repo.head("upstream")).name, engine.FORK_ONLY)

    def test_fork_only_mark_wins(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        self.assertEqual(judge(repo, merge, repo.head("upstream"), marked=True).name, engine.FORK_ONLY)


class Containment(unittest.TestCase):
    def test_squash_with_other_message_and_extra_commit_is_merged(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        repo.checkout("upstream")
        replace_line(repo, "app/b.py", 20, "unrelated")
        repo.commit("someone else")
        replace_line(repo, "app/a.py", 3, "edited")
        repo.commit("Squash: totally different message")
        self.assertEqual(judge(repo, merge, repo.head("upstream")).name, engine.MERGED_UPSTREAM)

    def test_rename_upstream_still_counts(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        repo.checkout("upstream")
        repo.git.run("mv", "app/a.py", "app/renamed.py")
        replace_line(repo, "app/renamed.py", 3, "edited")
        repo.commit("rename and fix")
        self.assertEqual(judge(repo, merge, repo.head("upstream")).name, engine.MERGED_UPSTREAM)

    def test_deletion_present_on_both_sides(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: repo.git.run("rm", "-q", "app/b.py"))
        repo.checkout("upstream")
        repo.git.run("rm", "-q", "app/b.py")
        repo.commit("delete")
        self.assertEqual(judge(repo, merge, repo.head("upstream")).name, engine.MERGED_UPSTREAM)

    def test_unrelated_upstream_work_leaves_change_ready(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        repo.checkout("upstream")
        replace_line(repo, "app/b.py", 30, "other")
        repo.commit("other")
        state = judge(repo, merge, repo.head("upstream"))
        self.assertEqual(state.name, engine.READY)
        self.assertEqual(state.files, ("app/a.py",))


class ForkDivergence(unittest.TestCase):
    def test_fork_edits_elsewhere_in_the_file_do_not_hide_an_upstream_copy(self):
        repo, base = setup()
        replace_line(repo, "app/a.py", 20, "fork edit elsewhere in the file")
        repo.commit("fork divergence")
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 6, "edited"), base=base)
        self.assertNotEqual(base, "")
        repo.checkout("main")
        repo.git.run("reset", "-q", "--hard", "HEAD")
        repo.checkout("upstream")
        replace_line(repo, "app/a.py", 6, "edited")
        repo.commit("upstream copy")
        self.assertEqual(judge(repo, merge, repo.head("upstream")).name, engine.MERGED_UPSTREAM)

    def test_change_that_builds_on_an_open_pr_waits_for_it(self):
        repo, _ = setup()

        def add():
            lines = repo.read("app/a.py").splitlines()
            repo.write("app/a.py", "\n".join(lines[:10] + ["A1", "A2"] + lines[10:]) + "\n")

        first = repo.pr("pa", add)
        second = repo.pr("pb", lambda: replace_line(repo, "app/a.py", 11, "A1 improved"))
        repo.branch("pr910", "upstream")
        add()
        repo.commit("pr 910")
        tip = repo.head("upstream")
        heads = {910: repo.head("pr910")}
        later = judge(repo, second, tip, heads)
        self.assertEqual((later.name, later.prs), (engine.WAITING, (910,)))
        earlier = judge(repo, first, tip, heads)
        self.assertEqual((earlier.name, earlier.prs), (engine.OPEN_UPSTREAM, (910,)))

    def test_content_inherited_from_a_stale_base_is_not_held_by_the_pr(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        repo.checkout("upstream")
        replace_line(repo, "app/a.py", 3, "edited")
        repo.commit("u1")
        stale_base = repo.head("upstream")
        repo.branch("pr911", stale_base)
        replace_line(repo, "app/b.py", 30, "x")
        repo.commit("pr 911")
        repo.checkout("upstream")
        replace_line(repo, "app/b.py", 30, "y")
        replace_line(repo, "app/a.py", 3, "line 3")
        repo.commit("tip reverts and conflicts")
        state = judge(repo, merge, repo.head("upstream"), {911: repo.head("pr911")})
        self.assertEqual(state.name, engine.READY)


class MultiCommit(unittest.TestCase):
    def test_upstream_squash_of_a_multi_commit_pr_is_still_merged(self):
        repo, _ = setup()

        def edit():
            replace_line(repo, "app/a.py", 3, "first try")
            repo.commit("one")
            replace_line(repo, "app/a.py", 3, "final text")

        merge = repo.pr("p1", edit)
        repo.checkout("upstream")
        replace_line(repo, "app/a.py", 3, "final text")
        repo.commit("squashed")
        change = engine.define_change(repo.git, merge, fork_only, repo.head("upstream"))
        self.assertEqual(len(change.steps), 1)
        self.assertEqual(judge(repo, merge, repo.head("upstream")).name, engine.MERGED_UPSTREAM)

    def test_commits_already_in_upstream_history_are_not_part_of_the_change(self):
        repo, base = setup()
        repo.checkout("upstream")
        replace_line(repo, "app/b.py", 5, "upstream only")
        landed = repo.commit("upstream work")
        repo.checkout("main")
        repo.git.run("merge", "-q", "--no-ff", "-m", "sync upstream", "upstream")
        repo.branch("p1", "main")
        replace_line(repo, "app/a.py", 3, "edited")
        repo.commit("own")
        repo.checkout("main")
        repo.git.run("merge", "-q", "--no-ff", "-m", "merge p1", "p1")
        merge = repo.head("main")
        change = engine.define_change(repo.git, merge, fork_only, repo.head("upstream"))
        self.assertEqual(change.files, ("app/a.py",))
        self.assertNotEqual(landed, "")


class Decomposition(unittest.TestCase):
    def test_pr_with_extra_commits_is_partly_in_the_open_upstream_pr(self):
        repo, _ = setup()

        def edit():
            replace_line(repo, "app/a.py", 3, "shared fix")
            repo.commit("shared")
            replace_line(repo, "app/a.py", 9, "fork only extra")
            repo.commit("extra")
            replace_line(repo, "app/a.py", 9, "fork only extra v2")

        merge = repo.pr("p1", edit)
        repo.branch("pr920", "upstream")
        replace_line(repo, "app/a.py", 3, "shared fix")
        replace_line(repo, "app/a.py", 9, "someone else's line")
        repo.commit("pr 920")
        state = judge(repo, merge, repo.head("upstream"), {920: repo.head("pr920")})
        self.assertEqual((state.name, state.prs), (engine.OPEN_PARTIAL, (920,)))


    def test_commits_already_in_main_do_not_make_every_pr_partial(self):
        repo, _ = setup()

        def edit():
            replace_line(repo, "app/a.py", 3, "shared fix")
            repo.commit("shared")
            replace_line(repo, "app/a.py", 9, "fork only extra")

        merge = repo.pr("p1", edit)
        repo.branch("pr921", "upstream")
        replace_line(repo, "app/a.py", 9, "someone else's line")
        repo.commit("unrelated pr")
        repo.checkout("upstream")
        replace_line(repo, "app/a.py", 3, "shared fix")
        repo.commit("shared landed upstream")
        state = judge(repo, merge, repo.head("upstream"), {921: repo.head("pr921")})
        self.assertNotEqual(state.name, engine.OPEN_PARTIAL)


class Linking(unittest.TestCase):
    def test_merged_pr_built_from_our_commits_is_linked_by_ancestry(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        own = repo.head("p1")
        repo.branch("pr800", own)
        replace_line(repo, "app/a.py", 3, "edited after review")
        repo.commit("review fix")
        repo.checkout("upstream")
        replace_line(repo, "app/a.py", 3, "edited after review")
        repo.commit("squash of 800")
        state = judge(repo, merge, repo.head("upstream"), merged={800: {"head": repo.head("pr800")}})
        self.assertEqual((state.name, state.prs), (engine.CONTENT_CHANGED, (800,)))

    def test_our_commits_inside_upstream_history_count_as_merged(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        repo.checkout("upstream")
        repo.git.run("merge", "-q", "--no-ff", "-m", "merge 802", "p1")
        state = judge(repo, merge, repo.head("upstream"))
        self.assertEqual(state.name, engine.MERGED_UPSTREAM)

    def test_unrelated_merged_pr_is_not_linked(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        repo.branch("pr801", "upstream")
        replace_line(repo, "app/b.py", 30, "other")
        repo.commit("other")
        repo.checkout("upstream")
        repo.git.run("merge", "-q", "--no-ff", "-m", "merge 801", "pr801")
        replace_line(repo, "app/a.py", 3, "their own wording")
        repo.commit("different")
        state = judge(repo, merge, repo.head("upstream"), merged={801: {"head": repo.head("pr801")}})
        self.assertEqual(state.name, engine.RECUT)


class OpenPullRequests(unittest.TestCase):
    def test_combined_pr_holds_two_changes(self):
        repo, _ = setup()
        first = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited a"))
        second = repo.pr("p2", lambda: replace_line(repo, "app/b.py", 30, "edited b"))
        repo.checkout("upstream")
        replace_line(repo, "app/a.py", 3, "edited a")
        replace_line(repo, "app/b.py", 30, "edited b")
        repo.commit("combined")
        repo.branch("pr900", "upstream")
        repo.checkout("upstream")
        repo.git.run("reset", "-q", "--hard", "HEAD~1")
        tip = repo.head("upstream")
        heads = {900: repo.head("pr900")}
        for merge in (first, second):
            state = judge(repo, merge, tip, heads)
            self.assertEqual((state.name, state.prs), (engine.OPEN_UPSTREAM, (900,)))

    def test_pr_that_holds_other_change_does_not_count(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited a"))
        repo.branch("pr901", "upstream")
        replace_line(repo, "app/b.py", 30, "something else")
        repo.commit("other pr")
        state = judge(repo, merge, repo.head("upstream"), {901: repo.head("pr901")})
        self.assertEqual(state.name, engine.READY)

    def test_new_pr_head_after_force_push_is_retested(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        repo.branch("pr902", "upstream")
        replace_line(repo, "app/b.py", 30, "wrong")
        repo.commit("first try")
        tip = repo.head("upstream")
        before = judge(repo, merge, tip, {902: repo.head("pr902")})
        repo.git.run("reset", "-q", "--hard", tip)
        replace_line(repo, "app/a.py", 3, "edited")
        repo.commit("fixed and force pushed")
        after = judge(repo, merge, tip, {902: repo.head("pr902")})
        self.assertEqual((before.name, after.name), (engine.READY, engine.OPEN_UPSTREAM))

    def test_cache_is_keyed_by_both_commits(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        change = engine.define_change(repo.git, merge, fork_only)
        cache = engine.Cache()
        tip = repo.head("upstream")
        engine.tested(repo.git, cache, change, tip)
        calls = []
        original = engine.test_target
        engine.test_target = lambda *args: calls.append(args) or original(*args)
        try:
            engine.tested(repo.git, cache, change, tip)
        finally:
            engine.test_target = original
        self.assertEqual(calls, [])
        self.assertEqual(len(cache.items), 1)


class Divergence(unittest.TestCase):
    def test_partial_upstream_names_missing_files(self):
        repo, _ = setup()

        def edit():
            replace_line(repo, "app/a.py", 3, "edited a")
            replace_line(repo, "app/b.py", 30, "edited b")

        merge = repo.pr("p1", edit)
        repo.checkout("upstream")
        replace_line(repo, "app/a.py", 3, "edited a")
        repo.commit("half")
        state = judge(repo, merge, repo.head("upstream"))
        self.assertEqual((state.name, state.files), (engine.PARTIALLY_UPSTREAM, ("app/b.py",)))

    def test_upstream_rewrite_of_same_line_needs_recut(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "our version"))
        repo.checkout("upstream")
        replace_line(repo, "app/a.py", 3, "their version")
        repo.commit("rewrite")
        self.assertEqual(judge(repo, merge, repo.head("upstream")).name, engine.RECUT)

    def test_merged_then_reverted_upstream_is_content_changed(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        repo.checkout("upstream")
        replace_line(repo, "app/a.py", 3, "edited")
        repo.commit("pr 700")
        landed = repo.head("upstream")
        repo.git.run("revert", "--no-edit", "HEAD")
        state = judge(repo, merge, repo.head("upstream"), merged={700: {"landed": landed}})
        self.assertEqual((state.name, state.prs), (engine.CONTENT_CHANGED, (700,)))

    def test_merged_pr_with_changed_content_keeps_files_listed(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        repo.checkout("upstream")
        replace_line(repo, "app/a.py", 3, "edited")
        repo.commit("pr 701")
        landed = repo.head("upstream")
        replace_line(repo, "app/a.py", 3, "edited and then changed")
        repo.commit("later edit")
        state = judge(repo, merge, repo.head("upstream"), merged={701: {"landed": landed}})
        self.assertEqual(state.name, engine.CONTENT_CHANGED)

    def test_rebased_merged_pr_is_linked_by_content_not_sha(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        repo.checkout("upstream")
        replace_line(repo, "app/b.py", 20, "unrelated")
        repo.commit("moved context")
        replace_line(repo, "app/a.py", 3, "edited")
        repo.commit("pr 702 rebased")
        landed = repo.head("upstream")
        replace_line(repo, "app/a.py", 3, "rewritten")
        repo.commit("later edit")
        state = judge(repo, merge, repo.head("upstream"), merged={702: {"landed": landed}})
        self.assertEqual(state.name, engine.CONTENT_CHANGED)


class Waiting(unittest.TestCase):
    def facts(self, tip, heads=None, blocked=()):
        return engine.Facts(tip=tip, heads=heads or {}, blocked_by=tuple(blocked))

    def test_native_blocker_waits(self):
        state = engine.decide(self.facts(engine.Verdict(engine.ABSENT), blocked=[876]))
        self.assertEqual((state.name, state.prs), (engine.WAITING, (876,)))

    def test_conflict_on_tip_but_clean_on_open_head_waits_for_that_pr(self):
        facts = self.facts(engine.Verdict(engine.CONFLICT), {876: engine.Verdict(engine.ABSENT), 877: engine.Verdict(engine.CONFLICT)})
        state = engine.decide(facts)
        self.assertEqual((state.name, state.prs), (engine.WAITING, (876,)))

    def test_conflict_everywhere_is_recut(self):
        facts = self.facts(engine.Verdict(engine.CONFLICT), {876: engine.Verdict(engine.CONFLICT)})
        self.assertEqual(engine.decide(facts).name, engine.RECUT)


class Failure(unittest.TestCase):
    def test_missing_target_is_unknown_never_covered(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        change = engine.define_change(repo.git, merge, fork_only)
        state = engine.evaluate(repo.git, change, "0" * 40, {}, False, (), {}, engine.Cache())
        self.assertEqual(state.name, engine.UNKNOWN_STATE)

    def test_one_unknown_head_makes_the_whole_change_unknown(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        state = judge(repo, merge, repo.head("upstream"), {5: "f" * 40})
        self.assertEqual(state.name, engine.UNKNOWN_STATE)

    def test_unknown_results_are_not_cached(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        change = engine.define_change(repo.git, merge, fork_only)
        cache = engine.Cache()
        engine.tested(repo.git, cache, change, "0" * 40)
        self.assertEqual(cache.items, {})

    def test_cache_round_trips_through_a_file(self):
        repo, _ = setup()
        merge = repo.pr("p1", lambda: replace_line(repo, "app/a.py", 3, "edited"))
        change = engine.define_change(repo.git, merge, fork_only)
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "cache.json"
            first = engine.Cache(path)
            engine.tested(repo.git, first, change, repo.head("upstream"))
            first.save()
            second = engine.Cache(path)
            self.assertEqual(second.items, first.items)


if __name__ == "__main__":
    unittest.main()
