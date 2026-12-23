#!/usr/bin/env python3
"""Fail an upstream-bound fix whose clean branch carries fork-only commits or touches fork-owned paths.

Every fix/* branch is upstream-bound. The clean branch fix/<slug>-upstream is cut from upstream-main and is
what upstream receives. When it conflicts with main, the fork PR is opened from fix/<slug>, which merges
main into the clean branch and so must contain the clean branch head. Other branches pass untouched.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FORK_PATHS = Path(__file__).with_name("fork_paths.txt")
UPSTREAM_BRANCH = re.compile(r"^fix/.+$")
CLEAN_SUFFIX = "-upstream"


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--upstream", default="origin/upstream-main")
    parser.add_argument("--main", default="origin/main")
    args = parser.parse_args()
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
