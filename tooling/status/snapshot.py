import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


collect = load("collect")
table = load("table")


def keep_event(event):
    actor = event.get("actor") or {}
    return {
        "event": event.get("event"),
        "label": {"name": (event.get("label") or {}).get("name")} if event.get("label") else None,
        "actor": {"login": actor.get("login", "")},
        "created_at": event.get("created_at"),
    }


def label_events(client, repo, number):
    result = []
    for event in client.pages(f"repos/{repo}/issues/{number}/events", keep=keep_event):
        label = event.get("label") or {}
        if event["event"] in ("labeled", "unlabeled") and label.get("name") == "verified-live":
            actor = event.get("actor") or {}
            result.append(
                {
                    "label": label["name"],
                    "actor": actor.get("login", ""),
                    "created_at": event["created_at"],
                    "action": event["event"],
                }
            )
    return result


def keep_branch(branch):
    return {"commit": {"sha": branch["commit"]["sha"]}}


def upstream_branch(client, repo, head_ref):
    if head_ref.endswith("-upstream"):
        return head_ref
    candidate = f"{head_ref}-upstream"
    try:
        client.get(f"repos/{repo}/branches/{candidate}", keep=keep_branch)
        return candidate
    except RuntimeError:
        return head_ref


def pr_meta(client, config, pr_number, pr, upstream_prs):
    classify = collect.load_classify()
    branch = upstream_branch(client, config["fork"], pr["head_ref"])
    head = client.get(f"repos/{config['fork']}/branches/{branch}", keep=keep_branch)["commit"]["sha"]
    existing = [u for u in upstream_prs.values() if u["head_ref"] == branch]
    if existing:
        head = existing[0]["head_sha"]
    compare = client.get(f"repos/{config['upstream']}/compare/main...{config['owner']}:{branch}", keep=collect.pick("behind_by"))
    return {
        "images_touched": collect.images_touched(client, config["fork"], pr_number, classify),
        "upstream_head_sha": head,
        "upstream_clean": compare["behind_by"] == 0,
    }


def build(client, kube, config):
    def project():
        found = collect.project_issues(client, config["owner"], config["project"])
        collect.add_blockers(client, config["fork"], found)
        return found

    issues, forks, upstream, deploy = collect.parallel(
        lambda job: job(),
        [
            project,
            lambda: collect.fork_prs(client, config["owner"], config["fork_name"]),
            lambda: collect.upstream_prs(client, config["upstream"], config["owner"]),
            kube,
        ],
        workers=4,
    )
    wanted = {}
    for number in issues:
        pr_number = table.fork_pr_for_issue(number, forks)
        pr = forks.get(pr_number)
        if pr and pr["merged"]:
            wanted[pr_number] = pr
    for up in upstream.values():
        if up["merged"] or up["state"] == "closed":
            continue
        pr_number = table.fork_pr_for_upstream(up, forks)
        pr = forks.get(pr_number)
        if pr and pr["merged"]:
            wanted[pr_number] = pr
    numbers = list(wanted)
    meta = dict(zip(numbers, collect.parallel(lambda n: pr_meta(client, config, n, wanted[n], upstream), numbers)))
    labelled = sorted({n for pr in wanted.values() for n in pr["issues"][:1]} | {n for n in issues if table.fork_pr_for_issue(n, forks) in wanted})
    events = dict(zip(labelled, collect.parallel(lambda n: label_events(client, config["fork"], n), labelled)))
    heartbeat = None
    return {
        "issues": issues,
        "fork_prs": forks,
        "upstream_prs": upstream,
        "pr_meta": meta,
        "label_events": events,
        "deploy": deploy,
        "heartbeat_at": heartbeat,
    }
