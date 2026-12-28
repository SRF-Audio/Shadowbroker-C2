import importlib.util
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("project_sync", HERE / "project_sync.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)

NOW = datetime(2026, 12, 23, 11, 0, tzinfo=timezone.utc)
CONFIG = {"fork": "O/Fork", "upstream": "U/Repo", "owner": "o", "project": 7}


def row(**over):
    base = {
        "kind": "issue",
        "issue": 1,
        "issue_state": "open",
        "closed_reason": None,
        "children": [],
        "fork_pr": None,
        "fork_prs": [],
        "has_open_fork_pr": False,
        "fork_merged": False,
        "deployed": False,
        "cluster_known": True,
        "verified": False,
        "only_fork_paths": None,
        "in_upstream": None,
        "upstream_pr": None,
        "upstream_state": None,
        "upstream_owner": "Agent",
    }
    base.update(over)
    return base


def status(**over):
    return sync.status_for(row(**over))[0]


class Mapping(unittest.TestCase):
    def test_open_issue_without_work_is_todo(self):
        self.assertEqual(status(), "Todo")

    def test_open_fork_pr_is_in_progress_even_after_an_older_merged_one(self):
        self.assertEqual(status(has_open_fork_pr=True, fork_merged=True, deployed=True), "Fork In Progress")

    def test_merged_but_not_running_stays_in_progress_and_running_is_check_live(self):
        self.assertEqual(status(fork_merged=True, deployed=False), "Fork In Progress")
        self.assertEqual(status(fork_merged=True, deployed=True), "Fork Check Live")

    def test_unreadable_cluster_gives_no_value(self):
        self.assertEqual(sync.status_for(row(fork_merged=True, cluster_known=False)), (None, "cluster facts unavailable"))

    def test_closed_as_not_planned_is_wont_do(self):
        self.assertEqual(status(issue_state="closed", closed_reason="not_planned"), "Won't Do")

    def test_closed_as_completed_without_a_pr_is_fork_done(self):
        self.assertEqual(status(issue_state="closed", closed_reason="completed"), "Done- Fork Only")

    def test_merged_change_without_issue_is_fork_done_only_on_fork_only_files(self):
        self.assertEqual(status(kind="change", issue=None, issue_state="none", fork_merged=True, only_fork_paths=True), "Done- Fork Only")
        self.assertEqual(sync.status_for(row(kind="change", issue=None, issue_state="none", fork_merged=True, only_fork_paths=False))[0], None)

    def test_merged_change_follows_the_file_comparison_with_upstream_main(self):
        change = dict(kind="change", issue=None, issue_state="none", fork_merged=True, only_fork_paths=False)
        self.assertEqual(status(**change, in_upstream=True), "Done- Upstream Merged")
        self.assertEqual(status(**change, in_upstream=False, deployed=True), "Fork Check Live")
        self.assertEqual(status(**change, in_upstream=False, deployed=False), "Fork In Progress")
        self.assertEqual(sync.status_for(row(**change, in_upstream=False, cluster_known=False)), (None, "cluster facts unavailable"))

    def test_upstream_pr_states(self):
        self.assertEqual(status(upstream_pr=5, upstream_state="merged", fork_merged=True), "Done- Upstream Merged")
        self.assertEqual(status(upstream_pr=5, upstream_state="approved", upstream_owner="Maintainer"), "Upstream Review")
        self.assertEqual(status(upstream_pr=5, upstream_state="changes requested", upstream_owner="Agent"), "Upstream Needs Update")
        self.assertIsNone(status(upstream_pr=5, upstream_state="closed"))

    def test_draft_upstream_pr_is_check_live_until_verified(self):
        self.assertEqual(status(upstream_pr=5, upstream_state="draft", verified=False), "Fork Check Live")
        self.assertEqual(status(upstream_pr=5, upstream_state="draft", verified=True), "Upstream Needs Update")

    def test_an_issue_whose_merged_change_only_touches_fork_paths_is_fork_only(self):
        self.assertEqual(status(fork_merged=True, deployed=True, only_fork_paths=True), "Done- Fork Only")
        self.assertEqual(status(fork_merged=True, deployed=False, only_fork_paths=True), "Done- Fork Only")
        self.assertEqual(status(fork_merged=True, deployed=True, only_fork_paths=False), "Fork Check Live")
        self.assertEqual(status(fork_merged=True, deployed=True, only_fork_paths=True, upstream_pr=5, upstream_state="open"), "Upstream Needs Update")
        self.assertEqual(status(has_open_fork_pr=True, fork_merged=True, only_fork_paths=True), "Fork In Progress")

    def test_epic_follows_its_sub_issues(self):
        rows = [row(issue=1, children=[2, 3]), row(issue=2), row(issue=3, has_open_fork_pr=True)]
        goals = sync.targets(rows, CONFIG)
        self.assertEqual(goals["o/fork#issue1"][0], "Fork In Progress")
        rows = [row(issue=1, children=[2]), row(issue=2)]
        self.assertEqual(sync.targets(rows, CONFIG)["o/fork#issue1"][0], "Todo")

    def test_sub_issues_closed_as_not_planned_do_not_start_their_epic(self):
        rows = [row(issue=1, children=[2, 3]), row(issue=2, issue_state="closed", closed_reason="not_planned"), row(issue=3, issue_state="closed", closed_reason="not_planned")]
        goals = sync.targets(rows, CONFIG)
        self.assertEqual(goals["o/fork#issue2"][0], "Won't Do")
        self.assertEqual(goals["o/fork#issue1"][0], "Todo")
        rows.append(row(issue=4, has_open_fork_pr=True))
        rows[0]["children"] = [2, 4]
        self.assertEqual(sync.targets(rows, CONFIG)["o/fork#issue1"][0], "Fork In Progress")

    def test_every_pr_of_a_change_and_its_upstream_pr_share_the_status(self):
        rows = [row(issue=1, fork_prs=[10, 11], upstream_pr=5, upstream_state="open", upstream_owner="Maintainer")]
        goals = sync.targets(rows, CONFIG)
        for k in ("o/fork#issue1", "o/fork#pr10", "o/fork#pr11", "u/repo#pr5"):
            self.assertEqual(goals[k][0], "Upstream Review")


class Decide(unittest.TestCase):
    def test_hand_set_values_are_never_overridden(self):
        for held in ("On Hold", "Done- Fork Only", "Won't Do"):
            self.assertEqual(sync.decide(held, "Todo", True), "keep")

    def test_on_hold_is_never_moved_even_when_the_sync_wrote_it(self):
        self.assertEqual(sync.decide("On Hold", "Todo", False, synced="On Hold"), "keep")

    def test_a_status_the_sync_wrote_itself_can_move_on(self):
        for owned in ("Won't Do", "Done- Fork Only"):
            self.assertEqual(sync.decide(owned, "Todo", False, synced=owned), "write")
            self.assertEqual(sync.decide(owned, "Todo", False, synced=None), "keep")
            self.assertEqual(sync.decide(owned, "Todo", False, synced="Todo"), "keep")

    def test_the_sync_never_targets_on_hold_or_upstream_ready(self):
        for r in ROWS:
            self.assertNotIn(sync.status_for(r)[0], ("On Hold", "Upstream Ready"))

    def test_upstream_ready_holds_until_an_upstream_pr_exists(self):
        self.assertEqual(sync.decide("Upstream Ready", "Fork Check Live", False), "keep")
        self.assertEqual(sync.decide("Upstream Ready", "Upstream Review", True), "write")

    def test_an_old_done_renamed_to_upstream_merged_is_corrected_or_cleared(self):
        self.assertEqual(sync.decide("Done- Upstream Merged", "Done- Fork Only", False), "write")
        self.assertEqual(sync.decide("Done- Upstream Merged", None, False), "clear")
        self.assertEqual(sync.decide("Todo", None, False), "clear")
        self.assertEqual(sync.decide("Todo", None, False, transient=True), "keep")
        self.assertEqual(sync.decide("Fork In Progress", None, False), "keep")

    def test_unchanged_values_are_not_rewritten(self):
        self.assertEqual(sync.decide("Todo", "Todo", False), "keep")


def fields(missing=()):
    options = {name: f"o{n}" for n, name in enumerate(sync.OPTIONS) if name not in missing}
    return {"Status": {"id": "F_status", "type": "SINGLE_SELECT", "options": options}, "Last synced": {"id": "F_sync", "type": "TEXT", "options": {}}, "Synced status": {"id": "F_synced", "type": "TEXT", "options": {}}, "Upstream run": {"id": "F_run", "type": "TEXT", "options": {}}, "Upstream run link": {"id": "F_link", "type": "TEXT", "options": {}}}


def project(items=(), missing=()):
    return {"id": "PRJ", "fields": fields(missing), "items": {i["id"]: i for i in items}}


def item(item_id, repo, kind, number, status=None, run_state=None, run_link=None, synced=None):
    return {"id": item_id, "repo": repo, "kind": kind, "number": number, "status": status, "synced": synced, "run_state": run_state, "run_link": run_link}


def snapshot():
    return {
        "submission_runs": {"by_pr": {}, "unmapped": []},
        "issues": {1: {"node_id": "I_1"}, 2: {"node_id": "I_2"}, 3: {"node_id": "I_3"}},
        "fork_prs": {},
        "upstream_prs": {5: {"node_id": "UP_5"}},
        "upstream_open_issues": {900: {"node_id": "UI_900", "title": "x"}},
        "pr_meta": {},
    }


ROWS = [
    row(issue=1),
    row(issue=2, issue_state="closed", closed_reason="not_planned"),
    row(issue=3, issue_state="closed", closed_reason="completed", fork_prs=[7], fork_merged=True, upstream_pr=5, upstream_state="merged"),
]


class Plan(unittest.TestCase):
    def plan(self, proj):
        return sync.plan(snapshot(), ROWS, proj, CONFIG, NOW)

    def test_first_run_sets_each_item_and_lists_those_it_cannot_derive(self):
        change = self.plan(project())
        values = {w["key"]: w["to"] for w in change["set_status"]}
        self.assertEqual(values, {"o/fork#issue1": "Todo", "o/fork#issue2": "Won't Do", "o/fork#issue3": "Done- Upstream Merged", "u/repo#pr5": "Done- Upstream Merged", "u/repo#issue900": "Upstream Review"})
        self.assertEqual(values["u/repo#issue900"], "Upstream Review")
        self.assertEqual(change["unsorted"], [])
        self.assertEqual(change["counts"], {"Todo": 1, "Done- Upstream Merged": 2, "Upstream Review": 1, "Won't Do": 1})

    def test_missing_options_stop_everything_and_are_named(self):
        change = self.plan(project(missing=("Done- Upstream Merged", "Won't Do")))
        self.assertEqual(change["problems"], ["Status options missing in the Project: Done- Upstream Merged, Won't Do"])

    def test_status_field_missing_is_a_problem(self):
        proj = project()
        del proj["fields"]["Status"]
        self.assertTrue(self.plan(proj)["problems"])

    def test_last_synced_is_created_when_missing(self):
        proj = project()
        del proj["fields"]["Last synced"]
        del proj["fields"]["Synced status"]
        del proj["fields"]["Upstream run"]
        del proj["fields"]["Upstream run link"]
        self.assertEqual([f["name"] for f in self.plan(proj)["create_fields"]], ["Last synced", "Synced status", "Upstream run", "Upstream run link"])

    def test_wrongly_named_done_items_are_corrected_and_hand_set_ones_kept(self):
        items = [item("a", "O/Fork", "issue", 1, "Done- Upstream Merged"), item("b", "O/Fork", "issue", 2, "On Hold"), item("c", "O/Fork", "issue", 3, "Done- Upstream Merged")]
        change = self.plan(project(items))
        self.assertEqual({w["key"]: w["to"] for w in change["set_status"] if w["item_id"]}, {"o/fork#issue1": "Todo"})
        self.assertEqual(change["counts"]["On Hold"], 1)


class ClosedPullRequests(unittest.TestCase):
    def snap(self, state="closed", merged=False, issues=()):
        snap = snapshot()
        snap["fork_prs"] = {40: {"state": state, "merged": merged, "issues": list(issues), "node_id": "P_40", "head_ref": "x", "author_type": "User"}}
        return snap

    def plan(self, items, snap):
        return sync.plan(snap, ROWS, project(items), CONFIG, NOW)

    def test_a_closed_unmerged_standalone_pr_goes_to_wont_do_and_records_it(self):
        change = self.plan([item("p", "O/Fork", "pr", 40, "Fork In Progress")], self.snap())
        self.assertIn({"key": "o/fork#pr40", "item_id": "p", "from": "Fork In Progress", "to": "Won't Do"}, change["set_status"])

    def test_a_card_stephen_set_to_wont_do_stays(self):
        change = self.plan([item("p", "O/Fork", "pr", 40, "Won't Do")], self.snap())
        self.assertNotIn("o/fork#pr40", [w["key"] for w in change["set_status"]])

    def test_a_reopened_pr_leaves_the_wont_do_the_sync_wrote(self):
        snap = self.snap(state="open")
        rows = ROWS + [row(issue=None, kind="change", fork_prs=[40], has_open_fork_pr=True)]
        change = sync.plan(snap, rows, project([item("p", "O/Fork", "pr", 40, "Won't Do", synced="Won't Do")]), CONFIG, NOW)
        self.assertIn({"key": "o/fork#pr40", "item_id": "p", "from": "Won't Do", "to": "Fork In Progress"}, change["set_status"])

    def test_the_first_run_after_rollout_moves_no_hand_protected_card(self):
        items = [item("a", "O/Fork", "issue", 1, "Won't Do"), item("b", "O/Fork", "issue", 2, "Done- Fork Only"), item("c", "O/Fork", "issue", 3, "On Hold")]
        change = self.plan(items, snapshot())
        self.assertEqual([w for w in change["set_status"] if w["item_id"]], [])

    def test_a_pr_linked_to_an_issue_is_left_to_the_issue(self):
        change = self.plan([item("p", "O/Fork", "pr", 40, "Fork In Progress")], self.snap(issues=[1]))
        self.assertNotIn("o/fork#pr40", [w["key"] for w in change["set_status"]])


RUN = {"state": "Waiting for approval", "url": "https://github.com/o/fork/actions/runs/9", "run": 9}


def with_runs(by_pr, unmapped=()):
    snap = snapshot()
    snap["submission_runs"] = {"by_pr": by_pr, "unmapped": list(unmapped)}
    return snap


class RunState(unittest.TestCase):
    def plan(self, items, by_pr, rows=None):
        return sync.plan(with_runs(by_pr, [4]), ROWS if rows is None else rows, project(items), CONFIG, NOW)

    def test_a_waiting_run_is_set_on_the_issue_and_the_fork_pr_of_its_row(self):
        items = [item("a", "O/Fork", "issue", 3, "Done- Upstream Merged"), item("b", "O/Fork", "pr", 7, None), item("c", "O/Fork", "issue", 1, "Todo")]
        change = self.plan(items, {7: RUN})
        self.assertEqual([(w["key"], w["state"], w["url"]) for w in change["run_set"]], [("o/fork#issue3", RUN["state"], RUN["url"]), ("o/fork#pr7", RUN["state"], RUN["url"])])
        self.assertEqual(change["run_clear"], [])
        self.assertEqual(change["unmapped_runs"], [4])

    def test_a_value_with_no_active_run_is_cleared(self):
        items = [item("a", "O/Fork", "issue", 3, "Done- Upstream Merged", RUN["state"], RUN["url"])]
        change = self.plan(items, {})
        self.assertEqual(change["run_clear"], [{"key": "o/fork#issue3", "item_id": "a"}])
        self.assertEqual(change["run_set"], [])

    def test_an_unchanged_value_is_not_rewritten(self):
        items = [item("a", "O/Fork", "issue", 3, "Done- Upstream Merged", RUN["state"], RUN["url"])]
        change = self.plan(items, {7: RUN})
        self.assertEqual(change["run_set"] + change["run_clear"], [])

    def test_a_run_state_change_is_rewritten(self):
        items = [item("a", "O/Fork", "issue", 3, "Done- Upstream Merged", "Waiting for approval", RUN["url"])]
        change = self.plan(items, {7: {**RUN, "state": "Running"}})
        self.assertEqual(change["run_set"][0]["state"], "Running")


class RunUnknown(unittest.TestCase):
    def test_an_unreadable_run_source_neither_sets_nor_clears(self):
        snap = snapshot()
        snap["submission_runs"] = None
        items = [item("a", "O/Fork", "issue", 3, "Done- Upstream Merged", RUN["state"], RUN["url"])]
        change = sync.plan(snap, ROWS, project(items), CONFIG, NOW)
        self.assertEqual((change["run_set"], change["run_clear"], change["unmapped_runs"]), ([], [], None))


class Client:
    def __init__(self, fail_on=None):
        self.calls = []
        self.fail_on = fail_on

    def graphql(self, query, **variables):
        self.calls.append((query, variables))
        if self.fail_on and self.fail_on in query:
            raise RuntimeError("boom")
        data = {}
        for name in [part.split(":")[0] for part in query.split("{", 1)[1].split(" ") if part.startswith("m") and ":" in part]:
            payload = variables[f"i{int(name[1:])}"]
            if "contentId" in payload:
                data[name] = {"item": {"id": "item-" + payload["contentId"]}}
            elif "dataType" in payload:
                data[name] = {"projectV2Field": {"id": "new-" + payload["name"], "name": payload["name"], "dataType": payload["dataType"]}}
            else:
                data[name] = {}
        return data


def nosleep(_):
    return None


class Apply(unittest.TestCase):
    def run_with(self, client, proj, write=True):
        original = sync.read_project
        sync.read_project = lambda c, login, number: proj
        try:
            return sync.run(client, snapshot(), ROWS, CONFIG, NOW, write, sleep=nosleep)
        finally:
            sync.read_project = original

    def kinds(self, client):
        return [query.split("{", 1)[1].split(":")[1].split("(")[0] for query, _ in client.calls]

    def test_apply_adds_items_then_sets_status_with_a_stamp_then_announces(self):
        client = Client()
        change, done = self.run_with(client, project())
        self.assertEqual(done, {"added": 5, "set": 5, "cleared": 0, "runs_set": 0, "runs_cleared": 0})
        self.assertEqual(self.kinds(client), ["addProjectV2ItemById", "updateProjectV2ItemFieldValue", "updateProjectV2"])
        values = client.calls[1][1]
        self.assertEqual(len(values), 15)
        self.assertEqual(values["i0"]["value"], {"singleSelectOptionId": "o0"})
        self.assertEqual(values["i1"]["value"], {"text": "2026-12-23 11:00 UTC"})
        self.assertIn("0 without status", client.calls[-1][1]["i0"]["shortDescription"])

    def test_missing_option_writes_nothing_but_the_failure_line(self):
        client = Client()
        with self.assertRaises(RuntimeError):
            self.run_with(client, project(missing=("Done- Upstream Merged",)))
        self.assertEqual(self.kinds(client), ["updateProjectV2"])
        self.assertIn("SYNC FAILED", client.calls[0][1]["i0"]["shortDescription"])

    def test_old_done_with_no_derivable_state_is_cleared(self):
        client = Client()
        rows = [row(issue=1, upstream_pr=9, upstream_state="closed")]
        proj = project([item("a", "O/Fork", "issue", 1, "Done- Upstream Merged")])
        original = sync.read_project
        sync.read_project = lambda c, login, number: proj
        snap = {"issues": {1: {"node_id": "I_1"}}, "fork_prs": {}, "upstream_prs": {}, "upstream_open_issues": {}, "pr_meta": {}}
        try:
            change, done = sync.run(client, snap, rows, CONFIG, NOW, True, sleep=nosleep)
        finally:
            sync.read_project = original
        self.assertEqual(done["cleared"], 1)
        self.assertIn("clearProjectV2ItemFieldValue", self.kinds(client))
        self.assertEqual(change["unsorted"][0]["reason"], "upstream PR was closed without merging")

    def test_apply_writes_and_clears_run_fields(self):
        client = Client()
        items = [item("a", "O/Fork", "issue", 3, "Done- Upstream Merged"), item("b", "O/Fork", "issue", 1, "Todo", "Running", "u")]
        original = sync.read_project
        sync.read_project = lambda c, login, number: project(items)
        try:
            change, done = sync.run(client, with_runs({7: RUN}), ROWS, CONFIG, NOW, True, sleep=nosleep)
        finally:
            sync.read_project = original
        self.assertEqual((done["runs_set"], done["runs_cleared"]), (1, 1))
        values = [v for _, v in client.calls if v.get("i0", {}).get("fieldId") in ("F_run", "F_link")]
        self.assertEqual([p["value"] for p in values[0].values()], [{"text": RUN["state"]}, {"text": RUN["url"]}])
        cleared = [v for q, v in client.calls if "clearProjectV2ItemFieldValue" in q][-1]
        self.assertEqual(sorted(p["fieldId"] for p in cleared.values() if p["itemId"] == "b"), ["F_link", "F_run"])

    def test_dry_run_writes_nothing(self):
        client = Client()
        change, done = self.run_with(client, project(), write=False)
        self.assertIsNone(done)
        self.assertEqual(client.calls, [])
        self.assertEqual(len(change["set_status"]), 5)


if __name__ == "__main__":
    unittest.main()
