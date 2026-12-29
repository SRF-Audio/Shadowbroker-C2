#!/usr/bin/env python3
"""Refuse an upstream submission unless the owner set Status to Upstream Ready on the Project item.

The fork PR's own Project item and the Project items of the issues GitHub links as closed by it are read
through the GraphQL API. The submission may start only when one of them is in the named Project with the
Status value Upstream Ready. Nothing is parsed from text.
"""

import argparse
import json
import os
import sys
import urllib.request

READY = "Upstream Ready"
QUERY = """
query($owner:String!,$name:String!,$number:Int!){
  repository(owner:$owner,name:$name){
    pullRequest(number:$number){
      projectItems(first:20){nodes{project{number} status:fieldValueByName(name:"Status"){... on ProjectV2ItemFieldSingleSelectValue{name}}}}
      closingIssuesReferences(first:10){nodes{number projectItems(first:20){nodes{project{number} status:fieldValueByName(name:"Status"){... on ProjectV2ItemFieldSingleSelectValue{name}}}}}}
    }
  }
}
"""


def statuses(data, project):
    pull = data["data"]["repository"]["pullRequest"]
    if pull is None:
        raise ValueError("fork PR not found")
    nodes = list(pull["projectItems"]["nodes"])
    for issue in pull["closingIssuesReferences"]["nodes"]:
        nodes.extend(issue["projectItems"]["nodes"])
    return [(node["status"] or {}).get("name") for node in nodes if node["project"]["number"] == project]


def verdict(data, project):
    found = statuses(data, project)
    if not found:
        return False, f"no item for this change is in Project {project}"
    if READY in found:
        return True, f"Status is {READY}"
    return False, "Status is " + ", ".join(sorted({name or "empty" for name in found}))


def fetch(token, owner, name, number):
    body = json.dumps({"query": QUERY, "variables": {"owner": owner, "name": name, "number": number}}).encode()
    request = urllib.request.Request("https://api.github.com/graphql", body, {"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise RuntimeError(json.dumps(data["errors"]))
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--project", type=int, required=True)
    args = parser.parse_args()
    owner, name = args.repo.split("/", 1)
    ready, reason = verdict(fetch(os.environ["GITHUB_TOKEN"], owner, name, args.pr), args.project)
    if not ready:
        print(f"::error::{reason}")
        return 1
    print(reason)
    return 0


if __name__ == "__main__":
    sys.exit(main())
