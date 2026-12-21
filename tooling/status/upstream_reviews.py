import importlib.util
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_collect():
    spec = importlib.util.spec_from_file_location("collect", HERE / "collect.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def user(item):
    return (item.get("user") or {}).get("login", "")


def review(item):
    return {
        "id": item["id"],
        "user": user(item),
        "state": item["state"],
        "commit": item.get("commit_id"),
        "submitted_at": item.get("submitted_at"),
        "body": item.get("body") or "",
        "url": item.get("html_url"),
    }


def review_comment(item):
    return {
        "id": item["id"],
        "review_id": item.get("pull_request_review_id"),
        "in_reply_to": item.get("in_reply_to_id"),
        "user": user(item),
        "path": item.get("path"),
        "line": item.get("line") or item.get("original_line"),
        "commit": item.get("commit_id"),
        "created_at": item.get("created_at"),
        "body": item.get("body") or "",
        "url": item.get("html_url"),
    }


def conversation_comment(item):
    return {
        "id": item["id"],
        "user": user(item),
        "created_at": item.get("created_at"),
        "body": item.get("body") or "",
        "url": item.get("html_url"),
    }


def open_prs(client, upstream, owner):
    mine = []
    for pr in client.pages(f"repos/{upstream}/pulls?state=open"):
        head = pr.get("head", {}).get("repo") or {}
        if (head.get("owner") or {}).get("login", "").lower() == owner.lower():
            mine.append(pr)
    return mine


def collect_pr(client, upstream, pr):
    number = pr["number"]
    base = f"repos/{upstream}"
    return {
        "number": number,
        "url": pr["html_url"],
        "title": pr["title"],
        "draft": pr["draft"],
        "head_ref": pr["head"]["ref"],
        "head_sha": pr["head"]["sha"],
        "mergeable_state": client.get(f"{base}/pulls/{number}").get("mergeable_state"),
        "reviews": [review(r) for r in client.pages(f"{base}/pulls/{number}/reviews")],
        "review_comments": [review_comment(c) for c in client.pages(f"{base}/pulls/{number}/comments")],
        "comments": [conversation_comment(c) for c in client.pages(f"{base}/issues/{number}/comments")],
    }


def build(client, upstream, owner, now):
    return {
        "generated_at": now.isoformat(),
        "upstream": upstream,
        "owner": owner,
        "pull_requests": [collect_pr(client, upstream, pr) for pr in open_prs(client, upstream, owner)],
    }


def main():
    collect = load_collect()
    client = collect.GitHub(os.environ["GITHUB_TOKEN"])
    data = build(client, os.environ["UPSTREAM"], os.environ["OWNER"], datetime.now(timezone.utc))
    target = Path(sys.argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    print(f"{len(data['pull_requests'])} open upstream PRs saved")


if __name__ == "__main__":
    main()
