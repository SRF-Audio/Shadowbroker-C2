import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
README = ROOT / ".github" / "README.md"
DOCUMENT = ROOT / "docs" / "fork-status.json"
START = "<details>\n<summary><h2>Work status</h2></summary>"
END = "<details>\n<summary><h2>Features that differ from ShadowBroker</h2></summary>"


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def section(rows, repos, render):
    return (
        f"{START}\n\n"
        "Generated from GitHub by the Register workflow. The live version, with deployment and review detail, is the status page.\n\n"
        f"{render.markdown(rows, repos, readme=True)}\n"
        "</details>\n\n"
    )


def splice(text, block):
    start = text.index(START)
    end = text.index(END)
    return text[:start] + block + text[end:]


def update(rows, repos, readme_text, render):
    return splice(readme_text, section(rows, repos, render)), render.document(rows)


def main():
    render = load("render")
    data = json.loads(Path(sys.argv[1]).read_text())
    repos = {"fork": data["meta"]["fork"], "upstream": data["meta"]["upstream"]}
    readme, document = update(data["rows"], repos, README.read_text(), render)
    README.write_text(readme)
    DOCUMENT.parent.mkdir(parents=True, exist_ok=True)
    DOCUMENT.write_text(document)


if __name__ == "__main__":
    main()
