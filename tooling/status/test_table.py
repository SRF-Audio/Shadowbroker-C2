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
        "rollout_complete": True,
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


def pr(number_issues=(), merged=True, state=None, head="fix/x", merged_at="2026-12-20T00:00:00Z", sha="m1"):
    base = fork_pr(merged=merged, head=head, sha=sha, issues=number_issues)
    base["merged_at"] = merged_at if merged else None
    if state:
        base["state"] = state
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

    def replicaset(self, tag, created, container="main"):
        image = f"ghcr.io/srf-audio/shadowbroker-c2-frontend:sha-{tag}@sha256:{self.DIGEST}"
        return {
            "metadata": {"creationTimestamp": created},
            "spec": {"template": {"spec": {"containers": [{"name": container, "image": image}]}}},
        }

    def test_history_comes_from_replicasets(self):
        sets = {"items": [
            self.replicaset("aaaaaaaaaaaa", "2026-12-14T10:00:00Z"),
            self.replicaset("bbbbbbbbbbbb", "2026-12-15T10:00:00Z"),
            {"metadata": {"creationTimestamp": "2026-12-15T11:00:00Z"}, "spec": {"template": {"spec": {"containers": [{"name": "x", "image": "nginx:1"}]}}}},
        ]}
        history = cluster.deploy_history(sets)
        self.assertEqual(history["frontend"], [
            {"revision": "aaaaaaaaaaaa", "deployed_at": "2026-12-14T10:00:00Z"},
            {"revision": "bbbbbbbbbbbb", "deployed_at": "2026-12-15T10:00:00Z"},
        ])

    def deployment(self, replicas, available, updated, generation=2, observed=2, image=True):
        container_image = f"ghcr.io/srf-audio/shadowbroker-c2-frontend:sha-aaaaaaaaaaaa@sha256:{self.DIGEST}" if image else "python:3"
        return {
            "metadata": {"generation": generation},
            "spec": {"replicas": replicas, "template": {"spec": {"containers": [{"name": "main", "image": container_image}]}}},
            "status": {"observedGeneration": observed, "replicas": replicas, "updatedReplicas": updated, "availableReplicas": available},
        }

    def test_rollout_complete_when_all_available_and_updated(self):
        self.assertTrue(cluster.rollout_complete({"items": [self.deployment(2, 2, 2)]}))

    def test_rollout_incomplete_during_update(self):
        self.assertFalse(cluster.rollout_complete({"items": [self.deployment(2, 2, 1)]}))

    def test_rollout_incomplete_when_generation_not_observed(self):
        self.assertFalse(cluster.rollout_complete({"items": [self.deployment(1, 1, 1, generation=3, observed=2)]}))

    def test_rollout_ignores_unrelated_deployments(self):
        items = {"items": [self.deployment(1, 1, 1), self.deployment(1, 0, 1, image=False)]}
        self.assertTrue(cluster.rollout_complete(items))

    def test_rollout_false_without_shadowbroker_deployments(self):
        self.assertFalse(cluster.rollout_complete({"items": []}))


class KubernetesClient(unittest.TestCase):
    def test_construct_outside_a_cluster(self):
        self.assertEqual(cluster.Kubernetes().host, "https://kubernetes.default.svc")

    def test_open_upstream_pr_of_closed_issue_still_has_a_row(self):
        up = {"state": "open", "draft": False, "merged": False, "head_ref": "fix/a-upstream", "head_sha": "m1", "review": "", "issues": []}
        snap = snapshot(issues={1: issue(state="closed")}, fork_prs={10: fork_pr(issues=(2,))}, upstream_prs={816: up})
        rows = table.build_rows(snap, is_ancestor, "owner", NOW)
        row = [r for r in rows if r["upstream_pr"] == 816][0]
        self.assertEqual(row["fork_pr"], 10)
        self.assertEqual(row["issue"], 2)

    def test_open_upstream_pr_without_fork_issue_is_flagged(self):
        up = {"state": "open", "draft": False, "merged": False, "head_ref": "fix/a", "head_sha": "m1", "review": "", "issues": []}
        snap = snapshot(issues={}, fork_prs={10: fork_pr(issues=())}, upstream_prs={816: up})
        row = only(table.build_rows(snap, is_ancestor, "owner", NOW))
        self.assertIsNone(row["issue"])
        self.assertEqual(row["next_owner"], "Agent")

    def test_merged_upstream_pr_without_a_fork_pr_still_has_a_row(self):
        up = {"state": "closed", "draft": False, "merged": True, "head_ref": "fix/zz", "head_sha": "m1", "review": "", "issues": []}
        snap = snapshot(upstream_prs={816: up})
        rows = table.build_rows(snap, is_ancestor, "owner", NOW)
        self.assertEqual(len(rows), 2)
        self.assertEqual([r for r in rows if r["upstream_pr"] == 816][0]["upstream_pr_status"], "merged")

    def upstream_row(self, **over):
        up = {"state": "open", "draft": False, "merged": False, "head_ref": "fix/a-upstream", "head_sha": "m1", "review": "", "issues": [], "review_stale": False}
        up.update(over)
        row = only(table.build_rows(snapshot(upstream_prs={816: up}), is_ancestor, "owner", NOW))
        return row["next_owner"], row["next"]

    def test_a_priority_problem_does_not_change_who_the_upstream_pr_waits_on(self):
        up = {"state": "open", "draft": False, "merged": False, "head_ref": "fix/x", "head_sha": "m1", "review": "", "issues": [], "review_stale": False}
        snap = snapshot(issues={1: issue(priority=None)}, fork_prs={10: pr((1,), head="fix/x")}, upstream_prs={816: up})
        row = only(table.build_rows(snap, is_ancestor, "owner", NOW))
        self.assertEqual((row["next_owner"], row["next"]), ("Agent", "open issue has no priority"))
        self.assertEqual(row["upstream_owner"], "Maintainer")

    def test_upstream_pr_without_review_waits_on_maintainer(self):
        self.assertEqual(self.upstream_row(), ("Maintainer", "review"))

    def test_merge_conflict_is_agent_work_even_when_approved(self):
        self.assertEqual(self.upstream_row(review="approved", conflict=True), ("Agent", "resolve the merge conflict with upstream main"))

    def test_maintainer_comment_after_head_is_agent_work(self):
        self.assertEqual(self.upstream_row(maintainer_commented_after_head=True), ("Agent", "answer the maintainer's newer comment"))

    def test_conflict_shows_in_the_status_text(self):
        self.assertEqual(table.upstream_status({"state": "open", "draft": False, "merged": False, "review": "", "conflict": True}), "open, no review yet, merge conflict")

    def test_changes_requested_is_agent_work(self):
        self.assertEqual(self.upstream_row(review="changes_requested"), ("Agent", "address the requested changes"))

    def test_changes_requested_with_fixes_pushed_waits_on_maintainer(self):
        owner, text = self.upstream_row(review="changes_requested", review_stale=True)
        self.assertEqual(owner, "Maintainer")
        self.assertIn("re-review", text)

    def test_draft_upstream_pr_waits_for_live_check(self):
        self.assertEqual(self.upstream_row(draft=True), ("Owner", "verify live and apply verified-live"))

    def test_upstream_pr_without_fork_pr_still_follows_review(self):
        up = {"state": "open", "draft": False, "merged": False, "head_ref": "fix/zz", "head_sha": "x", "review": "changes_requested", "issues": [], "review_stale": False}
        snap = snapshot(issues={}, fork_prs={}, upstream_prs={798: up})
        row = only(table.build_rows(snap, is_ancestor, "owner", NOW))
        self.assertEqual((row["next_owner"], row["next"]), ("Agent", "address the requested changes"))


class Completeness(unittest.TestCase):
    def build(self, **over):
        snap = snapshot(**over)
        snap.setdefault("totals", {})
        return snap, table.build_rows(snap, is_ancestor, "owner", NOW)

    def test_issue_outside_the_project_still_has_a_row(self):
        snap, rows = self.build(issues={1: issue(), 2: {**issue(priority=None), "in_project": False}}, fork_prs={})
        self.assertEqual(sorted(r["issue"] for r in rows), [1, 2])

    def test_closed_issue_without_a_pr_has_a_row(self):
        snap, rows = self.build(issues={1: issue(state="closed")}, fork_prs={})
        self.assertEqual((rows[0]["issue"], rows[0]["next"]), (1, "done"))

    def test_merged_pr_beats_a_later_closed_pr_of_the_same_issue(self):
        prs = {152: pr((7,), merged=True, head="fix/a", merged_at="2026-12-11T00:00:00Z"), 212: pr((7,), merged=False, state="closed", head="fix/a")}
        snap, rows = self.build(issues={7: issue(state="closed")}, fork_prs=prs)
        row = only(rows)
        self.assertEqual((row["fork_pr"], row["fork_prs"]), (152, [152, 212]))

    def test_replaced_prs_fold_into_the_issue_row(self):
        prs = {367: pr((366,), merged=False, state="closed", head="claude/x"), 377: pr((366,), head="fix/y-upstream")}
        snap, rows = self.build(issues={366: issue(state="closed")}, fork_prs=prs)
        row = only(rows)
        self.assertEqual((row["fork_pr"], row["fork_prs"]), (377, [367, 377]))

    def test_merged_pr_without_an_issue_has_its_own_row(self):
        snap, rows = self.build(issues={}, fork_prs={50: pr((), head="feature/z")}, pr_meta={50: {"images_touched": [], "upstream_head_sha": "m1", "upstream_clean": False}})
        row = only(rows)
        self.assertEqual((row["kind"], row["issue"], row["fork_pr"]), ("change", None, 50))
        self.assertEqual(row["next_owner"], "None")

    def test_closed_unmerged_pr_without_an_issue_gets_no_row(self):
        snap, rows = self.build(issues={}, fork_prs={50: pr((), merged=False, state="closed")})
        self.assertEqual(rows, [])

    def test_coverage_counts_issues_and_prs_against_github_totals(self):
        snap = snapshot(issues={1: {**issue(), "created_at": "x"}, 2: {**issue(), "created_at": "x"}}, fork_prs={10: pr((1,)), 11: pr((), head="fix/q")}, pr_meta={11: {"images_touched": [], "upstream_head_sha": "m1", "upstream_clean": False}})
        snap["totals"] = {"fork_issues": 3, "fork_prs_merged": 2, "fork_prs_open": 0, "upstream_prs": 0}
        rows = table.build_rows(snap, is_ancestor, "owner", NOW)
        found = table.coverage(rows, snap)
        self.assertFalse(found["fork issues"]["ok"])
        self.assertEqual((found["fork issues"]["github"], found["fork issues"]["rows"]), (3, 2))
        self.assertTrue(found["merged fork PRs"]["ok"])
        self.assertTrue(found["upstream PRs from the fork"]["ok"])


if __name__ == "__main__":
    unittest.main()
