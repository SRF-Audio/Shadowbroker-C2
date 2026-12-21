#!/usr/bin/env python3
"""Record an opened upstream PR in tooling/fork-changes/changes.json, adding the fork PR's entry when it has none.

Upstream-bound branches may not touch tooling/, so the entry cannot ride in the fix PR itself.
"""

import argparse
import json
import sys
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "fork-changes" / "changes.json"


def render(data):
    lines = ["{", '  "ignore": {']
    ignore = data["ignore"]
    lines.append(f'    "prs": {json.dumps(ignore["prs"])},')
    lines.append(f'    "commits": {json.dumps(ignore["commits"])}')
    lines.append("  },")
    lines.append('  "changes": [')
    lines.append(",\n".join("    " + json.dumps(entry) for entry in data["changes"]))
    lines.append("  ]")
    lines.append("}")
    return "\n".join(lines) + "\n"


def find_entry(data, pr):
    for entry in data["changes"]:
        if entry.get("pr") == pr:
            return entry
    return None


def record(data, pr, branch, upstream_pr, title, fork_issue):
    entry = find_entry(data, pr)
    if entry is None:
        entry = {"title": title, "kind": "fix", "pr": pr}
        if fork_issue is not None:
            entry["fork_issues"] = [fork_issue]
        data["changes"].append(entry)
    entry["upstream_branch"] = branch
    entry["upstream_pr"] = upstream_pr
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--upstream-pr", type=int, required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--fork-issue", type=int)
    args = parser.parse_args()
    data = json.loads(args.manifest.read_text())
    record(data, args.pr, args.branch, args.upstream_pr, args.title, args.fork_issue)
    args.manifest.write_text(render(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
