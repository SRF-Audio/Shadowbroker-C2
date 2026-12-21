#!/usr/bin/env python3
"""Reject source comments on added lines, or anywhere in files given to --whole.

Docstrings are allowed. A shebang on line 1 and a Dockerfile parser directive
on line 1 are allowed because they are functional, not commentary.
"""

import argparse
import io
import re
import subprocess
import sys
import tokenize
from pathlib import Path

HASH_SUFFIXES = {".py", ".sh", ".bash", ".yml", ".yaml", ".toml", ".env", ".tpl", ".txt", ".cfg", ".ini"}
HASH_NAMES = {"Dockerfile", "Makefile", ".gitignore", ".dockerignore", ".env.example"}
SLASH_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".css", ".scss"}
SKIP_PARTS = {"node_modules", "schemas", ".next", "dist", "evidence"}
SKIP_NAMES = {"package-lock.json", "uv.lock", "requirements.txt"}
DIRECTIVE = re.compile(r"^#\s*(syntax|escape)\s*=")


def family(path: Path):
    if SKIP_PARTS & set(path.parts) or path.name in SKIP_NAMES:
        return None
    if path.name in HASH_NAMES or path.name.startswith("Dockerfile"):
        return "hash"
    if path.suffix in HASH_SUFFIXES:
        return "hash"
    if path.suffix in SLASH_SUFFIXES:
        return "slash"
    return None


def hash_comment_lines(text: str, suffix: str):
    if suffix == ".py":
        found = set()
        try:
            for tok in tokenize.generate_tokens(io.StringIO(text).readline):
                if tok.type == tokenize.COMMENT:
                    found.add(tok.start[0])
        except (tokenize.TokenError, IndentationError):
            return hash_scan(text)
        return found
    return hash_scan(text)


def hash_scan(text: str):
    found = set()
    in_helm = False
    for number, line in enumerate(text.splitlines(), 1):
        if "{{/*" in line or "{{- /*" in line:
            found.add(number)
            in_helm = "*/" not in line
            continue
        if in_helm:
            found.add(number)
            in_helm = "*/" not in line
            continue
        quote = None
        escaped = False
        for i, ch in enumerate(line):
            if escaped:
                escaped = False
                continue
            if ch == "\\" and quote == '"':
                escaped = True
            elif quote:
                if ch == quote:
                    quote = None
            elif ch in "'\"":
                quote = ch
            elif ch == "#" and (i == 0 or line[i - 1].isspace()):
                found.add(number)
                break
    return found


def slash_scan(text: str):
    found = set()
    quote = None
    block = False
    escaped = False
    line = 1
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch == "\n":
            line += 1
            escaped = False
            if quote in ("'", '"'):
                quote = None
        elif block:
            found.add(line)
            if ch == "*" and nxt == "/":
                block = False
                i += 1
        elif quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
        elif ch in "'\"`":
            quote = ch
        elif ch == "/" and nxt == "/":
            found.add(line)
            while i < n and text[i] != "\n":
                i += 1
            continue
        elif ch == "/" and nxt == "*":
            block = True
            found.add(line)
            i += 1
        i += 1
    return found


def comment_lines(path: Path, text: str):
    kind = family(path)
    if kind is None:
        return set()
    lines = hash_comment_lines(text, path.suffix) if kind == "hash" else slash_scan(text)
    first = text.splitlines()[0] if text else ""
    if 1 in lines and (first.startswith("#!") or (path.name.startswith("Dockerfile") and DIRECTIVE.match(first))):
        lines = lines - {1}
    return lines


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def added_lines(diff_args):
    result = {}
    current = None
    for raw in git("diff", "--unified=0", "--diff-filter=AM", *diff_args).splitlines():
        if raw.startswith("+++ b/"):
            current = Path(raw[6:])
            result.setdefault(current, set())
        elif raw.startswith("@@") and current is not None:
            match = re.search(r"\+(\d+)(?:,(\d+))?", raw)
            start = int(match.group(1))
            count = int(match.group(2)) if match.group(2) is not None else 1
            result[current].update(range(start, start + count))
    return result


def content(path: Path, staged: bool) -> str:
    if staged:
        return git("show", f":{path.as_posix()}")
    return path.read_text(encoding="utf-8", errors="replace")


def violations(targets, staged: bool):
    out = []
    for path, wanted in targets.items():
        if not path.exists() and not staged:
            continue
        hits = comment_lines(path, content(path, staged))
        for number in sorted(hits if wanted is None else hits & wanted):
            out.append(f"{path}:{number}")
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--staged", action="store_true")
    group.add_argument("--base")
    parser.add_argument("--whole", nargs="*", default=[])
    args = parser.parse_args(argv)

    targets = {}
    staged = False
    if args.staged:
        staged = True
        targets.update(added_lines(["--cached"]))
    elif args.base:
        targets.update(added_lines([f"{args.base}...HEAD"]))
    for root in args.whole:
        base = Path(root)
        files = [base] if base.is_file() else sorted(p for p in base.rglob("*") if p.is_file())
        for file in files:
            targets[file] = None

    found = violations(targets, staged and not args.whole)
    if found:
        print("comments are not allowed (put rationale in AGENTS.md):", file=sys.stderr)
        for item in found:
            print(f"  {item}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
