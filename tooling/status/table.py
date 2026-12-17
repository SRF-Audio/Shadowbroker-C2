import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("gates", HERE / "gates.py")
gates = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gates)


def fork_pr_for_issue(number, prs):
    candidates = [n for n, pr in prs.items() if number in pr["issues"]]
    return max(candidates) if candidates else None


def upstream_pr_for_branch(head_ref, upstream):
    wanted = {head_ref, f"{head_ref}-upstream"}
    candidates = [n for n, pr in upstream.items() if pr["head_ref"] in wanted]
    return max(candidates) if candidates else None


def fork_pr_state(pr):
    if pr is None:
        return "none"
    if pr["merged"]:
        return "merged"
    if pr["state"] == "closed":
        return "closed"
    return "draft" if pr["draft"] else "open"


def fork_pr_status(pr, deployed, verified):
    if pr is None:
        return "none"
    if pr["merged"]:
        if verified:
            return "merged, deployed, verified"
        if deployed:
            return "merged, deployed"
        return "merged, not deployed"
    if pr["state"] == "closed":
        return "closed"
    if pr["draft"]:
        return "draft"
    return "open, checks passing" if pr["required_checks_passed"] else "open, checks not passing"


def upstream_state(pr):
    if pr is None:
        return None
    if pr["merged"]:
        return "merged"
    if pr["state"] == "closed":
        return "closed"
    if pr["draft"]:
        return "draft"
    return {"approved": "approved", "changes_requested": "changes requested"}.get(pr["review"], "open")


def upstream_status(pr):
    if pr is None:
        return "not opened"
    if pr["merged"]:
        return "merged"
    if pr["state"] == "closed":
        return "closed"
    if pr["draft"]:
        return "draft"
    review = {"approved": "approved", "changes_requested": "changes requested"}.get(pr["review"], "no review yet")
    return f"open, {review}" + (", merge conflict" if pr.get("conflict") else "")


def upstream_next(row):
    state = row["upstream_state"]
    if state == "merged":
        return "None", "merged upstream"
    if state == "closed":
        return "Agent", "upstream PR was closed without merging"
    if state == "draft":
        if not row["verified"]:
            return "Owner", "verify live and apply verified-live"
        return "Owner", "mark the upstream PR ready"
    if row.get("upstream_conflict"):
        return "Agent", "resolve the merge conflict with upstream main"
    if row.get("upstream_comment_waiting"):
        return "Agent", "answer the maintainer's newer comment"
    if state == "changes requested":
        if row["upstream_stale"]:
            return "Maintainer", "re-review, fixes are already pushed"
        return "Agent", "address the requested changes"
    if state == "approved":
        return "Maintainer", "merge"
    return "Maintainer", "review"


def next_step(row):
    if row["problem"]:
        return "Agent", row["problem"]
    if row["issue_state"] == "closed" and row["upstream_pr"] is None and row["fork_pr"] is None:
        return "None", "done"
    if row["upstream_pr"] is not None:
        return upstream_next(row)
    if row["blocking"]:
        return "Blocked", "waiting on " + ", ".join(f"#{n}" for n in row["blocking"])
    if row["fork_pr"] is None:
        return "Agent", "start"
    if not row["fork_merged"]:
        return ("Owner", "merge") if row["fork_checks"] else ("Agent", "fix checks")
    if not row["deployed"]:
        return "Cluster", row["deployed_reason"]
    if not row["verified"]:
        return "Owner", "verify live and apply verified-live"
    if row["upstream_pr"] is None:
        return ("Opener", "open upstream PR") if row["upstream_ready"] else ("Agent", row["upstream_reason"])
    if row["upstream_merged"]:
        return "None", "merged upstream"
    return "Maintainer", "review"


def fork_pr_for_upstream(upstream_pr, prs):
    ref = upstream_pr["head_ref"]
    wanted = {ref, ref.removesuffix("-upstream")}
    candidates = [n for n, pr in prs.items() if pr["head_ref"] in wanted]
    return max(candidates) if candidates else None


def build_rows(snapshot, is_ancestor, owner, now):
    issues = snapshot["issues"]
    problems = gates.priority_problems(issues)
    prs = snapshot["fork_prs"]
    upstream_for_issue = {}
    for number in issues:
        pr_number = fork_pr_for_issue(number, prs)
        pr = prs.get(pr_number)
        upstream_for_issue[number] = upstream_pr_for_branch(pr["head_ref"], snapshot["upstream_prs"]) if pr else None

    def make_row(number, issue, pr_number, upstream_number, problem):
        pr = prs.get(pr_number)
        upstream = snapshot["upstream_prs"].get(upstream_number)
        meta = snapshot["pr_meta"].get(pr_number, {}) if pr else {}
        deployed = verified = ready = gates.fail("no fork PR")
        if pr and pr["merged"]:
            full = {**pr, "images_touched": meta.get("images_touched", []), "upstream_head_sha": meta.get("upstream_head_sha", pr["head_sha"])}
            deployed = gates.deployed_gate(full, snapshot["deploy"], is_ancestor)
            since = gates.deployed_since(full, snapshot["deploy"], is_ancestor) if snapshot["deploy"] else None
            verified = gates.verified_gate(snapshot["label_events"].get(number, []), owner, since)
            blockers = [up for b in issue["blocked_by"] if (up := upstream_for_issue.get(b)) is not None]
            blockers_merged = all(snapshot["upstream_prs"].get(b, {}).get("merged") for b in blockers)
            ready = gates.upstream_ready_gate(
                full,
                deployed,
                verified,
                snapshot["deploy"],
                is_ancestor,
                meta.get("upstream_clean", False),
                blockers_merged,
                snapshot["heartbeat_at"],
                now,
            )
        open_blockers = [b for b in issue["blocked_by"] if issues.get(b, {}).get("state") != "closed"]
        row = {
            "priority": issue["priority"],
            "issue": number,
            "issue_state": issue["state"],
            "fork_pr": pr_number,
            "fork_pr_status": fork_pr_status(pr, bool(deployed), bool(verified)),
            "fork_pr_state": fork_pr_state(pr),
            "upstream_issues": upstream["issues"] if upstream else [],
            "upstream_pr": upstream_number,
            "upstream_pr_status": upstream_status(upstream),
            "upstream_pr_state": upstream_state(upstream) or "not opened",
            "fork_blocked_by": issue["blocked_by"],
            "upstream_blocked_by": gates.upstream_dependencies(number, issues, upstream_for_issue) if number in issues else [],
            "blocking": open_blockers,
            "problem": problem,
            "fork_merged": bool(pr and pr["merged"]),
            "fork_checks": bool(pr and pr["required_checks_passed"]),
            "deployed": bool(deployed),
            "deployed_reason": deployed.reason,
            "verified": bool(verified),
            "upstream_ready": bool(ready),
            "upstream_reason": ready.reason,
            "upstream_merged": bool(upstream and upstream["merged"]),
            "upstream_state": upstream_state(upstream),
            "upstream_stale": bool(upstream and upstream.get("review_stale")),
            "upstream_conflict": bool(upstream and upstream.get("conflict")),
            "upstream_comment_waiting": bool(upstream and upstream.get("maintainer_commented_after_head")),
            "upstream_review_commit": upstream.get("review_commit") if upstream else None,
            "upstream_head": upstream["head_sha"] if upstream else None,
        }
        row["next_owner"], row["next"] = next_step(row)
        return row

    rows = []
    shown = set()
    ordered = sorted(issues.items(), key=lambda kv: (kv[1]["priority"] is None, kv[1]["priority"] or 0, kv[0]))
    for number, issue in ordered:
        pr_number = fork_pr_for_issue(number, prs)
        if issue["state"] == "closed" and pr_number is None:
            continue
        shown.add(upstream_for_issue[number])
        rows.append(make_row(number, issue, pr_number, upstream_for_issue[number], problems.get(number)))
    for upstream_number, upstream in sorted(snapshot["upstream_prs"].items()):
        if upstream_number in shown or upstream["merged"] or upstream["state"] == "closed":
            continue
        pr_number = fork_pr_for_upstream(upstream, prs)
        linked = prs[pr_number]["issues"] if pr_number else []
        number = linked[0] if linked else None
        issue = issues.get(number) or {"state": "none" if number is None else "closed", "priority": None, "blocked_by": []}
        problem = "link a fork issue to this PR" if number is None and pr_number is not None else None
        rows.append(make_row(number, issue, pr_number, upstream_number, problem))
    return rows
