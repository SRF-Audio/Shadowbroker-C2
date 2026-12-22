#!/usr/bin/env python3
"""Decide which CI jobs a change needs.

Reads the files changed by a pull request, or by a push to a branch, and maps them onto the job groups in
paths.json. On a push, the image groups compare against the commit of the last published image instead, so a
commit that never got built is not forgotten by the next one. Tags, and anything whose changed files cannot
be determined, run every group. A changed file that no rule
claims runs the product jobs, so an unknown path can never skip a check it should have triggered.

A changed workflow file that paths.json lists under workflow_jobs is compared job by job against its base
version with the ignored job keys removed, so a runner label edit does not run the suites it cannot affect.
Anything that cannot be compared safely falls back to the path rules.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = Path(__file__).with_name("paths.json")


def compile_pattern(pattern):
    out = []
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def matches(path, patterns):
    return any(compile_pattern(p).match(path) for p in patterns)


def classify(files, rules):
    groups = {name: False for name in rules["groups"]}
    groups.update({"docs": False, "code": False})
    for path in files:
        if matches(path, rules["ignored"]):
            continue
        claimed = False
        if matches(path, rules["docs"]):
            groups["docs"] = True
            claimed = True
        else:
            groups["code"] = True
        for name, patterns in rules["groups"].items():
            if matches(path, patterns):
                groups[name] = True
                claimed = True
        if not claimed:
            for name in rules["unmatched_triggers"]:
                groups[name] = True
    return groups


def load_workflow(text):
    try:
        import yaml
    except ImportError:
        return None
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError:
        return None
    return data if isinstance(data, dict) and isinstance(data.get("jobs"), dict) else None


def strip_keys(job, ignored):
    if not isinstance(job, dict):
        return job
    return {key: value for key, value in job.items() if key not in ignored}


def workflow_groups(path, base, rules):
    job_groups = rules.get("workflow_jobs", {}).get(path)
    if job_groups is None or base is None:
        return None
    old_text = run_git("show", f"{base}:{path}")
    new_file = ROOT / path
    if old_text.returncode != 0 or not new_file.is_file():
        return None
    old = load_workflow(old_text.stdout)
    new = load_workflow(new_file.read_text(encoding="utf-8"))
    if old is None or new is None:
        return None
    if {k: v for k, v in old.items() if k != "jobs"} != {k: v for k, v in new.items() if k != "jobs"}:
        return None
    ignored = rules.get("workflow_ignored_job_keys", [])
    groups = set()
    for name in set(old["jobs"]) | set(new["jobs"]):
        before = strip_keys(old["jobs"].get(name), ignored)
        after = strip_keys(new["jobs"].get(name), ignored)
        if before == after:
            continue
        if name not in job_groups:
            return None
        groups.update(job_groups[name])
    return groups


def classify_change(files, base, rules):
    handled = {}
    remaining = []
    for path in files:
        groups = workflow_groups(path, base, rules)
        if groups is None:
            remaining.append(path)
        else:
            handled[path] = groups
    result = classify(remaining, rules)
    for groups in handled.values():
        result["code"] = True
        for name in groups:
            result[name] = True
    return result


def all_groups(rules):
    names = list(rules["groups"]) + ["docs", "code"]
    return {name: True for name in names}


def run_git(*args):
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=False
    )


def diff_names(base, head="HEAD"):
    diff = run_git("diff", "--name-only", base, head)
    if diff.returncode != 0:
        return None
    return [line for line in diff.stdout.splitlines() if line]


def known_commit(sha):
    if not sha or set(sha) == {"0"}:
        return False
    return run_git("cat-file", "-e", f"{sha}^{{commit}}").returncode == 0


def pull_request_base():
    parents = run_git("rev-list", "--parents", "-n", "1", "HEAD")
    fields = parents.stdout.split()
    if parents.returncode != 0 or len(fields) != 3:
        return None
    return fields[1]


def push_base(before):
    return before if known_commit(before) else None


def published_ancestor(sha):
    return known_commit(sha) and run_git("merge-base", "--is-ancestor", sha, "HEAD").returncode == 0


def image_needed(group, published, rules):
    if not published_ancestor(published):
        return True
    files = diff_names(published)
    if files is None:
        return True
    return classify(files, rules)[group]


def resolve(args, rules):
    if args.event == "pull_request":
        base = pull_request_base()
    elif args.event == "push":
        base = push_base(args.before)
    else:
        base = None
    files = None if base is None else diff_names(base)
    result = all_groups(rules) if files is None else classify_change(files, base, rules)
    if args.event == "push":
        result["image_frontend"] = image_needed("image_frontend", args.published_frontend, rules)
        result["image_backend"] = image_needed("image_backend", args.published_backend, rules)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--event", required=True)
    parser.add_argument("--before", default="")
    parser.add_argument("--published-frontend", default="")
    parser.add_argument("--published-backend", default="")
    args = parser.parse_args(argv)
    rules = json.loads(RULES.read_text(encoding="utf-8"))
    result = resolve(args, rules)
    lines = [f"{name}={'true' if on else 'false'}" for name, on in result.items()]
    print("\n".join(lines))
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
