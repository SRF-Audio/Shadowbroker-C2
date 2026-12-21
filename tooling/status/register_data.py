import json
import os
import sys
from pathlib import Path

import snapshot as snap

MERGED_QUERY = """
query($owner:String!,$name:String!,$after:String){
  repository(owner:$owner,name:$name){pullRequests(first:100,after:$after,states:MERGED,orderBy:{field:UPDATED_AT,direction:DESC}){
    pageInfo{hasNextPage endCursor}
    nodes{
      number title headRefName
      labels(first:20){nodes{name}}
      closingIssuesReferences(first:10){nodes{number labels(first:20){nodes{name}}}}
      files(first:100){nodes{path}}
    }}}}
"""

UPSTREAM_QUERY = """
query($owner:String!,$name:String!,$after:String){
  repository(owner:$owner,name:$name){pullRequests(first:100,after:$after,orderBy:{field:UPDATED_AT,direction:DESC}){
    pageInfo{hasNextPage endCursor}
    nodes{
      number state merged headRefName
      mergeCommit{oid}
      headRepositoryOwner{login}
    }}}}
"""


def merged_fork_prs(client, fork_owner, fork_name):
    nodes = snap.collect.pages(client, MERGED_QUERY, ["repository", "pullRequests"], limit=300, owner=fork_owner, name=fork_name)
    result = {}
    for node in nodes:
        result[node["number"]] = {
            "title": node["title"],
            "head_ref": node["headRefName"],
            "labels": [label["name"] for label in node["labels"]["nodes"]],
            "issues": [
                {"number": i["number"], "labels": [label["name"] for label in i["labels"]["nodes"]]}
                for i in node["closingIssuesReferences"]["nodes"]
            ],
            "files": [f["path"] for f in node["files"]["nodes"]],
        }
    return result


def upstream_prs(client, upstream, fork_owner):
    owner, name = upstream.split("/")
    nodes = snap.collect.pages(client, UPSTREAM_QUERY, ["repository", "pullRequests"], limit=400, owner=owner, name=name)
    result = []
    for node in nodes:
        head_owner = node["headRepositoryOwner"]
        if not head_owner or head_owner["login"].lower() != fork_owner.lower():
            continue
        result.append(
            {
                "number": node["number"],
                "head_ref": node["headRefName"],
                "merged": node["merged"],
                "state": node["state"].lower(),
                "merge_commit": node["mergeCommit"]["oid"] if node["mergeCommit"] else None,
            }
        )
    return result


def main():
    config = json.loads(os.environ["STATUS_CONFIG"])
    client = snap.collect.GitHub(os.environ["GITHUB_TOKEN"])
    data = {
        "merged_prs": merged_fork_prs(client, config["owner"], config["fork_name"]),
        "upstream_prs": upstream_prs(client, config["upstream"], config["owner"]),
    }
    target = Path(sys.argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
