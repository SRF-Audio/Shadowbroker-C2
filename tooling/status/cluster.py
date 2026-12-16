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


def deploy_history(replicasets):
    history = {}
    for replicaset in replicasets["items"]:
        for container in replicaset["spec"]["template"]["spec"]["containers"]:
            pinned = parse_pinned(container["image"])
            name = component(pinned[0]) if pinned else None
            if name:
                history.setdefault(name, []).append(
                    {"revision": pinned[1], "deployed_at": replicaset["metadata"]["creationTimestamp"]}
                )
    for entries in history.values():
        entries.sort(key=lambda e: e["deployed_at"])
    return history


def rollout_complete(deployments):
    seen = False
    for deployment in deployments["items"]:
        containers = deployment["spec"]["template"]["spec"]["containers"]
        if not any((parse_pinned(c["image"]) and component(parse_pinned(c["image"])[0])) for c in containers):
            continue
        seen = True
        status = deployment["status"]
        wanted = deployment["spec"]["replicas"]
        if status.get("observedGeneration", 0) < deployment["metadata"]["generation"]:
            return False
        if not (status.get("updatedReplicas", 0) == status.get("availableReplicas", 0) == status.get("replicas", 0) == wanted):
            return False
    return seen


def deploy_facts(pods, replicasets, deployments):
    return {
        "rollout_complete": rollout_complete(deployments),
        "images": running_images(pods),
        "history": deploy_history(replicasets),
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

    def pods(self, namespace):
        return self.get(f"/api/v1/namespaces/{namespace}/pods")

    def replicasets(self, namespace):
        return self.get(f"/apis/apps/v1/namespaces/{namespace}/replicasets")

    def deployments(self, namespace):
        return self.get(f"/apis/apps/v1/namespaces/{namespace}/deployments")
