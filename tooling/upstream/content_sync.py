#!/usr/bin/env python3
"""Fail while upstream changes are missing from the fork by content, whatever the history says.

A commit can be an ancestor of the fork's main without its changes being in main's files (a clean branch
cut from a newer upstream commit and recorded with a merge that keeps main's tree does exactly that). A
later merge of upstream-main would then treat the commit as already merged and drop it. This check does
not read ancestry for that. It merges upstream-main into main by content, with the recorded content-synced
upstream commit as the base, and fails when the result differs from main's own tree.
"""

import argparse
import subprocess
import sys
from pathlib import Path

MARKER = Path(__file__).resolve().parent / "content_synced.txt"


def git(*args, check=True):
    done = subprocess.run(["git", *args], capture_output=True, text=True)
    if check and done.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {done.stderr.strip()}")
    return done


def recorded(path=MARKER):
    text = path.read_text().strip()
    if not text:
        raise ValueError(f"{path} is empty")
    return text.split()[0]


def pending(base, upstream, main):
    if git("merge-base", "--is-ancestor", base, upstream, check=False).returncode != 0:
        raise ValueError(f"content-synced commit {base} is not an ancestor of {upstream}")
    merged = git("merge-tree", "--write-tree", "--name-only", f"--merge-base={base}", main, upstream, check=False)
    lines = merged.stdout.splitlines()
    if not lines:
        raise RuntimeError(f"git merge-tree gave no result: {merged.stderr.strip()}")
    tree = lines[0]
    conflicted = []
    for line in lines[1:]:
        if not line:
            break
        conflicted.append(line)
    main_tree = git("rev-parse", f"{main}^{{tree}}").stdout.strip()
    if merged.returncode == 0 and tree == main_tree:
        return [], []
    changed = git("diff", "--name-only", main_tree, tree).stdout.split() if merged.returncode == 0 else []
    return sorted(set(conflicted) | set(changed)), conflicted


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", default="origin/main")
    parser.add_argument("--upstream", default="origin/upstream-main")
    parser.add_argument("--base", default=None)
    args = parser.parse_args(argv)
    base = args.base or recorded()
    try:
        files, conflicted = pending(base, args.upstream, args.main)
    except (ValueError, RuntimeError) as err:
        print(f"::error::{err}")
        return 2
    if not files:
        print(f"Every upstream change up to {args.upstream} is in {args.main} by content.")
        return 0
    commits = git("log", "--format=%h %s", f"{base}..{args.upstream}").stdout.strip().splitlines()
    print(f"::error::{len(commits)} upstream commits after {base[:12]} are missing from {args.main} by content: {len(files)} files differ, {len(conflicted)} conflict.")
    for line in commits:
        print(f"  commit {line}")
    for name in files:
        print(f"  {'conflict' if name in conflicted else 'missing '} {name}")
    print("Merge upstream-main into main by content, then set tooling/upstream/content_synced.txt to the merged upstream commit.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
