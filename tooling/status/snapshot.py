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


def label_events(client, repo, number):
    events = client.run(["--paginate", "--slurp", f"repos/{repo}/issues/{number}/events?per_page=100"])
    result = []
    for page in events:
        for event in page:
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


def upstream_branch(client, repo, head_ref):
    if head_ref.endswith("-upstream"):
        return head_ref
    candidate = f"{head_ref}-upstream"
    try:
        client.run([f"repos/{repo}/branches/{candidate}"])
        return candidate
    except RuntimeError:
        return head_ref


def pr_meta(client, config, pr_number, pr, upstream_prs):
    classify = collect.load_classify()
    branch = upstream_branch(client, config["fork"], pr["head_ref"])
    head = client.run([f"repos/{config['fork']}/branches/{branch}"])["commit"]["sha"]
    existing = [u for u in upstream_prs.values() if u["head_ref"] == branch]
    if existing:
        head = existing[0]["head_sha"]
    compare = client.run([f"repos/{config['upstream']}/compare/main...{config['owner']}:{branch}"])
    return {
        "images_touched": collect.images_touched(client, config["fork"], pr_number, classify),
        "upstream_head_sha": head,
        "upstream_clean": compare["behind_by"] == 0,
    }


def build(client, kube, config):
    issues = collect.project_issues(client, config["owner"], config["project"])
    collect.add_blockers(client, config["fork"], issues)
    forks = collect.fork_prs(client, config["owner"], config["fork_name"])
    upstream = collect.upstream_prs(client, config["upstream"], config["owner"])
    meta = {}
    events = {}
    for number, issue in issues.items():
        pr_number = table.fork_pr_for_issue(number, forks)
        pr = forks.get(pr_number)
        if pr and pr["merged"]:
            meta[pr_number] = pr_meta(client, config, pr_number, pr, upstream)
            events[number] = label_events(client, config["fork"], number)
    heartbeat = None
    return {
        "issues": issues,
        "fork_prs": forks,
        "upstream_prs": upstream,
        "pr_meta": meta,
        "label_events": events,
        "deploy": kube(),
        "heartbeat_at": heartbeat,
    }
