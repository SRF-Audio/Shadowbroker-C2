import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


table = load("table")
cluster = load("cluster")
NOW = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)
LINEAGE = {"m1": {"m1", "m2"}, "m2": {"m2"}}


def is_ancestor(a, d):
    return d in LINEAGE.get(a, set())


def issue(state="open", priority=1, blocked_by=()):
    return {"state": state, "priority": priority, "blocked_by": list(blocked_by)}


def fork_pr(merged=True, checks=True, head="fix/a", sha="m1", issues=(1,)):
    return {
        "state": "closed" if merged else "open",
        "draft": False,
        "merged": merged,
        "merge_sha": sha,
        "head_ref": head,
        "head_sha": sha,
        "issues": list(issues),
        "required_checks_passed": checks,
    }


def deploy(revision="m2"):
    return {
        "sync": "Synced",
        "health": "Healthy",
        "images": {"frontend": {"revision": revision, "ready": True}},
        "history": {"frontend": [{"revision": revision, "deployed_at": "2026-12-15T09:00:00Z"}]},
    }


def snapshot(**over):
    base = {
        "issues": {1: issue()},
        "fork_prs": {10: fork_pr()},
        "upstream_prs": {},
        "pr_meta": {10: {"images_touched": ["frontend"], "upstream_head_sha": "m1", "upstream_clean": True}},
        "deploy": deploy(),
        "label_events": {},
        "heartbeat_at": "2026-12-15T11:58:00Z",
    }
    base.update(over)
    return base


def only(rows):
    assert len(rows) == 1
    return rows[0]


class Rows(unittest.TestCase):
    def test_merged_and_deployed_waits_for_owner(self):
        row = only(table.build_rows(snapshot(), is_ancestor, "owner", NOW))
        self.assertEqual((row["next_owner"], row["next"]), ("Owner", "verify live and apply verified-live"))
        self.assertEqual(row["fork_pr_status"], "merged, deployed")

    def test_verified_after_deploy_opens_upstream(self):
        events = {1: [{"label": "verified-live", "actor": "owner", "created_at": "2026-12-15T10:00:00Z", "action": "labeled"}]}
        row = only(table.build_rows(snapshot(label_events=events), is_ancestor, "owner", NOW))
        self.assertEqual((row["next_owner"], row["next"]), ("Opener", "open upstream PR"))

    def test_verification_before_deploy_does_not_count(self):
        events = {1: [{"label": "verified-live", "actor": "owner", "created_at": "2026-12-15T08:00:00Z", "action": "labeled"}]}
        row = only(table.build_rows(snapshot(label_events=events), is_ancestor, "owner", NOW))
        self.assertEqual(row["next_owner"], "Owner")

    def test_not_deployed_waits_on_cluster(self):
        stale = snapshot(deploy=deploy(revision="zz"))
        row = only(table.build_rows(stale, is_ancestor, "owner", NOW))
        self.assertEqual(row["next_owner"], "Cluster")

    def test_open_pr_with_failing_checks_is_agent_work(self):
        snap = snapshot(fork_prs={10: fork_pr(merged=False, checks=False)})
        row = only(table.build_rows(snap, is_ancestor, "owner", NOW))
        self.assertEqual((row["next_owner"], row["next"]), ("Agent", "fix checks"))

    def test_open_pr_with_passing_checks_waits_for_owner_merge(self):
        snap = snapshot(fork_prs={10: fork_pr(merged=False)})
        row = only(table.build_rows(snap, is_ancestor, "owner", NOW))
        self.assertEqual((row["next_owner"], row["next"]), ("Owner", "merge"))

    def test_issue_without_pr_is_agent_start(self):
        snap = snapshot(fork_prs={})
        row = only(table.build_rows(snap, is_ancestor, "owner", NOW))
        self.assertEqual((row["next_owner"], row["next"]), ("Agent", "start"))

    def test_blocked_issue_reports_blockers(self):
        snap = snapshot(issues={1: issue(blocked_by=[2], priority=2), 2: issue(priority=1)}, fork_prs={})
        rows = table.build_rows(snap, is_ancestor, "owner", NOW)
        row = [r for r in rows if r["issue"] == 1][0]
        self.assertEqual((row["next_owner"], row["next"]), ("Blocked", "waiting on #2"))

    def test_priority_problem_goes_to_agent(self):
        snap = snapshot(issues={1: issue(priority=None)}, fork_prs={})
        row = only(table.build_rows(snap, is_ancestor, "owner", NOW))
        self.assertEqual((row["next_owner"], row["next"]), ("Agent", "open issue has no priority"))

    def test_upstream_pr_found_by_branch_and_dependencies_derived(self):
        upstream = {
            816: {"state": "open", "draft": False, "merged": False, "head_ref": "fix/a-upstream", "head_sha": "m1", "review": "approved", "issues": [99]},
            815: {"state": "open", "draft": False, "merged": False, "head_ref": "fix/b-upstream", "head_sha": "m1", "review": "", "issues": []},
        }
        snap = snapshot(
            issues={1: issue(priority=2, blocked_by=[2]), 2: issue(priority=1, state="closed")},
            fork_prs={10: fork_pr(), 11: fork_pr(head="fix/b", issues=(2,))},
            upstream_prs=upstream,
            pr_meta={10: {"images_touched": ["frontend"], "upstream_head_sha": "m1", "upstream_clean": True}, 11: {"images_touched": ["frontend"], "upstream_head_sha": "m1", "upstream_clean": True}},
        )
        rows = table.build_rows(snap, is_ancestor, "owner", NOW)
        row = [r for r in rows if r["issue"] == 1][0]
        self.assertEqual(row["upstream_pr"], 816)
        self.assertEqual(row["upstream_pr_status"], "open, approved")
        self.assertEqual(row["upstream_blocked_by"], [815])
        self.assertEqual(row["upstream_issues"], [99])

    def test_rows_sorted_by_priority(self):
        snap = snapshot(issues={1: issue(priority=3), 2: issue(priority=1), 3: issue(priority=2)}, fork_prs={})
        rows = table.build_rows(snap, is_ancestor, "owner", NOW)
        self.assertEqual([r["issue"] for r in rows], [2, 3, 1])


class Cluster(unittest.TestCase):
    DIGEST = "a" * 64

    def pod(self, image_id_digest, phase="Running", ready=True, tag="sha-abc1234def56"):
        image = f"ghcr.io/srf-audio/shadowbroker-c2-frontend:{tag}@sha256:{self.DIGEST}"
        return {
            "spec": {"containers": [{"name": "main", "image": image}]},
            "status": {
                "phase": phase,
                "containerStatuses": [{"name": "main", "image": image, "imageID": f"ghcr.io/x@sha256:{image_id_digest}", "ready": ready}],
            },
        }

    def test_parses_pinned_image(self):
        self.assertEqual(
            cluster.parse_pinned(f"ghcr.io/srf-audio/shadowbroker-c2-backend:sha-abc1234def56@sha256:{self.DIGEST}"),
            ("ghcr.io/srf-audio/shadowbroker-c2-backend", "abc1234def56", self.DIGEST),
        )
        self.assertIsNone(cluster.parse_pinned("nginx:latest"))

    def test_ready_when_digest_matches(self):
        images = cluster.running_images({"items": [self.pod(self.DIGEST)]})
        self.assertEqual(images["frontend"], {"revision": "abc1234def56", "digest": self.DIGEST, "ready": True})

    def test_not_ready_when_digest_differs(self):
        images = cluster.running_images({"items": [self.pod("b" * 64)]})
        self.assertFalse(images["frontend"]["ready"])

    def test_not_ready_when_pod_not_ready(self):
        images = cluster.running_images({"items": [self.pod(self.DIGEST, ready=False)]})
        self.assertFalse(images["frontend"]["ready"])

    def test_mixed_revisions_are_not_ready(self):
        pods = {"items": [self.pod(self.DIGEST), self.pod(self.DIGEST, tag="sha-111111111111")]}
        self.assertFalse(cluster.running_images(pods)["frontend"]["ready"])

    def test_history_joins_deploys_with_pinned_revisions(self):
        application = {"status": {"history": [
            {"revision": "r1", "deployedAt": "2026-12-14T10:00:00Z"},
            {"revision": "r2", "deployedAt": "2026-12-15T10:00:00Z"},
        ]}}
        pins = {"r1": {"frontend": "aaaaaaa"}, "r2": {"frontend": "bbbbbbb"}}
        history = cluster.deploy_history(application, lambda revision: pins[revision])
        self.assertEqual(history["frontend"], [
            {"revision": "aaaaaaa", "deployed_at": "2026-12-14T10:00:00Z"},
            {"revision": "bbbbbbb", "deployed_at": "2026-12-15T10:00:00Z"},
        ])


if __name__ == "__main__":
    unittest.main()
