import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT_TITLE = "ShadowBroker-C2 pipeline"
PRIORITY_FIELD = "Priority"
VERIFIED_LABEL = "verified-live"
HERE = Path(__file__).resolve().parent
REPO = os.environ["GITHUB_REPOSITORY"]
OWNER, NAME = REPO.split("/")


def graphql(query, **variables):
    args = ["gh", "api", "graphql", "-f", f"query={query}"]
    for key, value in variables.items():
        flag = "-F" if isinstance(value, (int, float)) else "-f"
        args += [flag, f"{key}={value}"]
    result = subprocess.run(args, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        sys.exit(f"graphql failed: {result.stderr.strip()}")
    payload = json.loads(result.stdout)
    if payload.get("errors"):
        sys.exit(f"graphql errors: {json.dumps(payload['errors'])}")
    return payload["data"]


def rest(method, path, **fields):
    args = ["gh", "api", "-X", method, path]
    for key, value in fields.items():
        args += ["-F", f"{key}={value}"]
    result = subprocess.run(
        args,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "GH_TOKEN": os.environ["REPO_TOKEN"]},
    )
    return result


def owner_id():
    return graphql("query($l:String!){user(login:$l){id}}", l=OWNER)["user"]["id"]


def find_project():
    data = graphql(
        "query($l:String!){user(login:$l){projectsV2(first:50){nodes{id title number}}}}",
        l=OWNER,
    )
    for node in data["user"]["projectsV2"]["nodes"]:
        if node["title"] == PROJECT_TITLE:
            return node
    return None


def ensure_project():
    project = find_project()
    if project:
        return project
    data = graphql(
        "mutation($o:ID!,$t:String!){createProjectV2(input:{ownerId:$o,title:$t}){projectV2{id title number}}}",
        o=owner_id(),
        t=PROJECT_TITLE,
    )
    return data["createProjectV2"]["projectV2"]


def ensure_priority_field(project_id):
    data = graphql(
        "query($p:ID!){node(id:$p){... on ProjectV2{fields(first:50){nodes{... on ProjectV2Field{id name}}}}}}",
        p=project_id,
    )
    for node in data["node"]["fields"]["nodes"]:
        if node and node.get("name") == PRIORITY_FIELD:
            return node["id"]
    data = graphql(
        "mutation($p:ID!,$n:String!){createProjectV2Field(input:{projectId:$p,dataType:NUMBER,name:$n}){projectV2Field{... on ProjectV2Field{id}}}}",
        p=project_id,
        n=PRIORITY_FIELD,
    )
    return data["createProjectV2Field"]["projectV2Field"]["id"]


def link_repository(project_id):
    repo_id = graphql(
        "query($o:String!,$n:String!){repository(owner:$o,name:$n){id}}",
        o=OWNER,
        n=NAME,
    )["repository"]["id"]
    graphql(
        "mutation($p:ID!,$r:ID!){linkProjectV2ToRepository(input:{projectId:$p,repositoryId:$r}){repository{id}}}",
        p=project_id,
        r=repo_id,
    )


def issue_ids(number):
    data = graphql(
        "query($o:String!,$n:String!,$i:Int!){repository(owner:$o,name:$n){issue(number:$i){id databaseId state}}}",
        o=OWNER,
        n=NAME,
        i=number,
    )
    issue = data["repository"]["issue"]
    return issue["id"], issue["databaseId"], issue["state"]


def set_priority(project_id, field_id, number, rank):
    node_id, _, state = issue_ids(number)
    if state != "OPEN":
        print(f"skip #{number}: {state}")
        return
    item = graphql(
        "mutation($p:ID!,$c:ID!){addProjectV2ItemById(input:{projectId:$p,contentId:$c}){item{id}}}",
        p=project_id,
        c=node_id,
    )["addProjectV2ItemById"]["item"]["id"]
    graphql(
        "mutation($p:ID!,$i:ID!,$f:ID!,$v:Float!){updateProjectV2ItemFieldValue(input:{projectId:$p,itemId:$i,fieldId:$f,value:{number:$v}}){projectV2Item{id}}}",
        p=project_id,
        i=item,
        f=field_id,
        v=float(rank),
    )
    print(f"#{number} priority {rank}")


def ensure_label():
    result = rest(
        "POST",
        f"repos/{REPO}/labels",
        name=VERIFIED_LABEL,
        color="0e8a16",
        description="Owner verified this change on the live deployment",
    )
    print(f"label: {'created' if result.returncode == 0 else 'exists'}")


def ensure_dependencies(blocked_by):
    for blocked, blockers in blocked_by.items():
        _, blocked_db_id, _ = issue_ids(int(blocked))
        for blocker in blockers:
            _, blocker_db_id, _ = issue_ids(blocker)
            result = rest(
                "POST",
                f"repos/{REPO}/issues/{blocked}/dependencies/blocked_by",
                issue_id=blocker_db_id,
            )
            outcome = "added" if result.returncode == 0 else "exists or refused"
            print(f"#{blocked} blocked by #{blocker}: {outcome}")


def main():
    order = json.loads((HERE / "priorities.json").read_text())["order"]
    blocked_by = json.loads((HERE / "dependencies.json").read_text())["blocked_by"]
    if len(order) != len(set(order)):
        sys.exit("priorities.json lists an issue twice")
    project = ensure_project()
    field_id = ensure_priority_field(project["id"])
    link_repository(project["id"])
    ensure_label()
    for rank, number in enumerate(order, start=1):
        set_priority(project["id"], field_id, number, rank)
    ensure_dependencies(blocked_by)
    print(f"project {project['number']} ready")


if __name__ == "__main__":
    main()
