#!/usr/bin/env python3
"""Decide whether a merge commit on main has the exact tree that CI already passed on its pull request.

Pull request CI runs on the merge of the pull request head into the base it was created or updated against. If merging
that head into that base again gives the tree of the commit on main, every suite already ran against these exact files.
Anything that cannot be proven answers false, which runs the suites.
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.request

API = "https://api.github.com"


def api(path, token):
    request = urllib.request.Request(
        f"{API}/{path}",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


def merged_tree(base, head):
    try:
        return git("merge-tree", "--write-tree", base, head).splitlines()[0]
    except (subprocess.CalledProcessError, IndexError):
        return None


def passing_runs(runs, number):
    found = []
    for run in runs:
        if run.get("conclusion") != "success":
            continue
        pulls = run.get("pull_requests") or []
        if not pulls or any(pull.get("number") == number for pull in pulls):
            found.append(run)
    return found


def candidate_bases(run, number, first_parent):
    bases = []
    for pull in run.get("pull_requests") or []:
        if pull.get("number") == number:
            bases.append(pull["base"]["sha"])
    bases += git("rev-list", "--first-parent", f"--before={run['created_at']}", "-n", "5", first_parent).split()
    return bases


def covered(repository, sha, token):
    parents = git("rev-list", "--parents", "-n", "1", sha).split()[1:]
    if len(parents) != 2:
        return False, "not a merge commit"
    head = parents[1]
    tree = git("rev-parse", f"{sha}^{{tree}}")
    pulls = [
        pull
        for pull in api(f"repos/{repository}/commits/{sha}/pulls", token)
        if pull.get("merge_commit_sha") == sha and pull["head"]["sha"] == head
    ]
    if not pulls:
        return False, "no merged pull request ends at this commit"
    runs = api(f"repos/{repository}/actions/workflows/ci.yml/runs?head_sha={head}&event=pull_request&status=completed&per_page=50", token)
    number = pulls[0]["number"]
    for run in passing_runs(runs["workflow_runs"], number):
        for base in candidate_bases(run, number, parents[0]):
            if merged_tree(base, head) == tree:
                return True, f"pull request {number} passed CI on tree {tree[:12]}"
    return False, "no passing pull request run tested this exact tree"


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--sha", required=True)
    args = parser.parse_args(argv)
    try:
        result, reason = covered(os.environ["GITHUB_REPOSITORY"], args.sha, os.environ["GITHUB_TOKEN"])
    except Exception as error:
        result, reason = False, f"could not decide: {error}"
    print(f"covered={'true' if result else 'false'}")
    print(reason, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
