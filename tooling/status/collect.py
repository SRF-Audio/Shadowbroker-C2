import importlib.util
import json
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

API = "https://api.github.com"

ROOT = Path(__file__).resolve().parents[2]


def load_classify():
    spec = importlib.util.spec_from_file_location("changed_paths", ROOT / "tooling" / "ci" / "changed_paths.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rules = json.loads((ROOT / "tooling" / "ci" / "paths.json").read_text())
    return lambda files: module.classify(files, rules)


class HttpError(RuntimeError):
    def __init__(self, status, url):
        super().__init__(f"{status} {url}")
        self.status = status


def missing(error):
    return getattr(error, "status", None) == 404


def or_default(call, default):
    try:
        return call()
    except RuntimeError as error:
        if missing(error):
            return default
        raise


class GitHub:
    def __init__(self, token, opener=None):
        self.token = token
        self.opener = opener or urllib.request.urlopen
        self.cache = {}
        self.used = set()
        self.limits = {}

    def request(self, url, body=None, keep=None):
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "fork-status",
        }
        data = None if body is None else json.dumps(body).encode()
        self.used.add(url)
        if data is None and url in self.cache:
            headers["If-None-Match"] = self.cache[url][0]
        request = urllib.request.Request(url, data=data, headers=headers)
        try:
            with self.opener(request, timeout=30) as response:
                self.note_limit(response.headers)
                payload = json.load(response)
                if keep is not None:
                    payload = keep(payload)
                link = response.headers.get("Link", "")
                etag = response.headers.get("ETag")
                if data is None and etag:
                    self.cache[url] = (etag, payload, link)
                return payload, link
        except urllib.error.HTTPError as error:
            if error.code == 304 and url in self.cache:
                return self.cache[url][1], self.cache[url][2]
            raise HttpError(error.code, url) from error

    def sweep(self):
        used, self.used = self.used, set()
        self.cache = {url: entry for url, entry in self.cache.items() if url in used}

    def note_limit(self, headers):
        resource = headers.get("X-RateLimit-Resource")
        remaining = headers.get("X-RateLimit-Remaining")
        if resource and remaining is not None:
            self.limits[resource] = {"remaining": int(remaining), "limit": int(headers.get("X-RateLimit-Limit", 0))}

    def get(self, path, keep=None):
        return self.request(f"{API}/{path}", keep=keep)[0]

    def pages(self, path, keep=None):
        url = f"{API}/{path}{'&' if '?' in path else '?'}per_page=100"
        page_keep = None if keep is None else (lambda page: [keep(item) for item in page])
        items = []
        while url:
            data, link = self.request(url, keep=page_keep)
            items.extend(data)
            url = next_link(link)
        return items

    def graphql(self, query, **variables):
        data, _ = self.request(f"{API}/graphql", {"query": query, "variables": variables})
        if data.get("errors"):
            raise RuntimeError(json.dumps(data["errors"]))
        return data["data"]


def next_link(header):
    for part in header.split(","):
        pieces = part.split(";")
        if len(pieces) == 2 and pieces[1].strip() == 'rel="next"':
            return pieces[0].strip().strip("<>")
    return None


PROJECT_QUERY = """
query($login:String!,$number:Int!,$after:String){
  user(login:$login){projectV2(number:$number){items(first:100,after:$after){
    pageInfo{hasNextPage endCursor}
    nodes{
      content{... on Issue{number state}}
      priority:fieldValueByName(name:"Priority"){... on ProjectV2ItemFieldNumberValue{number}}
    }}}}}
"""

FORK_PR_QUERY = """
query($owner:String!,$name:String!,$after:String){
  repository(owner:$owner,name:$name){pullRequests(first:100,after:$after,orderBy:{field:UPDATED_AT,direction:DESC}){
    pageInfo{hasNextPage endCursor}
    nodes{
      id number title state isDraft merged mergedAt headRefName headRefOid
      author{__typename login}
      mergeCommit{oid}
      closingIssuesReferences(first:10){nodes{number}}
      commits(last:1){nodes{commit{statusCheckRollup{state}}}}
    }}}}
"""

UPSTREAM_PR_QUERY = """
query($owner:String!,$name:String!,$after:String){
  repository(owner:$owner,name:$name){pullRequests(first:100,after:$after,orderBy:{field:UPDATED_AT,direction:DESC}){
    pageInfo{hasNextPage endCursor}
    nodes{
      id number title state isDraft merged mergedAt headRefName headRefOid reviewDecision
      headRepositoryOwner{login}
      closingIssuesReferences(first:10){nodes{number}}
    }}}}
"""


def pages(client, query, path, limit=400, **variables):
    nodes = []
    after = ""
    while True:
        data = client.graphql(query, after=after or None, **variables)
        for key in path:
            data = data[key]
        nodes.extend(n for n in data["nodes"] if n)
        info = data["pageInfo"]
        if not info["hasNextPage"] or len(nodes) >= limit:
            return nodes
        after = info["endCursor"]


def project_issues(client, login, number):
    nodes = pages(client, PROJECT_QUERY, ["user", "projectV2", "items"], login=login, number=number)
    issues = {}
    for node in nodes:
        content = node["content"]
        if not content or "number" not in content:
            continue
        priority = node["priority"]["number"] if node.get("priority") else None
        issues[content["number"]] = {
            "state": content["state"].lower(),
            "priority": None if priority is None else int(priority),
            "blocked_by": [],
        }
    return issues


def pick(*keys):
    return lambda item: {key: item.get(key) for key in keys}


def parallel(function, items, workers=8):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(function, items))


def add_blockers(client, repo, issues):
    numbers = list(issues)
    fetched = parallel(lambda n: or_default(lambda: client.pages(f"repos/{repo}/issues/{n}/dependencies/blocked_by", keep=pick("number", "state")), []), numbers)
    for number, found in zip(numbers, fetched):
        issue = issues[number]
        issue["blocked_by"] = sorted(item["number"] for item in found)
        for item in found:
            issues.setdefault(item["number"], {"state": item["state"], "priority": None, "blocked_by": []})


def repo_issues(client, repo):
    items = client.pages(f"repos/{repo}/issues?state=all", keep=pick("number", "node_id", "state", "state_reason", "title", "pull_request", "created_at", "closed_at", "sub_issues_summary"))
    return {
        item["number"]: {
            "node_id": item["node_id"],
            "state": item["state"],
            "closed_reason": item["state_reason"],
            "sub_issue_count": (item["sub_issues_summary"] or {}).get("total", 0),
            "children": [],
            "title": item["title"],
            "priority": None,
            "blocked_by": [],
            "in_project": False,
            "created_at": item["created_at"],
            "closed_at": item["closed_at"],
        }
        for item in items
        if not item["pull_request"]
    }


def add_children(client, repo, issues):
    parents = [n for n, issue in issues.items() if issue.get("sub_issue_count")]
    fetched = parallel(lambda n: or_default(lambda: client.pages(f"repos/{repo}/issues/{n}/sub_issues", keep=pick("number")), []), parents)
    for number, found in zip(parents, fetched):
        issues[number]["children"] = sorted(item["number"] for item in found)


def upstream_open_issues(client, upstream, owner):
    items = client.pages(f"repos/{upstream}/issues?state=open&creator={owner}", keep=pick("number", "node_id", "title", "pull_request"))
    return {item["number"]: {"node_id": item["node_id"], "title": item["title"]} for item in items if not item["pull_request"]}


def search_total(client, query):
    return client.get("search/issues?" + urllib.parse.urlencode({"q": query, "per_page": 1}), keep=pick("total_count"))["total_count"]


def github_totals(client, fork, upstream, owner):
    queries = {
        "fork_issues": f"repo:{fork} is:issue",
        "fork_issues_open": f"repo:{fork} is:issue is:open",
        "fork_prs": f"repo:{fork} is:pr",
        "fork_prs_merged": f"repo:{fork} is:pr is:merged",
        "fork_prs_open": f"repo:{fork} is:pr is:open",
        "upstream_prs": f"repo:{upstream} is:pr author:{owner}",
    }
    return {name: search_total(client, query) for name, query in queries.items()}


def fork_prs(client, owner, name):
    nodes = pages(client, FORK_PR_QUERY, ["repository", "pullRequests"], limit=10000, owner=owner, name=name)
    result = {}
    for node in nodes:
        commit = node["commits"]["nodes"]
        rollup = commit[0]["commit"]["statusCheckRollup"] if commit else None
        result[node["number"]] = {
            "node_id": node["id"],
            "title": node["title"],
            "author_type": (node.get("author") or {}).get("__typename"),
            "merged_at": node["mergedAt"],
            "state": node["state"].lower(),
            "draft": node["isDraft"],
            "merged": node["merged"],
            "merge_sha": node["mergeCommit"]["oid"] if node["mergeCommit"] else None,
            "head_ref": node["headRefName"],
            "head_sha": node["headRefOid"],
            "issues": sorted(n["number"] for n in node["closingIssuesReferences"]["nodes"]),
            "required_checks_passed": bool(rollup and rollup["state"] == "SUCCESS"),
        }
    return result


RUN_STATES = {"waiting": "Waiting for approval", "in_progress": "Running", "queued": "Queued", "pending": "Queued", "requested": "Queued"}
SUBMISSION_CHECK = "upstream-submission"
SUBMISSION_WORKFLOW = "upstream-pr.yml"


def active_submission_runs(client, fork):
    runs = {}
    for state in RUN_STATES:
        found = client.get(f"repos/{fork}/actions/workflows/{SUBMISSION_WORKFLOW}/runs?status={state}&per_page=100", keep=lambda body: [pick("id", "status", "html_url")(run) for run in body["workflow_runs"]])
        for run in found:
            runs[run["id"]] = {"state": RUN_STATES[state], "url": run["html_url"]}
    return runs


def submission_runs(client, fork, forks, upstream_heads):
    active = active_submission_runs(client, fork)
    if not active:
        return {"by_pr": {}, "unmapped": []}
    candidates = {n: pr for n, pr in forks.items() if pr["merged"] and pr["merge_sha"] and pr["head_ref"].startswith("fix/") and pr["head_ref"] not in upstream_heads}
    numbers = sorted(candidates)
    keep = lambda body: [pick("external_id", "app")(run) for run in body["check_runs"]]
    found = parallel(lambda n: or_default(lambda: client.get(f"repos/{fork}/commits/{candidates[n]['merge_sha']}/check-runs?check_name={SUBMISSION_CHECK}&per_page=100", keep=keep), []), numbers)
    by_pr = {}
    for number, checks in zip(numbers, found):
        for check in checks:
            run = active.get(int(check["external_id"])) if (check["external_id"] or "").isdigit() else None
            if run and (check["app"] or {}).get("slug") == "github-actions":
                by_pr[number] = {**run, "run": int(check["external_id"])}
    mapped = {entry["run"] for entry in by_pr.values()}
    return {"by_pr": by_pr, "unmapped": sorted(set(active) - mapped)}


def review_state(node):
    states = [r["state"] for r in node["latestReviews"]["nodes"]]
    if "CHANGES_REQUESTED" in states:
        return "changes_requested"
    if "APPROVED" in states:
        return "approved"
    return (node["reviewDecision"] or "").lower()


def latest_reviews(reviews):
    latest = {}
    for review in sorted(reviews, key=lambda r: r.get("submitted_at") or ""):
        login = (review.get("user") or {}).get("login")
        if review["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED") and login:
            latest[login] = review
    return [
        {"state": r["state"], "commit": {"oid": r["commit_id"]} if r.get("commit_id") else None}
        for r in latest.values()
        if r["state"] != "DISMISSED"
    ]


MAINTAINER_ROLES = ("OWNER", "MEMBER", "COLLABORATOR")


def maintainer_comment_after_head(comments, head_time, fork_owner):
    for comment in comments:
        author = (comment.get("user") or {}).get("login", "")
        if (
            comment.get("author_association") in MAINTAINER_ROLES
            and author.lower() != fork_owner.lower()
            and comment["created_at"] > head_time
        ):
            return True
    return False


def keep_comment(comment):
    return {
        "user": {"login": (comment.get("user") or {}).get("login", "")},
        "author_association": comment.get("author_association"),
        "created_at": comment.get("created_at"),
    }


def keep_commit(commit):
    return {"commit": {"committer": {"date": commit["commit"]["committer"]["date"]}}}


def keep_review(review):
    return {
        "user": {"login": (review.get("user") or {}).get("login", "")},
        "state": review.get("state"),
        "submitted_at": review.get("submitted_at"),
        "commit_id": review.get("commit_id"),
    }


def open_pr_facts(client, upstream, node, fork_owner):
    number = node["number"]
    pull = client.get(f"repos/{upstream}/pulls/{number}", keep=pick("mergeable_state"))
    comments = client.pages(f"repos/{upstream}/issues/{number}/comments", keep=keep_comment)
    head = client.get(f"repos/{upstream}/commits/{node['headRefOid']}", keep=keep_commit)
    head_time = head["commit"]["committer"]["date"]
    return {
        "conflict": pull.get("mergeable_state") == "dirty",
        "maintainer_commented_after_head": maintainer_comment_after_head(comments, head_time, fork_owner),
    }


def upstream_prs(client, upstream, fork_owner):
    owner, name = upstream.split("/")
    nodes = pages(client, UPSTREAM_PR_QUERY, ["repository", "pullRequests"], limit=10000, owner=owner, name=name)
    nodes = [
        n for n in nodes
        if n["headRepositoryOwner"] and n["headRepositoryOwner"]["login"].lower() == fork_owner.lower()
    ]
    reviews = parallel(lambda n: client.pages(f"repos/{upstream}/pulls/{n['number']}/reviews", keep=keep_review), nodes)
    for node, fetched in zip(nodes, reviews):
        node["latestReviews"] = {"nodes": latest_reviews(fetched)}
    open_nodes = [n for n in nodes if n["state"] == "OPEN"]
    facts = dict(zip((n["number"] for n in open_nodes), parallel(lambda n: open_pr_facts(client, upstream, n, fork_owner), open_nodes)))
    result = {}
    for node in nodes:
        asking = [r for r in node["latestReviews"]["nodes"] if r["state"] == "CHANGES_REQUESTED"]
        result[node["number"]] = {
            "node_id": node["id"],
            "title": node["title"],
            "merged_at": node["mergedAt"],
            "state": node["state"].lower(),
            "draft": node["isDraft"],
            "merged": node["merged"],
            "head_ref": node["headRefName"],
            "head_sha": node["headRefOid"],
            "review": review_state(node),
            "review_commit": next((r["commit"]["oid"] for r in (asking or node["latestReviews"]["nodes"]) if r["commit"]), None),
            "review_stale": bool(asking) and all((r["commit"] or {}).get("oid") != node["headRefOid"] for r in asking),
            "conflict": facts.get(node["number"], {}).get("conflict", False),
            "maintainer_commented_after_head": facts.get(node["number"], {}).get("maintainer_commented_after_head", False),
            "issues": sorted(n["number"] for n in node["closingIssuesReferences"]["nodes"]),
        }
    return result


def pr_files(client, repo, number):
    return [f["filename"] for f in client.pages(f"repos/{repo}/pulls/{number}/files", keep=pick("filename"))]


def images_touched(client, repo, number, classify):
    groups = classify(pr_files(client, repo, number))
    return [name for name in ("frontend", "backend") if groups.get(name)]


def tree_blobs(client, repo, ref):
    tree = client.get(f"repos/{repo}/git/trees/{ref}?recursive=1", keep=pick("tree", "truncated"))
    if tree.get("truncated"):
        return None
    return {entry["path"]: entry["sha"] for entry in tree["tree"] if entry["type"] == "blob"}


def files_in_upstream(files, fork_blobs, upstream_blobs):
    if fork_blobs is None or upstream_blobs is None or not files:
        return None
    return all(fork_blobs.get(name) == upstream_blobs.get(name) for name in files)


def load_fork_only():
    spec = importlib.util.spec_from_file_location("clean_check", ROOT / "tooling" / "upstream" / "clean_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    patterns = module.load_fork_paths()
    return lambda files: bool(files) and all(module.is_fork_path(name, patterns) for name in files)


def ancestry(client, repo):
    cache = {}

    def is_ancestor(ancestor, descendant):
        key = (ancestor, descendant)
        if key not in cache:
            result = or_default(lambda: client.get(f"repos/{repo}/compare/{ancestor}...{descendant}", keep=pick("status")), {"status": "unknown"})
            cache[key] = result["status"] in ("ahead", "identical")
        return cache[key]

    return is_ancestor
