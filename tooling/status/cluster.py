import json
import re
import ssl
import urllib.request
from pathlib import Path

TOKEN_PATH = Path("/var/run/secrets/kubernetes.io/serviceaccount/token")
CA_PATH = Path("/var/run/secrets/kubernetes.io/serviceaccount/ca.crt")
IMAGE_PATTERN = re.compile(r"^(?P<repo>[^:@]+):sha-(?P<sha>[0-9a-f]{7,40})@sha256:(?P<digest>[0-9a-f]{64})$")
IMAGE_IDS = re.compile(r"sha256:(?P<digest>[0-9a-f]{64})")


def parse_pinned(image):
    match = IMAGE_PATTERN.match(image)
    if not match:
        return None
    return match.group("repo"), match.group("sha"), match.group("digest")


def component(repo):
    for name in ("frontend", "backend"):
        if repo.endswith(f"-{name}"):
            return name
    return None


def running_images(pods):
    images = {}
    for pod in pods["items"]:
        phase = pod["status"].get("phase")
        for status in pod["status"].get("containerStatuses", []):
            pinned = parse_pinned(status["image"]) or parse_pinned(spec_image(pod, status["name"]))
            if not pinned:
                continue
            name = component(pinned[0])
            if not name:
                continue
            digest = IMAGE_IDS.search(status.get("imageID", ""))
            matches = bool(digest) and digest.group("digest") == pinned[2]
            entry = images.setdefault(name, {"revision": pinned[1], "digest": pinned[2], "ready": True})
            entry["ready"] = entry["ready"] and phase == "Running" and status.get("ready", False) and matches
            if entry["revision"] != pinned[1]:
                entry["ready"] = False
    return images


def spec_image(pod, container):
    for spec in pod["spec"]["containers"]:
        if spec["name"] == container:
            return spec["image"]
    return ""


def deploy_history(application, images_at):
    history = {}
    for entry in application["status"].get("history", []):
        for name, sha in images_at(entry["revision"]).items():
            history.setdefault(name, []).append({"revision": sha, "deployed_at": entry["deployedAt"]})
    return history


def deploy_facts(application, pods, images_at):
    status = application["status"]
    return {
        "sync": status["sync"]["status"],
        "health": status["health"]["status"],
        "images": running_images(pods),
        "history": deploy_history(application, images_at),
    }


class Kubernetes:
    def __init__(self, host="https://kubernetes.default.svc"):
        self.host = host
        self.context = ssl.create_default_context(cafile=str(CA_PATH))
        self.token = TOKEN_PATH.read_text().strip()

    def get(self, path):
        request = urllib.request.Request(self.host + path, headers={"Authorization": f"Bearer {self.token}"})
        with urllib.request.urlopen(request, context=self.context, timeout=20) as response:
            return json.load(response)

    def application(self, namespace, name):
        return self.get(f"/apis/argoproj.io/v1alpha1/namespaces/{namespace}/applications/{name}")

    def pods(self, namespace):
        return self.get(f"/api/v1/namespaces/{namespace}/pods")
