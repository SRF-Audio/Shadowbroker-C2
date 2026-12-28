#!/usr/bin/env python3
"""Commit new image tags and digests to utility-scripts so Argo CD deploys images the fork has built from a passing main commit."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import registry

DEPLOY_REPOSITORY = "SRF-Audio/utility-scripts"
DEPLOY_BRANCH = "main"
DEPLOY_URL = f"ssh://git@ssh.github.com:443/{DEPLOY_REPOSITORY}.git"
PUBLISH_WORKFLOW = "docker-publish.yml"
COMPONENTS = {
    "frontend": {
        "file": "argocd/apps/apps/shadowbroker.yml",
        "pattern": r"(repository: ghcr\.io/srf-audio/shadowbroker-c2-frontend\n\s+tag: )sha-([0-9a-f]{12})@(sha256:[0-9a-f]{64})",
    },
    "backend": {
        "file": "argocd/apps/apps/shadowbroker.yml",
        "pattern": r"(repository: ghcr\.io/srf-audio/shadowbroker-c2-backend\n\s+tag: )sha-([0-9a-f]{12})@(sha256:[0-9a-f]{64})",
    },
    "status": {
        "file": "k8s/shadowbroker_status/deployment.yml",
        "pattern": r"(image: ghcr\.io/srf-audio/shadowbroker-c2-status:)sha-([0-9a-f]{12})@(sha256:[0-9a-f]{64})",
    },
}


def read_pin(text, component):
    matches = re.findall(COMPONENTS[component]["pattern"], text)
    if len(matches) != 1:
        raise SystemExit(f"{component}: expected exactly one pin, found {len(matches)}")
    return matches[0][1], matches[0][2]


def write_pin(text, component, short, digest):
    read_pin(text, component)
    return re.sub(COMPONENTS[component]["pattern"], lambda m: f"{m[1]}sha-{short}@{digest}", text, count=1)


def decide(current_short, candidate_short, ordering, previously_deployed, current_digest=None, candidate_digest=None):
    if current_short == candidate_short or (current_digest is not None and current_digest == candidate_digest):
        return "keep", "already deployed"
    if previously_deployed:
        return "keep", "this image was deployed before and has since been replaced or reverted"
    if ordering != "ahead":
        return "keep", f"the commit is not ahead of the deployed one (GitHub compare says {ordering})"
    return "pin", "newer build of main"


def api(path, token):
    request = urllib.request.Request(
        f"https://api.github.com/{path}",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"},
    )
    for attempt in range(1, 5):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == 4:
                raise
        except urllib.error.URLError:
            if attempt == 4:
                raise
        time.sleep(attempt * 5)


def known_hosts(token):
    keys = [key for key in api("meta", token)["ssh_keys"] if key.startswith("ssh-ed25519 ")]
    if len(keys) != 1:
        raise SystemExit(f"expected one ed25519 host key from GitHub, found {len(keys)}")
    return f"[ssh.github.com]:443 {keys[0]}\n"


def publish_passed(repository, sha, token):
    runs = api(f"repos/{repository}/actions/workflows/{PUBLISH_WORKFLOW}/runs?head_sha={sha}&event=push&branch=main&status=success&per_page=1", token)
    return runs["total_count"] > 0


def compare_status(repository, base_short, head_sha, token):
    try:
        return api(f"repos/{repository}/compare/{base_short}...{head_sha}", token)["status"]
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return "unknown"
        raise


def image_digest(repository, component, short):
    host, repo, reference = registry.parse_ref(f"ghcr.io/{repository.lower()}-{component}:sha-{short}")
    try:
        return registry.connect(host).manifest(repo, reference)[2]
    except SystemExit:
        return None


def deployed_before(checkout, path, digest):
    out = subprocess.run(
        ["git", "-C", str(checkout), "log", "--format=%H", "-S", digest, "--", path], check=True, capture_output=True, text=True
    )
    return bool(out.stdout.strip())


def plan(repository, sha, checkout, token):
    short = sha[:12]
    rows = []
    if not publish_passed(repository, sha, token):
        return [], f"No successful Docker Publish run for {short} on main, so nothing deploys."
    for component, spec in COMPONENTS.items():
        path = checkout / spec["file"]
        current_short, current_digest = read_pin(path.read_text(encoding="utf-8"), component)
        digest = image_digest(repository, component, short)
        if digest is None:
            rows.append((component, "keep", f"no image built for {short}", current_short, None))
            continue
        ordering = "identical" if current_short == short else compare_status(repository, current_short, sha, token)
        action, reason = decide(current_short, short, ordering, deployed_before(checkout, spec["file"], digest), current_digest, digest)
        rows.append((component, action, reason, current_short, digest))
    return rows, None


def run(*args, env=None, cwd=None):
    done = subprocess.run(args, capture_output=True, text=True, env=env, cwd=cwd)
    if done.returncode != 0:
        raise SystemExit(f"{' '.join(args[:3])} failed with {done.returncode}: {done.stderr.strip()}")
    return done.stdout


def summary(lines):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    text = "\n".join(lines) + "\n"
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(text)
    print(text)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--sha", required=True)
    parser.add_argument("--run-url", default="")
    args = parser.parse_args(argv)
    repository = os.environ["GITHUB_REPOSITORY"]
    token = os.environ["GITHUB_TOKEN"]
    key = os.environ.get("DEPLOY_SSH_KEY", "")
    if not key.strip():
        raise SystemExit("DEPLOY_SSH_KEY is empty: add it as a secret of the deploy environment")
    work = Path(tempfile.mkdtemp(prefix="deploy-pins-"))
    try:
        key_file = work / "key"
        key_file.write_text(key.rstrip("\n") + "\n", encoding="utf-8")
        key_file.chmod(0o600)
        hosts = work / "known_hosts"
        hosts.write_text(known_hosts(token), encoding="utf-8")
        env = dict(os.environ)
        env["GIT_SSH_COMMAND"] = f"ssh -i {key_file} -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile={hosts}"
        checkout = work / "deploy"
        run("git", "clone", "--quiet", "--branch", DEPLOY_BRANCH, DEPLOY_URL, str(checkout), env=env)
        run("git", "-C", str(checkout), "config", "user.name", "ShadowBroker-C2 deploy", env=env)
        run("git", "-C", str(checkout), "config", "user.email", "shadowbroker-c2-deploy@users.noreply.github.com", env=env)
        for attempt in range(1, 6):
            rows, blocked = plan(repository, args.sha, checkout, token)
            report = [f"## Deploy for {args.sha[:12]}", ""]
            if blocked:
                summary(report + [blocked])
                return 0
            report += [f"- {component}: {action}, {reason}" for component, action, reason, _, _ in rows]
            changes = [row for row in rows if row[1] == "pin"]
            if not changes:
                summary(report)
                return 0
            for component, _, _, _, digest in changes:
                path = checkout / COMPONENTS[component]["file"]
                path.write_text(write_pin(path.read_text(encoding="utf-8"), component, args.sha[:12], digest), encoding="utf-8")
            names = ", ".join(row[0] for row in changes)
            message = (
                f"Deploy ShadowBroker-C2 {args.sha[:12]}: {names}\n\n"
                + "".join(f"{row[0]}: sha-{row[3]} -> sha-{args.sha[:12]}@{row[4]}\n" for row in changes)
                + f"\nFork-Commit: {args.sha}\nFork-Run: {args.run_url}\n"
            )
            run("git", "-C", str(checkout), "commit", "--quiet", "-a", "-m", message, env=env)
            pushed = subprocess.run(["git", "-C", str(checkout), "push", "--quiet", "origin", f"HEAD:{DEPLOY_BRANCH}"], env=env, capture_output=True, text=True)
            if pushed.returncode == 0:
                summary(report + ["", f"Committed {run('git', '-C', str(checkout), 'rev-parse', '--short', 'HEAD', env=env).strip()} to {DEPLOY_REPOSITORY}."])
                return 0
            run("git", "-C", str(checkout), "reset", "--quiet", "--hard", f"origin/{DEPLOY_BRANCH}", env=env)
            run("git", "-C", str(checkout), "pull", "--quiet", "--ff-only", "origin", DEPLOY_BRANCH, env=env)
            time.sleep(attempt * 3)
        raise SystemExit(f"could not push to {DEPLOY_REPOSITORY} after 5 attempts")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
