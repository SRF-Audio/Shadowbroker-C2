import importlib.util
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_classify():
    spec = importlib.util.spec_from_file_location("changed_paths", ROOT / "tooling" / "ci" / "changed_paths.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rules = json.loads((ROOT / "tooling" / "ci" / "paths.json").read_text())
    return lambda files: module.classify(files, rules)


class GitHub:
    def __init__(self, token):
        self.token = token

    def run(self, args):
        result = subprocess.run(
            ["gh", "api", *args],
            capture_output=True,
            text=True,
            check=False,
            env={"GH_TOKEN": self.token, "PATH": "/usr/bin:/bin:/usr/local/bin"},
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip())
        return json.loads(result.stdout) if result.stdout.strip() else None

    def rest(self, path):
        return self.run(["--paginate", "--slurp", path]) if "per_page" in path else self.run([path])

    def graphql(self, query, **variables):
        args = ["graphql", "-f", f"query={query}"]
        for key, value in variables.items():
            args += ["-F" if isinstance(value, int) else "-f", f"{key}={value}"]
        data = self.run(args)
        if data.get("errors"):
            raise RuntimeError(json.dumps(data["errors"]))
        return data["data"]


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
      number state isDraft merged headRefName headRefOid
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
      number state isDraft merged headRefName headRefOid reviewDecision
      headRepositoryOwner{login}
      closingIssuesReferences(first:10){nodes{number}}
    }}}}
"""


def pages(client, query, path, limit=400, **variables):
    nodes = []
    after = ""
    while True:
        data = client.graphql(query, after=after, **variables) if after else client.graphql(query, **variables)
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


def add_blockers(client, repo, issues):
    for number, issue in issues.items():
        found = client.run([f"repos/{repo}/issues/{number}/dependencies/blocked_by"]) or []
        issue["blocked_by"] = sorted(item["number"] for item in found)
        for item in found:
            issues.setdefault(item["number"], {"state": item["state"], "priority": None, "blocked_by": []})


def fork_prs(client, owner, name):
    nodes = pages(client, FORK_PR_QUERY, ["repository", "pullRequests"], owner=owner, name=name)
    result = {}
    for node in nodes:
        commit = node["commits"]["nodes"]
        rollup = commit[0]["commit"]["statusCheckRollup"] if commit else None
        result[node["number"]] = {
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


def upstream_prs(client, upstream, fork_owner):
    owner, name = upstream.split("/")
    nodes = pages(client, UPSTREAM_PR_QUERY, ["repository", "pullRequests"], owner=owner, name=name)
    result = {}
    for node in nodes:
        head_owner = node["headRepositoryOwner"]
        if not head_owner or head_owner["login"].lower() != fork_owner.lower():
            continue
        result[node["number"]] = {
            "state": node["state"].lower(),
            "draft": node["isDraft"],
            "merged": node["merged"],
            "head_ref": node["headRefName"],
            "head_sha": node["headRefOid"],
            "review": (node["reviewDecision"] or "").lower(),
            "issues": sorted(n["number"] for n in node["closingIssuesReferences"]["nodes"]),
        }
    return result


def images_touched(client, repo, number, classify):
    files = client.run(["--paginate", "--slurp", f"repos/{repo}/pulls/{number}/files?per_page=100"])
    names = [f["filename"] for page in files for f in page]
    groups = classify(names)
    return [name for name in ("frontend", "backend") if groups.get(name)]


def ancestry(client, repo):
    cache = {}

    def is_ancestor(ancestor, descendant):
        key = (ancestor, descendant)
        if key not in cache:
            result = client.run([f"repos/{repo}/compare/{ancestor}...{descendant}"])
            cache[key] = result["status"] in ("ahead", "identical")
        return cache[key]

    return is_ancestor



def pinned_images_at(client, repo, path, revision):
    import base64
    import re

    pattern = re.compile(r"repository:\s*(?P<repo>\S+)\s+tag:\s*sha-(?P<sha>[0-9a-f]{7,40})@sha256:[0-9a-f]{64}")
    data = client.run([f"repos/{repo}/contents/{path}?ref={revision}"])
    text = base64.b64decode(data["content"]).decode()
    images = {}
    for match in pattern.finditer(text):
        for name in ("frontend", "backend"):
            if match.group("repo").endswith(f"-{name}"):
                images[name] = match.group("sha")
    return images
