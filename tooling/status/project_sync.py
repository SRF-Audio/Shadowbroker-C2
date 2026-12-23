import json
import os
import sys
import time
from datetime import datetime, timezone

import snapshot as snap

BATCH = 20
PAUSE = 1.0
GENERATED_BRANCHES = ("docs/register-generated", "bot/register-upstream-pr-")

META_QUERY = """
query($login:String!,$number:Int!){
  user(login:$login){projectV2(number:$number){id}}
}
"""

ITEMS_QUERY = """
query($login:String!,$number:Int!,$after:String){
  user(login:$login){projectV2(number:$number){items(first:100,after:$after){
    pageInfo{hasNextPage endCursor}
    nodes{
      id
      content{
        __typename
        ... on Issue{number repository{nameWithOwner}}
        ... on PullRequest{number repository{nameWithOwner}}
      }
    }}}}}
"""


def key(repo, kind, number):
    return f"{repo.lower()}#{kind}{number}"


def read_project(client, login, number):
    meta = client.graphql(META_QUERY, login=login, number=number)["user"]["projectV2"]
    nodes = snap.collect.pages(client, ITEMS_QUERY, ["user", "projectV2", "items"], limit=10000, login=login, number=number)
    items = {}
    for node in nodes:
        content = node["content"]
        if not content or "number" not in content:
            continue
        items[node["id"]] = {
            "id": node["id"],
            "kind": "pr" if content["__typename"] == "PullRequest" else "issue",
            "number": content["number"],
            "repo": content["repository"]["nameWithOwner"],
        }
    return {"id": meta["id"], "items": items}


def left_out(pr, meta):
    if pr.get("author_type") == "Bot":
        return "bot"
    if pr["head_ref"].startswith(GENERATED_BRANCHES):
        return "register"
    if meta.get("only_fork_paths"):
        return "fork paths"
    return None


def wanted_items(snapshot, config):
    fork, upstream = config["fork"], config["upstream"]
    wanted = {}
    excluded = {"bot": 0, "register": 0, "fork paths": 0}
    for number, issue in snapshot["issues"].items():
        if issue.get("node_id"):
            wanted[key(fork, "issue", number)] = issue["node_id"]
    for number, pr in snapshot["fork_prs"].items():
        standalone = not any(n in snapshot["issues"] for n in pr["issues"])
        if standalone and (pr["merged"] or pr["state"] == "open") and pr.get("node_id"):
            reason = left_out(pr, snapshot["pr_meta"].get(number, {}))
            if reason:
                excluded[reason] += 1
            else:
                wanted[key(fork, "pr", number)] = pr["node_id"]
    for number, pr in snapshot["upstream_prs"].items():
        if pr.get("node_id"):
            wanted[key(upstream, "pr", number)] = pr["node_id"]
    for number, issue in snapshot.get("upstream_open_issues", {}).items():
        wanted[key(upstream, "issue", number)] = issue["node_id"]
    return wanted, excluded


def stamp_text(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def plan(snapshot, project, config, now):
    present = {key(item["repo"], item["kind"], item["number"]) for item in project["items"].values()}
    wanted, excluded = wanted_items(snapshot, config)
    adds = [{"key": k, "node_id": node} for k, node in sorted(wanted.items()) if k not in present]
    return {"add_items": adds, "at": stamp_text(now), "items_in_project": len(project["items"]), "wanted_items": len(wanted), "left_out": excluded}


def mutate(client, name, input_type, selection, inputs, pause=PAUSE, sleep=time.sleep):
    results = []
    for start in range(0, len(inputs), BATCH):
        chunk = inputs[start : start + BATCH]
        variables = {f"i{n}": payload for n, payload in enumerate(chunk)}
        header = ",".join(f"$i{n}:{input_type}!" for n in range(len(chunk)))
        body = " ".join(f"m{n}:{name}(input:$i{n}){{{selection}}}" for n in range(len(chunk)))
        data = client.graphql(f"mutation({header}){{{body}}}", **variables)
        results.extend(data[f"m{n}"] for n in range(len(chunk)))
        sleep(pause)
    return results


def apply(client, project, change, sleep=time.sleep):
    mutate(
        client,
        "addProjectV2ItemById",
        "AddProjectV2ItemByIdInput",
        "item{id}",
        [{"projectId": project["id"], "contentId": entry["node_id"]} for entry in change["add_items"]],
        sleep=sleep,
    )
    return {"added": len(change["add_items"])}


def announce(client, project, text, sleep=time.sleep):
    mutate(client, "updateProjectV2", "UpdateProjectV2Input", "projectV2{id}", [{"projectId": project["id"], "shortDescription": text[:140]}], sleep=sleep)


def summary(change, done):
    out = change["left_out"]
    return f"Synced {change['at']}: {change['items_in_project'] + done['added']}/{change['wanted_items']} items. Left out {sum(out.values())}: bot {out['bot']}, register {out['register']}, fork-only files {out['fork paths']}"


def announce_failure(client, project, change, error, sleep):
    try:
        announce(client, project, f"SYNC FAILED {change['at']}: {error}", sleep=sleep)
    except RuntimeError:
        return


def run(client, snapshot, config, now, write, sleep=time.sleep):
    project = read_project(client, config["owner"], config["project"])
    change = plan(snapshot, project, config, now)
    if not write:
        return change, None
    try:
        done = apply(client, project, change, sleep=sleep)
    except Exception as error:
        announce_failure(client, project, change, error, sleep)
        raise
    announce(client, project, summary(change, done), sleep=sleep)
    return change, done


def main():
    from datetime import UTC

    config = json.loads(os.environ["STATUS_CONFIG"])
    client = snap.collect.GitHub(os.environ["GITHUB_TOKEN"])
    write = "--dry-run" not in sys.argv
    now = datetime.now(UTC)
    snapshot = snap.build(client, lambda: None, config)
    change, done = run(client, snapshot, config, now, write)
    print(json.dumps({"mode": "write" if write else "dry-run", "plan": change, "done": done}, indent=2, default=str))


if __name__ == "__main__":
    main()
