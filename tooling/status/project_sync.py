import json
import os
import sys
import time
from datetime import datetime, timezone

import snapshot as snap

BATCH = 20
PAUSE = 1.0
GENERATED_BRANCHES = ("docs/register-generated", "bot/register-upstream-pr-")
STATUS = "Status"
STAMP = "Last synced"
SYNCED = "Synced status"
RUN_STATE = "Upstream run"
RUN_LINK = "Upstream run link"
RUN_FIELDS = (RUN_STATE, RUN_LINK)
TODO = "Todo"
IN_PROGRESS = "Fork In Progress"
CHECK_LIVE = "Fork Check Live"
UPSTREAM_READY = "Upstream Ready"
UPSTREAM_REVIEW = "Upstream Review"
NEEDS_UPDATE = "Upstream Needs Update"
UPSTREAM_MERGED = "Done- Upstream Merged"
FORK_DONE = "Done- Fork Only"
ON_HOLD = "On Hold"
WONT_DO = "Won't Do"
OPTIONS = [TODO, IN_PROGRESS, CHECK_LIVE, UPSTREAM_READY, UPSTREAM_REVIEW, NEEDS_UPDATE, UPSTREAM_MERGED, FORK_DONE, ON_HOLD, WONT_DO]
HAND_SET = {ON_HOLD, FORK_DONE, WONT_DO}

META_QUERY = """
query($login:String!,$number:Int!){
  user(login:$login){projectV2(number:$number){
    id
    fields(first:50){nodes{
      ... on ProjectV2FieldCommon{id name dataType}
      ... on ProjectV2SingleSelectField{options{id name}}
    }}
  }}}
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
      status:fieldValueByName(name:"Status"){... on ProjectV2ItemFieldSingleSelectValue{name}}
      synced:fieldValueByName(name:"Synced status"){... on ProjectV2ItemFieldTextValue{text}}
      runState:fieldValueByName(name:"Upstream run"){... on ProjectV2ItemFieldTextValue{text}}
      runLink:fieldValueByName(name:"Upstream run link"){... on ProjectV2ItemFieldTextValue{text}}
    }}}}}
"""


def key(repo, kind, number):
    return f"{repo.lower()}#{kind}{number}"


def read_project(client, login, number):
    meta = client.graphql(META_QUERY, login=login, number=number)["user"]["projectV2"]
    fields = {}
    for node in meta["fields"]["nodes"]:
        if node and node.get("name"):
            fields[node["name"]] = {"id": node["id"], "type": node["dataType"], "options": {option["name"]: option["id"] for option in node.get("options", [])}}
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
            "status": (node.get("status") or {}).get("name"),
            "synced": (node.get("synced") or {}).get("text"),
            "run_state": (node.get("runState") or {}).get("text"),
            "run_link": (node.get("runLink") or {}).get("text"),
        }
    return {"id": meta["id"], "fields": fields, "items": items}


def status_for(row):
    if row["closed_reason"] == "not_planned":
        return WONT_DO, None
    if row["upstream_pr"] is not None:
        state = row["upstream_state"]
        if state == "merged":
            return UPSTREAM_MERGED, None
        if state == "closed":
            return None, "upstream PR was closed without merging"
        if state == "draft":
            return (NEEDS_UPDATE if row["verified"] else CHECK_LIVE), None
        return (UPSTREAM_REVIEW if row["upstream_owner"] == "Maintainer" else NEEDS_UPDATE), None
    if row["has_open_fork_pr"]:
        return IN_PROGRESS, None
    if row["fork_merged"]:
        if row["only_fork_paths"]:
            return FORK_DONE, None
        if row["kind"] == "change":
            if row["in_upstream"] is None:
                return None, "file comparison against upstream unavailable"
            if row["in_upstream"]:
                return UPSTREAM_MERGED, None
        if not row["cluster_known"]:
            return None, "cluster facts unavailable"
        return (CHECK_LIVE if row["deployed"] else IN_PROGRESS), None
    if row["issue_state"] == "open":
        return TODO, None
    if row["issue_state"] == "closed":
        return FORK_DONE, None
    return None, "no fork or upstream state to read"


def row_index(rows, config):
    fork, upstream = config["fork"], config["upstream"]
    found = {}
    for row in rows:
        if row["kind"] == "issue" and row["issue"] is not None:
            found[key(fork, "issue", row["issue"])] = row
        for number in row["fork_prs"]:
            found[key(fork, "pr", number)] = row
        if row["upstream_pr"] is not None:
            found[key(upstream, "pr", row["upstream_pr"])] = row
    return found


def targets(rows, config, upstream_issues=()):
    result = {}
    for row in rows:
        result[id(row)] = status_for(row)
    by_issue = {row["issue"]: row for row in rows if row["kind"] == "issue"}
    for row in rows:
        if row["kind"] == "issue" and row["children"] and row["issue_state"] == "open" and row["upstream_pr"] is None and not row["has_open_fork_pr"]:
            started = [by_issue[c] for c in row["children"] if c in by_issue and result[id(by_issue[c])][0] not in (None, TODO, WONT_DO)]
            result[id(row)] = (IN_PROGRESS if started else TODO), None
    index = row_index(rows, config)
    found = {k: result[id(row)] for k, row in index.items()}
    for number in upstream_issues:
        found[key(config["upstream"], "issue", number)] = (UPSTREAM_REVIEW, None)
    return found


def closed_goals(snapshot, config, index):
    goals = {}
    for number, pr in snapshot["fork_prs"].items():
        standalone = not any(n in snapshot["issues"] for n in pr["issues"])
        k = key(config["fork"], "pr", number)
        if standalone and pr["state"] == "closed" and not pr["merged"] and k not in index:
            goals[k] = (WONT_DO, None)
    return goals


def decide(current, target, has_upstream_pr, transient=False, synced=None):
    if current == ON_HOLD:
        return "keep"
    if current in HAND_SET and synced != current:
        return "keep"
    if current == UPSTREAM_READY and not has_upstream_pr:
        return "keep"
    if target is None:
        return "clear" if current in (UPSTREAM_MERGED, TODO) and not transient else "keep"
    return "write" if target != current else "keep"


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


def run_goals(snapshot, rows, config):
    runs = snapshot["submission_runs"]["by_pr"]
    index = row_index(rows, config)
    fork = config["fork"]
    goals = {}
    for number, run in runs.items():
        row = index.get(key(fork, "pr", number))
        for k, other in index.items():
            if row is not None and other is row:
                goals[k] = run
        goals.setdefault(key(fork, "pr", number), run)
    return goals


def run_changes(present, goals):
    sets, clears = [], []
    for k, item in sorted(present.items()):
        goal = goals.get(k)
        if goal is None:
            if item["run_state"] or item["run_link"]:
                clears.append({"key": k, "item_id": item["id"]})
        elif (item["run_state"], item["run_link"]) != (goal["state"], goal["url"]):
            sets.append({"key": k, "item_id": item["id"], "state": goal["state"], "url": goal["url"]})
    return sets, clears


def stamp_text(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def plan(snapshot, rows, project, config, now):
    problems = []
    field = project["fields"].get(STATUS)
    if field is None or field["type"] != "SINGLE_SELECT":
        problems.append(f"field {STATUS} is missing or not a single select")
    else:
        missing = [name for name in OPTIONS if name not in field["options"]]
        if missing:
            problems.append(f"Status options missing in the Project: {', '.join(missing)}")
    creates = []
    for name in (STAMP, SYNCED, *RUN_FIELDS):
        if name not in project["fields"]:
            creates.append({"name": name, "type": "TEXT"})
        elif project["fields"][name]["type"] != "TEXT":
            problems.append(f"field {name} is not text")
    present = {key(item["repo"], item["kind"], item["number"]): item for item in project["items"].values()}
    wanted, excluded = wanted_items(snapshot, config)
    adds = [{"key": k, "node_id": node} for k, node in sorted(wanted.items()) if k not in present]
    index = row_index(rows, config)
    goals = targets(rows, config, snapshot.get("upstream_open_issues", {}))
    goals.update(closed_goals(snapshot, config, index))
    writes, clears, unsorted, final = [], [], [], {}
    for k in sorted(set(present) | set(wanted)):
        current = present[k]["status"] if k in present else None
        target, reason = goals.get(k, (None, "no row for this item" if k not in index else None))
        row = index.get(k)
        synced = present[k]["synced"] if k in present else None
        action = decide(current, target, bool(row and row["upstream_pr"] is not None), reason == "cluster facts unavailable", synced)
        outcome = current
        if action == "write":
            writes.append({"key": k, "item_id": present[k]["id"] if k in present else None, "from": current, "to": target})
            outcome = target
        elif action == "clear":
            clears.append({"key": k, "item_id": present[k]["id"], "from": current, "reason": reason})
            outcome = None
        if outcome is None:
            unsorted.append({"key": k, "reason": reason or "nothing to derive"})
        final[outcome] = final.get(outcome, 0) + 1
    known = snapshot.get("submission_runs") is not None
    run_sets, run_clears = run_changes(present, run_goals(snapshot, rows, config)) if known else ([], [])
    return {
        "run_set": run_sets,
        "run_clear": run_clears,
        "unmapped_runs": list(snapshot["submission_runs"]["unmapped"]) if known else None,
        "create_fields": creates,
        "add_items": adds,
        "set_status": writes,
        "clear_status": clears,
        "unsorted": unsorted,
        "counts": {name or "(empty)": count for name, count in sorted(final.items(), key=lambda kv: (kv[0] is None, kv[0] or ""))},
        "problems": problems,
        "at": stamp_text(now),
        "items_in_project": len(project["items"]),
        "wanted_items": len(wanted),
        "left_out": excluded,
    }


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
    if change["problems"]:
        raise RuntimeError("; ".join(change["problems"]))
    fields = {name: dict(info) for name, info in project["fields"].items()}
    for spec in change["create_fields"]:
        selection = "projectV2Field{... on ProjectV2FieldCommon{id name dataType}}"
        created = mutate(client, "createProjectV2Field", "CreateProjectV2FieldInput", selection, [{"projectId": project["id"], "dataType": spec["type"], "name": spec["name"]}], sleep=sleep)[0]["projectV2Field"]
        fields[spec["name"]] = {"id": created["id"], "type": created["dataType"], "options": {}}
    added = mutate(
        client,
        "addProjectV2ItemById",
        "AddProjectV2ItemByIdInput",
        "item{id}",
        [{"projectId": project["id"], "contentId": entry["node_id"]} for entry in change["add_items"]],
        sleep=sleep,
    )
    item_ids = {entry["key"]: result["item"]["id"] for entry, result in zip(change["add_items"], added)}
    status = fields[STATUS]
    inputs = []
    for write in change["set_status"]:
        item_id = write["item_id"] or item_ids.get(write["key"])
        if item_id is None:
            raise RuntimeError(f"no project item for {write['key']}")
        inputs.append({"projectId": project["id"], "itemId": item_id, "fieldId": status["id"], "value": {"singleSelectOptionId": status["options"][write["to"]]}})
        inputs.append({"projectId": project["id"], "itemId": item_id, "fieldId": fields[STAMP]["id"], "value": {"text": change["at"]}})
        inputs.append({"projectId": project["id"], "itemId": item_id, "fieldId": fields[SYNCED]["id"], "value": {"text": write["to"]}})
    mutate(client, "updateProjectV2ItemFieldValue", "UpdateProjectV2ItemFieldValueInput", "projectV2Item{id}", inputs, sleep=sleep)
    cleared = [{"projectId": project["id"], "itemId": clear["item_id"], "fieldId": status["id"]} for clear in change["clear_status"]]
    run_inputs = []
    for write in change["run_set"]:
        item_id = write["item_id"]
        run_inputs.append({"projectId": project["id"], "itemId": item_id, "fieldId": fields[RUN_STATE]["id"], "value": {"text": write["state"]}})
        run_inputs.append({"projectId": project["id"], "itemId": item_id, "fieldId": fields[RUN_LINK]["id"], "value": {"text": write["url"]}})
    mutate(client, "updateProjectV2ItemFieldValue", "UpdateProjectV2ItemFieldValueInput", "projectV2Item{id}", run_inputs, sleep=sleep)
    for field in RUN_FIELDS:
        cleared.extend({"projectId": project["id"], "itemId": clear["item_id"], "fieldId": fields[field]["id"]} for clear in change["run_clear"])
    mutate(client, "clearProjectV2ItemFieldValue", "ClearProjectV2ItemFieldValueInput", "projectV2Item{id}", cleared, sleep=sleep)
    return {"added": len(change["add_items"]), "set": len(change["set_status"]), "cleared": len(change["clear_status"]), "runs_set": len(change["run_set"]), "runs_cleared": len(change["run_clear"])}


def announce(client, project, text, sleep=time.sleep):
    mutate(client, "updateProjectV2", "UpdateProjectV2Input", "projectV2{id}", [{"projectId": project["id"], "shortDescription": text[:140]}], sleep=sleep)


def summary(change, done):
    out = change["left_out"]
    blank = len(change["unsorted"])
    return f"Synced {change['at']}: {change['items_in_project'] + done['added']}/{change['wanted_items']} items, {blank} without status. Left out {sum(out.values())}: bot {out['bot']}, register {out['register']}, fork files {out['fork paths']}"


def announce_failure(client, project, change, error, sleep):
    try:
        announce(client, project, f"SYNC FAILED {change['at']}: {error}", sleep=sleep)
    except RuntimeError:
        return


def run(client, snapshot, rows, config, now, write, sleep=time.sleep):
    project = read_project(client, config["owner"], config["project"])
    change = plan(snapshot, rows, project, config, now)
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
    ancestor = snap.collect.ancestry(client, config["fork"])
    snapshot["heartbeat_at"] = now.isoformat()
    rows = snap.table.build_rows(snapshot, ancestor, config["owner"], now)
    change, done = run(client, snapshot, rows, config, now, write)
    print(json.dumps({"mode": "write" if write else "dry-run", "plan": change, "done": done}, indent=2, default=str))


if __name__ == "__main__":
    main()
