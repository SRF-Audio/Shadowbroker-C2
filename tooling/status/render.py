import html
import json

PUBLISHED_FIELDS = [
    "priority",
    "issue",
    "issue_state",
    "fork_pr_status",
    "upstream_issues",
    "upstream_pr",
    "upstream_pr_status",
    "fork_blocked_by",
    "upstream_blocked_by",
]

HEADERS = [
    "Priority",
    "Fork issue",
    "Fork issue status",
    "Fork PR status",
    "Upstream issue",
    "Upstream PR",
    "Upstream PR status",
    "Fork dependencies",
    "Upstream dependencies",
]


def published(row):
    return {key: row[key] for key in PUBLISHED_FIELDS} | {"fork_pr": row["fork_pr"]}


def refs(numbers):
    return ", ".join(f"#{n}" for n in numbers) if numbers else "none"


def cells(row):
    return [
        "" if row["priority"] is None else str(row["priority"]),
        f"#{row['issue']}",
        row["issue_state"],
        (f"#{row['fork_pr']} " if row["fork_pr"] else "") + row["fork_pr_status"],
        refs(row["upstream_issues"]),
        f"#{row['upstream_pr']}" if row["upstream_pr"] else "none",
        row["upstream_pr_status"],
        refs(row["fork_blocked_by"]),
        refs(row["upstream_blocked_by"]),
    ]


def markdown(rows):
    lines = ["| " + " | ".join(HEADERS) + " |", "|" + "---|" * len(HEADERS)]
    lines += ["| " + " | ".join(cells(row)) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def document(rows):
    return json.dumps([published(row) for row in rows], indent=2, sort_keys=True) + "\n"


def readme_status(row, committed):
    if committed is None:
        return "unknown"
    match = [entry for entry in committed if entry["issue"] == row["issue"]]
    if not match:
        return "missing"
    return "current" if match[0] == published(row) else "stale"


def page(rows, committed, meta):
    waiting = [r for r in rows if r["next_owner"] == "Owner"]
    head = "".join(f"<th>{html.escape(h)}</th>" for h in HEADERS + ["README", "Next"])
    body = []
    for row in rows:
        values = cells(row) + [readme_status(row, committed), f"{row['next_owner']}: {row['next']}"]
        body.append("<tr>" + "".join(f"<td>{html.escape(v)}</td>" for v in values) + "</tr>")
    banner = "".join(f"<p class='bad'>{html.escape(w)}</p>" for w in meta.get("warnings", []))
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Fork status</title>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<style>body{font:14px system-ui;margin:16px}table{border-collapse:collapse}"
        "td,th{border:1px solid #8884;padding:4px 8px;text-align:left}.bad{color:#b3261e;font-weight:600}</style>"
        "</head><body><h1>Fork status</h1>"
        f"<p>Data as of {html.escape(meta['generated_at'])}. Waiting on the owner: {len(waiting)}.</p>"
        f"{banner}<table><tr>{head}</tr>{''.join(body)}</table></body></html>"
    )
