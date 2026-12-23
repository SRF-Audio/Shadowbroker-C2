#!/usr/bin/env python3
"""Fail an upstream-bound fix whose clean branch carries fork-only commits or touches fork-owned paths.

Every fix/* branch is upstream-bound. The clean branch fix/<slug>-upstream is cut from upstream-main and is
what upstream receives. When it conflicts with main, the fork PR is opened from fix/<slug>, which merges
main into the clean branch and so must contain the clean branch head. Other branches pass untouched.

Fork-only means present in the fork before the clean branch joined it. For an open PR that is the PR base
branch. For a merged PR it is the first parent of the merge commit, which is main as it stood just before
the merge, so the clean branch's own commits never count against it once merged.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FORK_PATHS = Path(__file__).with_name("fork_paths.txt")
UPSTREAM_BRANCH = re.compile(r"^fix/.+$")
CLEAN_SUFFIX = "-upstream"
CLEAN_NAME = re.compile(r"-upstream(-\d+)?$")


def git(*args):
    result = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def is_upstream_branch(name):
    return bool(UPSTREAM_BRANCH.match(name))


def clean_branch_for(name):
    return name if name.endswith(CLEAN_SUFFIX) else name + CLEAN_SUFFIX


def is_clean_name(name):
    return bool(CLEAN_NAME.search(name))


def resolve_clean_branch(head_ref, head_sha, remote="origin/"):
    sibling = head_ref + CLEAN_SUFFIX
    if ref_exists(remote + sibling):
        return sibling, remote + sibling
    if is_clean_name(head_ref):
        return head_ref, head_sha
    return None, None


def merge_base_main(pr):
    if pr.get("merged") and pr.get("merge_commit_sha"):
        return pr["merge_commit_sha"] + "^1"
    return "origin/" + pr["base"]["ref"]


def ref_exists(ref):
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", ref],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0


def is_ancestor(ancestor, descendant):
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", ancestor, descendant],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0


def load_fork_paths(path=FORK_PATHS):
    return [line.strip() for line in path.read_text().splitlines() if line.strip()]


def is_fork_path(changed, patterns):
    for pattern in patterns:
        if pattern.endswith("/"):
            if changed.startswith(pattern):
                return True
        elif changed == pattern:
            return True
    return False


def fork_only_commits(head, upstream, main):
    branch = set(git("rev-list", head, "--not", upstream).split())
    fork = set(git("rev-list", main, "--not", upstream).split())
    return sorted(branch & fork)


def fork_path_changes(head, upstream, patterns):
    base = git("merge-base", upstream, head).strip()
    changed = git("diff", "--name-only", base, head).split("\n")
    return sorted(path for path in changed if path and is_fork_path(path, patterns))


def problems(branch, head, upstream, main, patterns, remote="origin/"):
    if not is_upstream_branch(branch):
        return []
    clean = clean_branch_for(branch)
    clean_ref = head if clean == branch else remote + clean
    if not ref_exists(clean_ref):
        return [f"{branch} is upstream-bound but its clean branch {clean} does not exist"]
    found = []
    if clean != branch and not is_ancestor(clean_ref, head):
        found.append(f"{branch} does not contain the head of {clean}, merge {clean} into it")
    leaked = fork_only_commits(clean_ref, upstream, main)
    if leaked:
        found.append(
            f"{clean} contains fork-only commits, recut it from upstream-main: "
            + ", ".join(sha[:12] for sha in leaked)
        )
    touched = fork_path_changes(clean_ref, upstream, patterns)
    if touched:
        found.append(f"{clean} touches fork-owned paths: " + ", ".join(touched))
    return found


def from_pr(args):
    pr = json.loads(Path(args.pr_json).read_text())
    head_ref = pr["head"]["ref"]
    if not is_upstream_branch(head_ref):
        print(f"{head_ref} is not upstream-bound, nothing to check", file=sys.stderr)
        return 1
    clean, ref = resolve_clean_branch(head_ref, pr["head"]["sha"])
    if clean is None:
        print(f"::error::{head_ref} is upstream-bound but no clean branch exists for it")
        return 1
    if args.print_branch:
        print(clean)
        return 0
    found = problems_for(clean, ref, pr["head"]["sha"], head_ref, args.upstream, merge_base_main(pr), load_fork_paths())
    for line in found:
        print(f"::error::{line}")
    if found:
        return 1
    print(f"{clean} is clean against {args.upstream} (fork side {merge_base_main(pr)})")
    return 0


def problems_for(clean, clean_ref, head_sha, head_ref, upstream, main, patterns):
    found = []
    if clean != head_ref and not is_ancestor(clean_ref, head_sha):
        found.append(f"{head_ref} does not contain the head of {clean}, merge {clean} into it")
    leaked = fork_only_commits(clean_ref, upstream, main)
    if leaked:
        found.append(
            f"{clean} contains fork-only commits, recut it from upstream-main: "
            + ", ".join(sha[:12] for sha in leaked)
        )
    touched = fork_path_changes(clean_ref, upstream, patterns)
    if touched:
        found.append(f"{clean} touches fork-owned paths: " + ", ".join(touched))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pr-json")
    parser.add_argument("--print-branch", action="store_true")
    parser.add_argument("--branch")
    parser.add_argument("--head")
    parser.add_argument("--upstream", default="origin/upstream-main")
    parser.add_argument("--main", default="origin/main")
    args = parser.parse_args()
    if args.pr_json:
        return from_pr(args)
    if not args.branch or not args.head:
        parser.error("--branch and --head are required without --pr-json")
    if not is_upstream_branch(args.branch):
        print(f"{args.branch} is not upstream-bound, nothing to check")
        return 0
    found = problems(args.branch, args.head, args.upstream, args.main, load_fork_paths())
    for line in found:
        print(f"::error::{line}")
    if found:
        return 1
    print(f"{args.branch} is clean against {args.upstream}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
