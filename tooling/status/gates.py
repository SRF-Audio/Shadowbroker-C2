from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

VERIFIED_LABEL = "verified-live"
HEARTBEAT_MAX_AGE = timedelta(minutes=10)


@dataclass(frozen=True)
class Verdict:
    passed: bool
    reason: str

    def __bool__(self):
        return self.passed


def ok(reason="ok"):
    return Verdict(True, reason)


def fail(reason):
    return Verdict(False, reason)


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def descends(is_ancestor, ancestor, descendant):
    return ancestor == descendant or is_ancestor(ancestor, descendant)


def merge_gate(pr, issue, blockers):
    if not pr["required_checks_passed"]:
        return fail("required checks not passing")
    if issue is None:
        return fail("no issue linked by GitHub")
    open_blockers = [n for n in blockers if blockers[n]["state"] != "closed"]
    if open_blockers:
        return fail("blocked by open issues " + ", ".join(f"#{n}" for n in sorted(open_blockers)))
    if pr.get("descriptor_valid") is False:
        return fail("upstream descriptor fails its schema")
    return ok()


def deployed_gate(pr, deploy, is_ancestor):
    if not pr["merged"]:
        return fail("fork PR not merged")
    if deploy is None:
        return fail("cluster facts unavailable")
    if not deploy["rollout_complete"]:
        return fail("rollout is not complete")
    for name in pr["images_touched"]:
        image = deploy["images"].get(name)
        if image is None:
            return fail(f"image {name} is not running")
        if not image["ready"]:
            return fail(f"image {name} pods are not ready")
        if not image["revision"]:
            return fail(f"image {name} carries no revision")
        if not descends(is_ancestor, pr["merge_sha"], image["revision"]):
            return fail(f"image {name} was not built from the merge commit or a descendant")
    return ok()


def deployed_since(pr, deploy, is_ancestor):
    times = []
    for name in pr["images_touched"]:
        entries = [
            parse_time(entry["deployed_at"])
            for entry in deploy["history"].get(name, [])
            if descends(is_ancestor, pr["merge_sha"], entry["revision"])
        ]
        if not entries:
            return None
        times.append(min(entries))
    return max(times) if times else None


def verified_gate(events, owner, since):
    if since is None:
        return fail("change has not been deployed")
    state = None
    for event in sorted(events, key=lambda e: e["created_at"]):
        if event["label"] != VERIFIED_LABEL:
            continue
        if event["action"] == "labeled":
            state = event if event["actor"] == owner else None
        elif event["action"] == "unlabeled":
            state = None
    if state is None:
        return fail("no verification by the owner")
    if parse_time(state["created_at"]) <= since:
        return fail("verification predates the deploy")
    return ok()


def upstream_ready_gate(pr, deploy_verdict, verified_verdict, deploy, is_ancestor, upstream_clean, upstream_blockers_merged, heartbeat_at, now):
    if not deploy_verdict:
        return fail("not deployed: " + deploy_verdict.reason)
    if not verified_verdict:
        return fail("not verified: " + verified_verdict.reason)
    for name in pr["images_touched"]:
        if not descends(is_ancestor, pr["upstream_head_sha"], deploy["images"][name]["revision"]):
            return fail("upstream branch head is not in the deployed build")
    if upstream_clean is None:
        return fail("the upstream branch no longer exists")
    if not upstream_clean:
        return fail("upstream branch does not merge cleanly into upstream main")
    if not upstream_blockers_merged:
        return fail("an upstream dependency is not merged")
    if heartbeat_at is None or now - parse_time(heartbeat_at) > HEARTBEAT_MAX_AGE:
        return fail("status service heartbeat is stale")
    return ok()


def upstream_dependencies(issue_number, issues, upstream_pr_for_issue):
    result = []
    for blocker in issues[issue_number]["blocked_by"]:
        pr = upstream_pr_for_issue.get(blocker)
        if pr is not None:
            result.append(pr)
    return sorted(result)


def priority_problems(issues):
    problems = {}
    for number, issue in issues.items():
        if issue["state"] != "open":
            continue
        if issue["priority"] is None:
            problems[number] = "open issue has no priority"
            continue
        for blocker in issue["blocked_by"]:
            other = issues.get(blocker)
            if other is None or other["state"] == "closed":
                continue
            if other["priority"] is None or other["priority"] > issue["priority"]:
                problems[number] = f"ranked ahead of its blocker #{blocker}"
                break
    return problems
