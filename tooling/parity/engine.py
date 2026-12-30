"""Decide, from git content, whether upstream holds each merged fork change.

A change is the first-parent diff of a fork merge commit restricted to app paths. To ask whether a target
(upstream's tip or an open upstream PR head) already holds it, the change is applied onto the target with
git's own three-way merge. A merged tree equal to the target means the target contains the change. Nothing
here compares text, branch names or commit messages.
"""

import json
import os
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

CONTAINED = "contained"
PARTIAL = "partial"
ABSENT = "absent"
CONFLICT = "conflict"
UNKNOWN = "unknown"

FORK_ONLY = "fork only"
MERGED_UPSTREAM = "merged upstream"
OPEN_UPSTREAM = "open upstream"
CONTENT_CHANGED = "merged, content changed"
PARTIALLY_UPSTREAM = "partially upstream"
OPEN_PARTIAL = "partly in open upstream"
WAITING = "waiting"
READY = "ready to submit"
RECUT = "needs a re-cut"
UNKNOWN_STATE = "unknown"


class GitError(RuntimeError):
    pass


class Git:
    def __init__(self, directory, env=None):
        self.directory = str(directory)
        self.env = env

    def run(self, *args, check=True, stdin=None, env=None):
        merged = {**os.environ, **(self.env or {}), **(env or {})}
        done = subprocess.run(["git", "-C", self.directory, *args], capture_output=True, text=True, input=stdin, env=merged)
        if check and done.returncode != 0:
            raise GitError(f"git {' '.join(args)} failed: {done.stderr.strip()}")
        return done

    def out(self, *args, **kwargs):
        return self.run(*args, **kwargs).stdout.strip()


@dataclass(frozen=True)
class Change:
    merge_sha: str
    steps: tuple
    files: tuple
    commits: tuple = ()
    in_history: bool = False
    each: tuple = ()


@dataclass
class Verdict:
    kind: str
    missing_files: tuple = ()
    missing_lines: int = 0
    change_lines: int = 0
    reason: str = ""
    by_commit: bool = False
    present: tuple = ()


@dataclass
class Facts:
    marked_fork_only: bool = False
    tip: Verdict = None
    heads: dict = field(default_factory=dict)
    linked_merged: tuple = ()
    blocked_by: tuple = ()


@dataclass
class State:
    name: str
    detail: str = ""
    prs: tuple = ()
    files: tuple = ()


SIGNATURE = {"GIT_AUTHOR_NAME": "parity", "GIT_AUTHOR_EMAIL": "parity@localhost", "GIT_COMMITTER_NAME": "parity", "GIT_COMMITTER_EMAIL": "parity@localhost", "GIT_AUTHOR_DATE": "2000-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2000-01-01T00:00:00Z"}


def app_files(git, base, commit, is_fork_path):
    raw = git.run("diff-tree", "-r", "--no-renames", "-z", "--raw", "--no-commit-id", base, commit).stdout
    parts = raw.split("\0")
    entries = []
    index = 0
    while index + 1 < len(parts) and parts[index].startswith(":"):
        meta = parts[index].split()
        entries.append((meta[4][0], meta[1], meta[3], parts[index + 1]))
        index += 2
    return [entry for entry in entries if not is_fork_path(entry[3])]


def overlay(git, base, entries):
    with tempfile.TemporaryDirectory() as scratch:
        env = {"GIT_INDEX_FILE": os.path.join(scratch, "index")}
        git.run("read-tree", base, env=env)
        for status, mode, sha, path in entries:
            if status == "D":
                git.run("update-index", "--force-remove", "--", path, env=env)
            else:
                git.run("update-index", "--add", "--cacheinfo", f"{mode},{sha},{path}", env=env)
        tree = git.out("write-tree", env=env)
    return git.out("commit-tree", tree, "-p", base, "-m", "change", env=SIGNATURE)


def define_change(git, merge_sha, is_fork_path, upstream=None):
    parents = git.out("rev-list", "--parents", "-n", "1", merge_sha).split()[1:]
    if not parents:
        raise GitError(f"{merge_sha} has no parent")
    in_history = False
    if len(parents) == 1:
        commits = [merge_sha]
    else:
        every = git.out("rev-list", "--reverse", "--topo-order", "--no-merges", merge_sha, f"^{parents[0]}").split()
        commits = every
        if upstream:
            commits = git.out("rev-list", "--reverse", "--topo-order", "--no-merges", merge_sha, f"^{parents[0]}", f"^{upstream}").split()
            in_history = len(commits) < len(every)
    steps = []
    files = set()
    own = []
    for commit in commits:
        parent = git.out("rev-list", "--parents", "-n", "1", commit).split()[1:]
        if not parent:
            continue
        entries = app_files(git, parent[0], commit, is_fork_path)
        if entries:
            steps.append((parent[0], overlay(git, parent[0], entries)))
            files.update(entry[3] for entry in entries)
            own.append(commit)
    return Change(merge_sha, compose(git, steps), tuple(sorted(files)), tuple(own), in_history and not steps, tuple(steps))


def compose(git, steps):
    if len(steps) < 2:
        return tuple(steps)
    start = steps[0][0]
    current = start
    for base, theirs in steps:
        tree = merged_tree(git, base, current, theirs)
        if tree is None:
            return tuple(steps)
        current = git.out("commit-tree", tree, "-p", current, "-m", "net", env=SIGNATURE)
    return ((start, current),)


def numstat(git, left, right):
    total = 0
    files = []
    for line in git.out("diff", "--numstat", "--no-renames", left, right).splitlines():
        added, removed, path = line.split("\t", 2)
        weight = (0 if added == "-" else int(added)) + (0 if removed == "-" else int(removed))
        total += max(weight, 1)
        files.append(path)
    return total, tuple(files)


def merged_tree(git, base, ours, theirs):
    merged = git.run("merge-tree", "--write-tree", "--no-messages", f"--merge-base={base}", ours, theirs, check=False)
    lines = merged.stdout.splitlines()
    named_tree = bool(lines) and len(lines[0]) in (40, 64) and all(c in "0123456789abcdef" for c in lines[0])
    if merged.returncode == 1 and named_tree:
        return None
    if merged.returncode != 0 or not named_tree:
        raise GitError(f"merge-tree failed: {merged.stderr.strip() or merged.stdout.strip()}")
    return lines[0]


def test_target(git, change, target):
    if not change.steps:
        return Verdict(CONTAINED, reason="no app paths")
    git.out("rev-parse", "--verify", "--quiet", f"{target}^{{commit}}")
    target_tree = git.out("rev-parse", f"{target}^{{tree}}")
    current = target
    change_lines = 0
    for base, theirs in change.steps:
        lines, _ = numstat(git, base, theirs)
        change_lines += lines
        tree = merged_tree(git, base, current, theirs)
        if tree is None:
            return by_commit(git, change, target, target_tree)
        current = git.out("commit-tree", tree, "-p", current, "-m", "step", env=SIGNATURE)
    final_tree = git.out("rev-parse", f"{current}^{{tree}}")
    if final_tree == target_tree:
        return Verdict(CONTAINED, change_lines=change_lines)
    total = sum(numstat(git, base, theirs)[0] for base, theirs in change.steps)
    missing_lines, missing_files = numstat(git, target_tree, final_tree)
    kind = ABSENT if missing_lines >= total else PARTIAL
    return Verdict(kind, missing_files=missing_files, missing_lines=missing_lines, change_lines=total)


def by_commit(git, change, target, target_tree):
    if len(change.each) < 2:
        return Verdict(CONFLICT, reason="merge conflict")
    present = []
    missing_files = set()
    missing_lines = 0
    total = 0
    for index, (base, theirs) in enumerate(change.each):
        lines, files = numstat(git, base, theirs)
        total += lines
        tree = merged_tree(git, base, target, theirs)
        if tree is not None and tree == target_tree:
            present.append(index)
        else:
            missing_files.update(files)
            missing_lines += lines
    if not present:
        return Verdict(CONFLICT, reason="merge conflict", change_lines=total)
    return Verdict(PARTIAL, missing_files=tuple(sorted(missing_files)), missing_lines=missing_lines, change_lines=total, reason="some commits present", by_commit=True, present=tuple(present))


def commits_present(git, change, target):
    target_tree = git.out("rev-parse", f"{target}^{{tree}}")
    found = set()
    for index, (base, theirs) in enumerate(change.each):
        tree = merged_tree(git, base, target, theirs)
        if tree is not None and tree == target_tree:
            found.add(index)
    return found


def combined(git, tip, head):
    tree = merged_tree(git, git.out("merge-base", tip, head), tip, head)
    if tree is None:
        return None
    return git.out("commit-tree", tree, "-p", tip, "-p", head, "-m", "tip with pull request", env=SIGNATURE)


class Cache:
    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.items = {}
        if self.path and self.path.exists():
            self.items = {key: Verdict(**{**value, "missing_files": tuple(value["missing_files"]), "present": tuple(value.get("present", ()))}) for key, value in json.loads(self.path.read_text()).items()}

    def key(self, change, target):
        return f"{change.merge_sha}:{target}"

    def get(self, change, target):
        return self.items.get(self.key(change, target))

    def put(self, change, target, verdict):
        self.items[self.key(change, target)] = verdict

    def save(self):
        if self.path:
            payload = {key: vars(value) for key, value in self.items.items()}
            self.path.write_text(json.dumps(payload, sort_keys=True))


def tested(git, cache, change, target, key=None):
    key = key or target
    cached = cache.get(change, key)
    if cached is not None:
        return cached
    try:
        verdict = test_target(git, change, target)
    except GitError as error:
        return Verdict(UNKNOWN, reason=str(error))
    cache.put(change, key, verdict)
    return verdict


def head_verdict(git, cache, change, tip, head):
    verdict = raw_head_verdict(git, cache, change, tip, head)
    if not verdict.by_commit:
        return verdict
    try:
        already = commits_present(git, change, tip)
    except GitError as error:
        return Verdict(UNKNOWN, reason=str(error))
    if set(verdict.present) <= already:
        return Verdict(CONFLICT, reason="only commits already in upstream main")
    return verdict


def raw_head_verdict(git, cache, change, tip, head):
    try:
        target = combined(git, tip, head)
    except GitError as error:
        return Verdict(UNKNOWN, reason=str(error))
    if target is not None:
        return tested(git, cache, change, target, f"{tip}+{head}")
    try:
        base = git.out("merge-base", tip, head)
    except GitError as error:
        return Verdict(UNKNOWN, reason=str(error))
    own = tested(git, cache, change, head)
    inherited = tested(git, cache, change, base)
    if own.kind == CONTAINED and inherited.kind == CONTAINED:
        return Verdict(CONFLICT, reason="inherited from the pull request's base")
    if own.kind == UNKNOWN or inherited.kind == UNKNOWN:
        return Verdict(UNKNOWN, reason=own.reason or inherited.reason)
    return own


def decide(facts):
    if facts.marked_fork_only:
        return State(FORK_ONLY)
    verdicts = [facts.tip, *facts.heads.values()]
    if any(v is None or v.kind == UNKNOWN for v in verdicts):
        reasons = sorted({v.reason for v in verdicts if v is not None and v.kind == UNKNOWN})
        return State(UNKNOWN_STATE, "; ".join(reasons) or "no result")
    if facts.tip.kind == CONTAINED:
        return State(MERGED_UPSTREAM)
    holders = tuple(sorted(number for number, v in facts.heads.items() if v.kind == CONTAINED))
    if holders:
        return State(OPEN_UPSTREAM, prs=holders)
    partial_heads = tuple(sorted(number for number, v in facts.heads.items() if v.by_commit))
    if partial_heads and not facts.linked_merged:
        return State(OPEN_PARTIAL, "some commits of the change are in the PR", prs=partial_heads, files=min((facts.heads[n].missing_files for n in partial_heads), key=len))
    if facts.linked_merged:
        return State(CONTENT_CHANGED, "upstream PR merged but the change is not in its tip", prs=tuple(sorted(facts.linked_merged)), files=facts.tip.missing_files)
    if facts.tip.kind == PARTIAL:
        return State(PARTIALLY_UPSTREAM, f"{facts.tip.missing_lines} of {facts.tip.change_lines} lines missing", files=facts.tip.missing_files)
    if facts.blocked_by:
        return State(WAITING, "blocked by", prs=tuple(sorted(facts.blocked_by)))
    if facts.tip.kind == ABSENT:
        return State(READY, files=facts.tip.missing_files)
    clean = tuple(sorted(number for number, v in facts.heads.items() if v.kind in (ABSENT, PARTIAL)))
    if clean:
        return State(WAITING, "applies only on top of", prs=clean)
    return State(RECUT, "conflicts with upstream and with every open PR")


def patch_id(git, left, right):
    diff = git.run("diff", "--no-renames", left, right).stdout
    if not diff:
        return ""
    done = git.run("patch-id", "--stable", stdin=diff)
    return done.stdout.split()[0] if done.stdout.split() else ""


def commit_patch_ids(git, base, head):
    found = set()
    for commit in git.out("rev-list", "--no-merges", f"{base}..{head}").split():
        shown = git.run("show", "--format=", "--no-renames", "-p", commit).stdout
        if shown:
            done = git.run("patch-id", "--stable", stdin=shown)
            if done.stdout.split():
                found.add(done.stdout.split()[0])
    return found


def is_ancestor(git, ancestor, descendant):
    return git.run("merge-base", "--is-ancestor", ancestor, descendant, check=False).returncode == 0


def linked_merged(git, change, merged_prs):
    wanted = {patch_id(git, base, theirs) for base, theirs in change.steps} - {""}
    found = []
    for number, info in merged_prs.items():
        head = info.get("head") if isinstance(info, dict) else None
        landed = info.get("landed") if isinstance(info, dict) else info
        if head and any(is_ancestor(git, commit, head) for commit in change.commits):
            found.append(number)
            continue
        if not landed or not wanted:
            continue
        try:
            base = git.out("rev-parse", f"{landed}^1")
            ids = {patch_id(git, base, landed)} | commit_patch_ids(git, base, landed)
        except GitError:
            continue
        if wanted & ids:
            found.append(number)
    return tuple(sorted(found))


def evaluate(git, change, tip, heads, marked, blocked_by, merged_prs, cache):
    if change.in_history:
        return State(MERGED_UPSTREAM, "commits are in upstream history")
    if not change.steps:
        return State(FORK_ONLY, "only fork paths")
    facts = Facts(marked_fork_only=marked, blocked_by=tuple(blocked_by))
    facts.tip = tested(git, cache, change, tip)
    facts.heads = {number: head_verdict(git, cache, change, tip, sha) for number, sha in heads.items()}
    if facts.tip.kind not in (CONTAINED, UNKNOWN):
        facts.linked_merged = linked_merged(git, change, merged_prs)
    return decide(facts)
