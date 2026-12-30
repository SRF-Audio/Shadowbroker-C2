#!/usr/bin/env python3
"""Print the parity state of each merged fork change from a JSON description of the inputs.

The input lists the fork merge commits, the upstream tip, the heads of open upstream PRs and the heads of
merged upstream PRs, all as commit ids that already exist in the repository given by --repo.
"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import engine


def fork_matcher():
    spec = importlib.util.spec_from_file_location("clean_check", HERE.parent / "upstream" / "clean_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    patterns = module.load_fork_paths()
    return lambda path: module.is_fork_path(path, patterns)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--input", required=True)
    parser.add_argument("--cache")
    args = parser.parse_args(argv)
    spec = json.loads(Path(args.input).read_text())
    git = engine.Git(args.repo)
    cache = engine.Cache(args.cache)
    is_fork = fork_matcher()
    heads = {int(number): sha for number, sha in spec["open_prs"].items()}
    merged = {int(number): info for number, info in spec.get("merged_prs", {}).items()}
    results = []
    for item in spec["changes"]:
        change = engine.define_change(git, item["merge_sha"], is_fork, spec["tip"])
        state = engine.evaluate(git, change, spec["tip"], heads, item.get("fork_only", False), item.get("blocked_by", []), merged, cache)
        results.append({"pr": item.get("pr"), "merge_sha": item["merge_sha"], "files": len(change.files), "state": state.name, "detail": state.detail, "prs": list(state.prs), "missing": list(state.files)})
    cache.save()
    print(json.dumps(results, indent=2))
    return 1 if any(r["state"] in (engine.UNKNOWN_STATE,) for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
