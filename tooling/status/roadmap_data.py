import json
import os
import sys
from pathlib import Path

import collect


def listing(client, path):
    url = f"{collect.API}/{path}{'&' if '?' in path else '?'}per_page=100"
    items = []
    while url:
        page, link = client.request(url)
        items += page
        url = collect.next_link(link)
    return items


def issue_facts(raw):
    return {
        "number": raw["number"],
        "title": raw["title"],
        "labels": sorted(label["name"] for label in raw["labels"]),
        "bot": raw["user"]["type"] == "Bot",
    }


def pr_facts(raw):
    return {"number": raw["number"], "title": raw["title"], "draft": raw["draft"], "head": raw["head"]["ref"]}


def collect_roadmap(client, repo):
    issues = [i for i in listing(client, f"repos/{repo}/issues?state=open") if "pull_request" not in i]
    pulls = listing(client, f"repos/{repo}/pulls?state=open")
    return {
        "repo": repo,
        "issues": sorted((issue_facts(i) for i in issues), key=lambda i: i["number"]),
        "pulls": sorted((pr_facts(p) for p in pulls), key=lambda p: p["number"]),
    }


def main():
    config = json.loads(os.environ["STATUS_CONFIG"])
    client = collect.GitHub(os.environ["GITHUB_TOKEN"])
    data = collect_roadmap(client, config["fork"])
    target = Path(sys.argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
