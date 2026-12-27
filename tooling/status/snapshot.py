import importlib.util
from datetime import datetime, timezone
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
    for event in collect.or_default(lambda: client.pages(f"repos/{repo}/issues/{number}/events", keep=keep_event), []):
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
    except RuntimeError as error:
        if not collect.missing(error):
            raise
        return head_ref


def fork_only_paths(client, config, numbers):
    files = [name for number in sorted(numbers) for name in collect.pr_files(client, config["fork"], number)]
    return collect.load_fork_only()(files)


def pr_meta(client, config, pr_number, pr, upstream_prs, siblings=()):
    classify = collect.load_classify()
    only_fork = fork_only_paths(client, config, {pr_number, *siblings})
    images = collect.images_touched(client, config["fork"], pr_number, classify)
    branch = upstream_branch(client, config["fork"], pr["head_ref"])
    found = collect.or_default(lambda: client.get(f"repos/{config['fork']}/branches/{branch}", keep=keep_branch), None)
    if found is None:
        return {"images_touched": images, "upstream_head_sha": pr["head_sha"], "upstream_clean": None, "only_fork_paths": only_fork}
    head = found["commit"]["sha"]
    existing = [u for u in upstream_prs.values() if u["head_ref"] == branch]
    if existing:
        head = existing[0]["head_sha"]
    compare = client.get(f"repos/{config['upstream']}/compare/main...{config['owner']}:{branch}", keep=collect.pick("behind_by"))
    return {
        "images_touched": images,
        "upstream_head_sha": head,
        "upstream_clean": compare["behind_by"] == 0,
        "only_fork_paths": only_fork,
    }


def build(client, kube, config, clock=None):
    clock = clock or (lambda: datetime.now(timezone.utc))
    sources = {}

    def source(name, job):
        def run():
            try:
                value = job()
            except Exception as error:
                sources[name] = {"ok": False, "read_at": clock().isoformat(), "error": str(error)}
                raise RuntimeError(f"{name}: {error}") from error
            sources[name] = {"ok": True, "read_at": clock().isoformat()}
            return value

        return run

    def issues_job():
        found = collect.repo_issues(client, config["fork"])
        project = collect.project_issues(client, config["owner"], config["project"])
        for number, item in project.items():
            if number in found:
                found[number]["priority"] = item["priority"]
                found[number]["in_project"] = True
        open_issues = {n: i for n, i in found.items() if i["state"] == "open"}
        collect.add_blockers(client, config["fork"], open_issues)
        collect.add_children(client, config["fork"], found)
        for number, item in project.items():
            if number not in found:
                found[number] = {**item, "title": None, "in_project": True, "created_at": None, "closed_at": None}
        return found

    issues, forks, upstream, deploy, totals, upstream_issues = collect.parallel(
        lambda job: job(),
        [
            source("fork issues and Project", issues_job),
            source("fork pull requests", lambda: collect.fork_prs(client, config["owner"], config["fork_name"])),
            source("upstream pull requests", lambda: collect.upstream_prs(client, config["upstream"], config["owner"])),
            source("cluster", kube),
            source("GitHub totals", lambda: collect.github_totals(client, config["fork"], config["upstream"], config["owner"])),
            source("upstream issues", lambda: collect.upstream_open_issues(client, config["upstream"], config["owner"])),
        ],
        workers=6,
    )
    try:
        runs = source("upstream submission runs", lambda: collect.submission_runs(client, config["fork"], forks, {up["head_ref"] for up in upstream.values()}))()
    except RuntimeError:
        runs = None
    wanted = {}
    for number in issues:
        pr_number = table.fork_pr_for_issue(number, forks)
        pr = forks.get(pr_number)
        if pr and pr["merged"]:
            wanted[pr_number] = pr
    for up in upstream.values():
        pr_number = table.fork_pr_for_upstream(up, forks)
        pr = forks.get(pr_number)
        if pr and pr["merged"]:
            wanted[pr_number] = pr
    standalone = [n for n, pr in forks.items() if pr["merged"] and n not in wanted and not any(i in issues for i in pr["issues"])]
    numbers = list(wanted)
    merged_together = {n: [m for m, other in forks.items() if other["merged"] and m != n and set(other["issues"]) & set(wanted[n]["issues"])] for n in numbers}
    meta = dict(zip(numbers, collect.parallel(lambda n: pr_meta(client, config, n, wanted[n], upstream, merged_together[n]), numbers)))
    trees = (collect.tree_blobs(client, config["fork"], "main"), collect.tree_blobs(client, config["upstream"], "main")) if standalone else (None, None)
    meta.update(zip(standalone, collect.parallel(lambda n: light_meta(client, config, n, forks[n], trees), standalone)))
    labelled = sorted({n for pr in wanted.values() for n in pr["issues"][:1]} | {n for n in issues if table.fork_pr_for_issue(n, forks) in wanted})
    events = dict(zip(labelled, collect.parallel(lambda n: label_events(client, config["fork"], n), labelled)))
    if deploy is None:
        sources["cluster"] = {"ok": None, "read_at": clock().isoformat(), "error": "not read by this export"}
    return {
        "issues": issues,
        "fork_prs": forks,
        "upstream_prs": upstream,
        "pr_meta": meta,
        "label_events": events,
        "deploy": deploy,
        "heartbeat_at": None,
        "sources": sources,
        "totals": totals,
        "upstream_open_issues": upstream_issues,
        "submission_runs": runs,
    }


def light_meta(client, config, number, pr, trees=(None, None)):
    files = collect.pr_files(client, config["fork"], number)
    groups = collect.load_classify()(files)
    return {
        "images_touched": [name for name in ("frontend", "backend") if groups.get(name)],
        "upstream_head_sha": pr["head_sha"],
        "upstream_clean": False,
        "only_fork_paths": collect.load_fork_only()(files),
        "in_upstream": collect.files_in_upstream(files, *trees),
    }
