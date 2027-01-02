#!/usr/bin/env python3
"""Build the upstream PR title and body from a fork issue and the merged fork PR."""

import argparse
import json
import os
import re
import sys
from pathlib import Path

DISCLOSURE = (
    "AI assistance: this change was written with Claude Code (Anthropic) and reviewed "
    "and verified by the author on a live deployment before submission."
)
ISSUE_SECTIONS = [
    ("Problem", "Problem"),
    ("Steps to reproduce", "Steps to reproduce"),
    ("Expected behavior", "Expected behavior"),
    ("Actual behavior", "Actual behavior"),
]
CLOSING = re.compile(r"\b(?:fixes|closes|resolves)\s+#(\d+)", re.IGNORECASE)
PLACEHOLDER = {"", "_no response_", "n/a", "none"}


def split_sections(text, marker):
    normalized = text.replace("\r\n", "\n")
    matches = list(re.finditer(rf"^{marker}\s+(.+?)\s*$", normalized, re.MULTILINE))
    sections = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(normalized)
        sections[match.group(1).strip()] = normalized[match.end() : end].strip()
    return sections


def meaningful(value):
    return value.strip().lower() not in PLACEHOLDER


def upstream_issue(value):
    if not meaningful(value):
        return None
    match = re.search(r"(?:github\.com/[^/\s]+/[^/\s]+/issues/|#)?(\d+)\s*$", value.strip())
    return int(match.group(1)) if match else None


def qualify_fork_refs(text, fork):
    text = CLOSING.sub(lambda m: f"Refs #{m.group(1)}", text)
    return re.sub(r"(?<![\w/])#(\d+)\b", rf"{fork}#\1", text)


def hardening_section(pr_sections):
    for title, body in pr_sections.items():
        if title.lower().startswith("production hardening"):
            return title, body
    return None


def build(issue_body, pr_title, pr_body, fork, upstream):
    issue = split_sections(issue_body, "###")
    pr = split_sections(pr_body, "##")
    parts = []
    for heading, key in ISSUE_SECTIONS:
        value = issue.get(key, "")
        if meaningful(value):
            parts.append(f"## {heading}\n\n{value}")
    summary = pr.get("Summary", "")
    if not meaningful(summary):
        raise SystemExit("fork PR has no Summary section")
    parts.append(f"## Fix\n\n{summary}")
    test_plan = pr.get("Test plan", "")
    if meaningful(test_plan):
        parts.append(f"## Test plan\n\n{test_plan}")
    hardening = hardening_section(pr)
    if hardening:
        parts.append(f"## {hardening[0]}\n\n{hardening[1]}")
    linked = upstream_issue(issue.get("Upstream issue", ""))
    if linked:
        parts.append(f"Fixes {upstream}#{linked}")
    parts.append(DISCLOSURE)
    return pr_title.strip(), qualify_fork_refs("\n\n".join(parts), fork) + "\n"


def payload(title, body, owner, branch):
    return {
        "title": title,
        "body": body,
        "head": f"{owner}:{branch}",
        "base": "main",
        "maintainer_can_modify": False,
        "draft": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pr-json", required=True)
    parser.add_argument("--issue-json")
    parser.add_argument("--branch")
    parser.add_argument("--fork", default=os.environ.get("GITHUB_REPOSITORY"))
    parser.add_argument("--upstream", default=os.environ.get("UPSTREAM_REPO"))
    parser.add_argument("--head-owner")
    parser.add_argument("--out")
    args = parser.parse_args()
    if not (args.fork and args.upstream):
        parser.error("--fork and --upstream, or GITHUB_REPOSITORY and UPSTREAM_REPO, are required")
    head_owner = args.head_owner or args.fork.split("/")[0]
    pr = json.loads(Path(args.pr_json).read_text())
    if not (args.issue_json and args.branch and args.out):
        parser.error("--issue-json, --branch and --out are required to build a body")
    issue = json.loads(Path(args.issue_json).read_text())
    title, body = build(issue.get("body") or "", pr["title"], pr.get("body") or "", args.fork, args.upstream)
    Path(args.out).write_text(json.dumps(payload(title, body, head_owner, args.branch)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
