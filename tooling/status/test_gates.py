import importlib.util
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("gates", HERE / "gates.py")
gates = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gates)

LINEAGE = {"a": {"a", "b", "c"}, "b": {"b", "c"}, "c": {"c"}, "x": {"x"}}


def is_ancestor(ancestor, descendant):
    return descendant in LINEAGE.get(ancestor, set())


def pr(**over):
    base = {
        "merged": True,
        "merge_sha": "b",
        "upstream_head_sha": "a",
        "images_touched": ["frontend"],
        "required_checks_passed": True,
        "descriptor_valid": True,
    }
    base.update(over)
    return base


def deploy(**over):
    base = {
        "rollout_complete": True,
        "images": {"frontend": {"revision": "c", "ready": True}},
        "history": {"frontend": [{"revision": "c", "deployed_at": "2026-12-15T10:00:00Z"}]},
    }
    base.update(over)
    return base


def labeled(actor, at, action="labeled"):
    return {"label": "verified-live", "actor": actor, "created_at": at, "action": action}


class MergeGate(unittest.TestCase):
    def test_passes_when_checks_pass_and_blockers_closed(self):
        self.assertTrue(gates.merge_gate(pr(), 5, {7: {"state": "closed"}}))

    def test_fails_on_open_blocker(self):
        verdict = gates.merge_gate(pr(), 5, {7: {"state": "open"}, 8: {"state": "closed"}})
        self.assertFalse(verdict)
        self.assertEqual(verdict.reason, "blocked by open issues #7")

    def test_fails_without_linked_issue(self):
        self.assertFalse(gates.merge_gate(pr(), None, {}))

    def test_fails_on_invalid_descriptor(self):
        self.assertFalse(gates.merge_gate(pr(descriptor_valid=False), 5, {}))

    def test_fails_when_checks_fail(self):
        self.assertFalse(gates.merge_gate(pr(required_checks_passed=False), 5, {}))


class DeployedGate(unittest.TestCase):
    def test_passes_when_running_build_descends_from_merge(self):
        self.assertTrue(gates.deployed_gate(pr(), deploy(), is_ancestor))

    def test_passes_when_running_build_is_the_merge_commit(self):
        facts = deploy(images={"frontend": {"revision": "b", "ready": True}})
        self.assertTrue(gates.deployed_gate(pr(), facts, is_ancestor))

    def test_fails_when_running_build_is_older(self):
        facts = deploy(images={"frontend": {"revision": "a", "ready": True}})
        self.assertFalse(gates.deployed_gate(pr(merge_sha="c"), facts, is_ancestor))

    def test_fails_on_unrelated_build(self):
        facts = deploy(images={"frontend": {"revision": "x", "ready": True}})
        self.assertFalse(gates.deployed_gate(pr(), facts, is_ancestor))

    def test_fails_when_rollout_incomplete(self):
        self.assertFalse(gates.deployed_gate(pr(), deploy(rollout_complete=False), is_ancestor))

    def test_fails_when_pods_not_ready(self):
        facts = deploy(images={"frontend": {"revision": "c", "ready": False}})
        self.assertFalse(gates.deployed_gate(pr(), facts, is_ancestor))

    def test_fails_without_revision_label(self):
        facts = deploy(images={"frontend": {"revision": "", "ready": True}})
        self.assertFalse(gates.deployed_gate(pr(), facts, is_ancestor))

    def test_checks_every_touched_image(self):
        facts = deploy(images={"frontend": {"revision": "c", "ready": True}})
        self.assertFalse(gates.deployed_gate(pr(images_touched=["frontend", "backend"]), facts, is_ancestor))

    def test_fails_without_cluster_facts(self):
        self.assertFalse(gates.deployed_gate(pr(), None, is_ancestor))

    def test_fails_when_not_merged(self):
        self.assertFalse(gates.deployed_gate(pr(merged=False), deploy(), is_ancestor))


class VerifiedGate(unittest.TestCase):
    SINCE = datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc)

    def test_passes_when_owner_labels_after_deploy(self):
        self.assertTrue(gates.verified_gate([labeled("owner", "2026-12-15T11:00:00Z")], "owner", self.SINCE))

    def test_fails_when_label_predates_deploy(self):
        self.assertFalse(gates.verified_gate([labeled("owner", "2026-12-15T09:00:00Z")], "owner", self.SINCE))

    def test_fails_when_someone_else_labels(self):
        self.assertFalse(gates.verified_gate([labeled("bot", "2026-12-15T11:00:00Z")], "owner", self.SINCE))

    def test_fails_after_unlabel(self):
        events = [labeled("owner", "2026-12-15T11:00:00Z"), labeled("owner", "2026-12-15T12:00:00Z", "unlabeled")]
        self.assertFalse(gates.verified_gate(events, "owner", self.SINCE))

    def test_fails_before_deploy(self):
        self.assertFalse(gates.verified_gate([labeled("owner", "2026-12-15T11:00:00Z")], "owner", None))

    def test_relabel_after_unlabel_counts(self):
        events = [
            labeled("owner", "2026-12-15T11:00:00Z"),
            labeled("owner", "2026-12-15T12:00:00Z", "unlabeled"),
            labeled("owner", "2026-12-15T13:00:00Z"),
        ]
        self.assertTrue(gates.verified_gate(events, "owner", self.SINCE))


class DeployedSince(unittest.TestCase):
    def test_uses_earliest_build_containing_merge(self):
        facts = deploy(history={"frontend": [
            {"revision": "a", "deployed_at": "2026-12-14T10:00:00Z"},
            {"revision": "b", "deployed_at": "2026-12-15T10:00:00Z"},
            {"revision": "c", "deployed_at": "2026-12-16T10:00:00Z"},
        ]})
        since = gates.deployed_since(pr(), facts, is_ancestor)
        self.assertEqual(since, datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc))

    def test_none_when_never_deployed(self):
        facts = deploy(history={"frontend": [{"revision": "a", "deployed_at": "2026-12-14T10:00:00Z"}]})
        self.assertIsNone(gates.deployed_since(pr(), facts, is_ancestor))

    def test_waits_for_slowest_image(self):
        facts = deploy(history={
            "frontend": [{"revision": "c", "deployed_at": "2026-12-15T10:00:00Z"}],
            "backend": [{"revision": "c", "deployed_at": "2026-12-15T12:00:00Z"}],
        })
        since = gates.deployed_since(pr(images_touched=["frontend", "backend"]), facts, is_ancestor)
        self.assertEqual(since, datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))


class UpstreamReady(unittest.TestCase):
    NOW = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)

    def ready(self, **over):
        args = {
            "pr": pr(),
            "deploy_verdict": gates.ok(),
            "verified_verdict": gates.ok(),
            "deploy": deploy(),
            "is_ancestor": is_ancestor,
            "upstream_clean": True,
            "upstream_blockers_merged": True,
            "heartbeat_at": "2026-12-15T11:55:00Z",
            "now": self.NOW,
        }
        args.update(over)
        return gates.upstream_ready_gate(**args)

    def test_passes_when_everything_holds(self):
        self.assertTrue(self.ready())

    def test_fails_when_branch_head_not_deployed(self):
        verdict = self.ready(pr=pr(upstream_head_sha="x"))
        self.assertFalse(verdict)
        self.assertEqual(verdict.reason, "upstream branch head is not in the deployed build")

    def test_fails_on_conflict(self):
        self.assertFalse(self.ready(upstream_clean=False))
        gone = self.ready(upstream_clean=None)
        self.assertFalse(gone)
        self.assertEqual(gone.reason, "the upstream branch no longer exists")

    def test_fails_on_unmerged_dependency(self):
        self.assertFalse(self.ready(upstream_blockers_merged=False))

    def test_fails_on_stale_heartbeat(self):
        self.assertFalse(self.ready(heartbeat_at="2026-12-15T11:00:00Z"))

    def test_fails_without_heartbeat(self):
        self.assertFalse(self.ready(heartbeat_at=None))

    def test_fails_when_unverified(self):
        self.assertFalse(self.ready(verified_verdict=gates.fail("none")))

    def test_fails_when_not_deployed(self):
        self.assertFalse(self.ready(deploy_verdict=gates.fail("none")))


class Priorities(unittest.TestCase):
    def test_flags_missing_priority_and_inversion(self):
        issues = {
            1: {"state": "open", "priority": 2, "blocked_by": []},
            2: {"state": "open", "priority": 1, "blocked_by": [1]},
            3: {"state": "open", "priority": None, "blocked_by": []},
            4: {"state": "open", "priority": 5, "blocked_by": [1]},
            5: {"state": "closed", "priority": None, "blocked_by": []},
        }
        self.assertEqual(
            gates.priority_problems(issues),
            {2: "ranked ahead of its blocker #1", 3: "open issue has no priority"},
        )

    def test_closed_blockers_are_ignored(self):
        issues = {
            1: {"state": "closed", "priority": 9, "blocked_by": []},
            2: {"state": "open", "priority": 1, "blocked_by": [1]},
        }
        self.assertEqual(gates.priority_problems(issues), {})


class UpstreamDependencies(unittest.TestCase):
    def test_derived_from_issue_blockers(self):
        issues = {1: {"blocked_by": [2, 3, 4]}}
        self.assertEqual(gates.upstream_dependencies(1, issues, {2: 816, 3: 810}), [810, 816])


if __name__ == "__main__":
    unittest.main()
