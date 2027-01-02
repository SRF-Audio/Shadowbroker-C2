#!/usr/bin/env python3
"""Start the Upstream PR workflow for every Project 7 card the owner set to Upstream Ready.

The only input from the owner is the card's Status. For an issue card the merged fork PR is found through
GitHub's closing relation (closedByPullRequestsReferences); for a PR card it is the PR itself. Nothing is
parsed from text. A card that maps to no merged PR, to several, to a PR that is not upstream-bound or to a
missing clean branch is reported as an error and nothing is started for it. A card is skipped when its
upstream PR already exists, when a run for it is active, or when a run already tried it, so repeating the
script never starts the same submission twice. The run it starts still waits at the `upstream` environment
for the owner's approval.
"""

import argparse
import datetime
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

READY = "Upstream Ready"
WORKFLOW = "upstream-pr.yml"
CHECK_NAME = "upstream-submission"
ACTIVE = ("queued", "in_progress", "waiting", "pending")
UNMAPPED_GRACE_MINUTES = 10
CLEAN_SUFFIX = "-upstream"

PR_FIELDS = "number merged baseRefName headRefName mergeCommit{oid} repository{nameWithOwner}"
ITEMS_QUERY = (
    """
query($login:String!,$number:Int!,$after:String){
  user(login:$login){projectV2(number:$number){items(first:100,after:$after){
    pageInfo{hasNextPage endCursor}
    nodes{
      status:fieldValueByName(name:"Status"){... on ProjectV2ItemFieldSingleSelectValue{name}}
      content{
        __typename
        ... on Issue{number repository{nameWithOwner} closedByPullRequestsReferences(first:20,includeClosedPrs:true){nodes{"""
    + PR_FIELDS
    + """}}}
        ... on PullRequest{"""
    + PR_FIELDS
    + """}
      }
    }
  }}}
}
"""
)


class Api:
    def __init__(self, token, project_token):
        self.token = token
        self.project_token = project_token

    def request(self, method, url, token, body=None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(
            url,
            data,
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "Content-Type": "application/json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                raw = response.read()
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            raise RuntimeError(f"{method} {url} answered {error.code}: {error.read().decode()[:300]}") from error
        return json.loads(raw) if raw else {}

    def rest(self, path, method="GET", body=None):
        return self.request(method, "https://api.github.com/" + path, self.token, body)

    def graphql(self, query, **variables):
        data = self.request("POST", "https://api.github.com/graphql", self.project_token, {"query": query, "variables": variables})
        if data.get("errors"):
            raise RuntimeError(json.dumps(data["errors"]))
        return data["data"]


def project_nodes(api, login, number):
    nodes = []
    after = None
    while True:
        items = api.graphql(ITEMS_QUERY, login=login, number=number, after=after)["user"]["projectV2"]["items"]
        nodes.extend(items["nodes"])
        if not items["pageInfo"]["hasNextPage"]:
            return nodes
        after = items["pageInfo"]["endCursor"]


def card_status(node):
    return (node.get("status") or {}).get("name")


def fork_content(node, fork):
    content = node.get("content") or {}
    if content.get("__typename") not in ("Issue", "PullRequest"):
        return None
    repo = (content.get("repository") or {}).get("nameWithOwner")
    return content if repo == fork else None


def label(content):
    kind = "issue" if content["__typename"] == "Issue" else "PR"
    return f"{kind} #{content['number']}"


def merged_prs(content, fork):
    if content["__typename"] == "PullRequest":
        found = [content]
    else:
        found = content["closedByPullRequestsReferences"]["nodes"]
    return [pr for pr in found if pr["merged"] and pr["repository"]["nameWithOwner"] == fork]


def resolve(content, fork):
    """Return the merged fork PR for a card, or a reason it cannot be determined."""
    found = merged_prs(content, fork)
    if not found:
        return None, "no merged fork PR is linked as closing this card"
    if len(found) > 1:
        numbers = ", ".join(f"#{pr['number']}" for pr in sorted(found, key=lambda pr: pr["number"]))
        return None, f"several merged fork PRs ({numbers}) are linked, so it is unclear which to submit"
    pr = found[0]
    if not pr["headRefName"].startswith("fix/"):
        return None, f"merged PR #{pr['number']} comes from {pr['headRefName']}, which is not an upstream-bound fix/* branch"
    return pr, None


def clean_branch(head, branch_exists):
    sibling = head + CLEAN_SUFFIX
    if branch_exists(sibling):
        return sibling
    if head.endswith(CLEAN_SUFFIX) or CLEAN_SUFFIX + "-" in head:
        return head if branch_exists(head) else None
    return None


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def parse_time(value):
    return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))


def unmapped_recent_runs(active_runs, mapped_ids, clock=now):
    cutoff = clock() - datetime.timedelta(minutes=UNMAPPED_GRACE_MINUTES)
    return [run["id"] for run in active_runs if run["id"] not in mapped_ids and parse_time(run["created_at"]) >= cutoff]


def plan(nodes, fork, only_issue, lookups):
    """Decide what to do for each card. lookups supplies the facts that need more API calls."""
    entries = []
    seen = set()
    for node in nodes:
        content = fork_content(node, fork)
        if content is None:
            continue
        if only_issue is not None:
            if content["__typename"] != "Issue" or content["number"] != only_issue:
                continue
        elif card_status(node) != READY:
            continue
        name = label(content)
        if card_status(node) != READY:
            entries.append({"card": name, "action": "error", "reason": f"Status is {card_status(node) or 'empty'}, not {READY}"})
            continue
        pr, reason = resolve(content, fork)
        if pr is None:
            entries.append({"card": name, "action": "error", "reason": reason})
            continue
        if pr["number"] in seen:
            continue
        seen.add(pr["number"])
        entry = {"card": name, "fork_pr": pr["number"], "head": pr["headRefName"], "sha": pr["mergeCommit"]["oid"]}
        branch = clean_branch(pr["headRefName"], lookups["branch_exists"])
        if branch is None:
            entries.append({**entry, "action": "error", "reason": f"clean branch for {pr['headRefName']} does not exist on the fork"})
            continue
        entry["branch"] = branch
        upstream = lookups["upstream_pr"](branch)
        if upstream is not None:
            entries.append({**entry, "action": "skip", "reason": f"already upstream PR {upstream}"})
            continue
        runs = lookups["submission_runs"](pr["mergeCommit"]["oid"])
        entry["runs"] = [run["id"] for run in runs]
        active = [run for run in runs if run["status"] in ACTIVE]
        if active:
            entries.append({**entry, "action": "skip", "reason": f"run {active[0]['id']} is active and will wait for approval"})
            continue
        if runs and not lookups["force"]:
            entries.append({**entry, "action": "skip", "reason": f"run {runs[-1]['id']} already tried it and ended {runs[-1]['conclusion']}, start Upstream PR by hand to retry"})
            continue
        entries.append({**entry, "action": "start", "reason": "ready and not submitted"})
    return entries


def lookups_for(api, fork, upstream, owner, force):
    def branch_exists(name):
        return api.rest(f"repos/{fork}/branches/{urllib.parse.quote(name, safe='')}") is not None

    def upstream_pr(branch):
        found = api.rest(f"repos/{upstream}/pulls?head={owner}:{urllib.parse.quote(branch, safe='')}&state=all")
        return found[0]["number"] if found else None

    def submission_runs(sha):
        checks = api.rest(f"repos/{fork}/commits/{sha}/check-runs?check_name={CHECK_NAME}&per_page=100") or {"check_runs": []}
        runs = []
        for check in sorted(checks["check_runs"], key=lambda item: item["started_at"] or ""):
            run = api.rest(f"repos/{fork}/actions/runs/{check['external_id']}")
            if run is not None:
                runs.append({"id": run["id"], "status": run["status"], "conclusion": run["conclusion"]})
        return runs

    return {"branch_exists": branch_exists, "upstream_pr": upstream_pr, "submission_runs": submission_runs, "force": force}


def active_runs(api, fork):
    found = []
    for status in ACTIVE:
        data = api.rest(f"repos/{fork}/actions/workflows/{WORKFLOW}/runs?status={status}&per_page=100")
        found.extend(data["workflow_runs"] if data else [])
    return found


def render(entries, deferred):
    lines = ["| Card | Fork PR | Action | Why |", "| --- | --- | --- | --- |"]
    for entry in entries:
        lines.append(f"| {entry['card']} | {entry.get('fork_pr', '')} | {entry['action']} | {entry['reason']} |")
    if deferred:
        lines.append("")
        lines.append("Starts were held back this time because a recent Upstream PR run has not recorded itself yet: " + ", ".join(str(run) for run in deferred))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--upstream", required=True)
    parser.add_argument("--project", type=int, required=True)
    parser.add_argument("--issue", type=int)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    owner = args.repo.split("/", 1)[0]
    api = Api(os.environ["GITHUB_TOKEN"], os.environ["PROJECT_TOKEN"])
    nodes = project_nodes(api, owner, args.project)
    entries = plan(nodes, args.repo, args.issue, lookups_for(api, args.repo, args.upstream, owner, args.issue is not None))
    starts = [entry for entry in entries if entry["action"] == "start"]
    mapped = {run for entry in entries for run in entry.get("runs", [])}
    deferred = unmapped_recent_runs(active_runs(api, args.repo), mapped) if starts else []
    if deferred:
        for entry in starts:
            entry["action"] = "wait"
            entry["reason"] = "a recent run has not recorded itself yet, will retry next time"
    elif not args.dry_run:
        for entry in starts:
            api.rest(f"repos/{args.repo}/actions/workflows/{WORKFLOW}/dispatches", "POST", {"ref": "main", "inputs": {"fork_pr": str(entry["fork_pr"])}})
            entry["action"] = "started"
            entry["reason"] = "Upstream PR run started, waiting for approval in the upstream environment"
    table = render(entries, deferred)
    print(table)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as handle:
            handle.write(table + "\n")
    errors = [entry for entry in entries if entry["action"] == "error"]
    for entry in errors:
        print(f"::error::{entry['card']}: {entry['reason']}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
