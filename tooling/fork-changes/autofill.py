KIND_BY_LABEL = {"bug": "fix", "fix": "fix", "enhancement": "feature", "feature": "feature", "tooling": "tooling"}


def docs_only(files):
    return bool(files) and all(path.startswith("docs/") or path.endswith(".md") for path in files)


def kind_for(issues, labels=()):
    names = [label for issue in issues for label in issue["labels"]] + list(labels)
    kinds = {KIND_BY_LABEL[label] for label in names if label in KIND_BY_LABEL}
    for wanted in ("feature", "fix", "tooling"):
        if wanted in kinds:
            return wanted
    return "unclassified"


def upstream_for(head_ref, upstream_prs):
    wanted = {head_ref, f"{head_ref}-upstream"}
    found = [u for u in upstream_prs if u["head_ref"] in wanted]
    live = [u for u in found if u["state"] == "open" or u["merged"]]
    return max(live or found, key=lambda u: u["number"]) if found else None


def add_missing(manifest, missing_prs, data):
    added = []
    for number in missing_prs:
        info = data["merged_prs"].get(str(number))
        if info is None:
            continue
        if docs_only(info["files"]):
            manifest["ignore"]["prs"].append(number)
            continue
        entry = {
            "title": info["title"],
            "kind": kind_for(info["issues"], info.get("labels", ())),
            "pr": number,
            "fork_issues": sorted(i["number"] for i in info["issues"]),
        }
        manifest["changes"].append(entry)
        added.append(number)
    return added


def reclassify(manifest, data):
    for change in manifest["changes"]:
        info = data["merged_prs"].get(str(change.get("pr")))
        if info is not None and change["kind"] == "unclassified":
            change["kind"] = kind_for(info["issues"], info.get("labels", ()))


def link_upstream(manifest, data, resolves):
    for change in manifest["changes"]:
        info = data["merged_prs"].get(str(change.get("pr")))
        if info is None or change.get("upstream_pr"):
            continue
        upstream = upstream_for(info["head_ref"], data["upstream_prs"])
        if upstream is None:
            continue
        change["upstream_branch"] = upstream["head_ref"]
        change["upstream_pr"] = upstream["number"]
        commit = upstream["merge_commit"]
        if upstream["merged"] and commit and resolves(commit):
            change["merged_upstream"] = {"commit": commit}


def autofill(manifest, missing_prs, data, resolves):
    added = add_missing(manifest, missing_prs, data)
    reclassify(manifest, data)
    link_upstream(manifest, data, resolves)
    return added
