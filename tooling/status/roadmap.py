import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
README = ROOT / ".github" / "README.md"
START = "## Roadmap"
END = "<details>\n<summary><h2>Work status</h2></summary>"
BOOKKEEPING_HEADS = ("bot/", "docs/register-")
GROUPS = [
    ("Epics", "epic"),
    ("Bugs", "bug"),
    ("Research spikes", "research"),
    ("Data layers", "data-source"),
    ("Deployment and tooling", ("helm", "tooling")),
]
OTHER = "Features and improvements"


def group_of(issue):
    labels = set(issue["labels"])
    for title, wanted in GROUPS:
        wanted = {wanted} if isinstance(wanted, str) else set(wanted)
        if labels & wanted:
            return title
    return OTHER


def line(repo, item):
    return f"- [#{item['number']}](https://github.com/{repo}/issues/{item['number']}) {item['title']}"


def section(data):
    repo = data["repo"]
    issues = [i for i in data["issues"] if not i["bot"]]
    out = [
        START,
        "",
        "This is the roadmap for ShadowBroker-C2: its open issues and open pull requests, generated from GitHub.",
    ]
    pulls = [p for p in data["pulls"] if not p["head"].startswith(BOOKKEEPING_HEADS)]
    if pulls:
        out += ["", "### Open pull requests", ""]
        for pull in pulls:
            state = "draft" if pull["draft"] else "ready for review"
            out.append(f"- [#{pull['number']}](https://github.com/{repo}/pull/{pull['number']}) {pull['title']} ({state})")
    for title in [g[0] for g in GROUPS] + [OTHER]:
        members = [i for i in issues if group_of(i) == title]
        if members:
            out += ["", f"### {title}", ""] + [line(repo, i) for i in members]
    return "\n".join(out) + "\n\n"


def splice(text, block):
    start = text.index(START)
    end = text.index(END)
    return text[:start] + block + text[end:]


def main():
    data = json.loads(Path(sys.argv[1]).read_text())
    README.write_text(splice(README.read_text(), section(data)))


if __name__ == "__main__":
    main()
