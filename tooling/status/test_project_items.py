import importlib.util
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("project_sync", HERE / "project_sync.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)

CONFIG = {"fork": "O/Fork", "upstream": "U/Repo", "owner": "o", "project": 7}


def pr(node, issues=(), merged=True, state="closed", head="fix/a", author="User"):
    return {"node_id": node, "issues": list(issues), "merged": merged, "state": state, "head_ref": head, "author_type": author}


def snapshot():
    return {
        "issues": {1: {"node_id": "I_1"}, 2: {"node_id": "I_2"}},
        "fork_prs": {
            10: pr("P_10"),
            11: pr("P_11", issues=[1], head="fix/b"),
            12: pr("P_12", merged=False, state="open", head="fix/c"),
            13: pr("P_13", merged=False, head="fix/d"),
            14: pr("P_14", head="dependabot/x", author="Bot"),
            15: pr("P_15", head="docs/register-generated"),
            16: pr("P_16", head="bot/register-upstream-pr-5"),
            17: pr("P_17", head="tooling/x"),
            18: pr("P_18", head="tooling/y"),
        },
        "pr_meta": {17: {"only_fork_paths": True}, 18: {"only_fork_paths": False}},
        "upstream_prs": {813: {"node_id": "UP_813"}, 814: {"node_id": "UP_814"}},
        "upstream_open_issues": {900: {"node_id": "UI_900", "title": "x"}},
    }


class Client:
    def __init__(self):
        self.calls = []

    def graphql(self, query, **variables):
        self.calls.append((query, variables))
        return {f"m{n}": {} for n in range(len(variables))}


class Wanted(unittest.TestCase):
    def test_every_wanted_item_is_listed_and_unwanted_prs_are_left_out_by_reason(self):
        wanted, excluded = sync.wanted_items(snapshot(), CONFIG)
        self.assertEqual(
            sorted(wanted),
            ["o/fork#issue1", "o/fork#issue2", "o/fork#pr10", "o/fork#pr12", "o/fork#pr18", "u/repo#issue900", "u/repo#pr813", "u/repo#pr814"],
        )
        self.assertEqual(excluded, {"bot": 1, "register": 2, "fork paths": 1})

    def test_a_pr_that_closes_an_issue_and_an_abandoned_pr_are_not_added_on_their_own(self):
        wanted, _ = sync.wanted_items(snapshot(), CONFIG)
        self.assertNotIn("o/fork#pr11", wanted)
        self.assertNotIn("o/fork#pr13", wanted)


class Batches(unittest.TestCase):
    def test_batches_hold_at_most_twenty_mutations(self):
        client = Client()
        sync.mutate(client, "addProjectV2ItemById", "AddProjectV2ItemByIdInput", "item{id}", [{"projectId": "p", "contentId": str(n)} for n in range(45)], sleep=lambda _: None)
        self.assertEqual([len(variables) for _, variables in client.calls], [20, 20, 5])


if __name__ == "__main__":
    unittest.main()
