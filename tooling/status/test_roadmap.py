import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


roadmap = load("roadmap")
roadmap_data = load("roadmap_data")


def issue(number, labels, bot=False):
    return {"number": number, "title": f"t{number}", "labels": labels, "bot": bot}


DATA = {
    "repo": "o/f",
    "issues": [
        issue(1, ["epic", "enhancement"]),
        issue(2, ["bug"]),
        issue(3, ["data-source", "enhancement"]),
        issue(4, ["research", "data-source"]),
        issue(5, ["helm"]),
        issue(6, []),
        issue(7, [], bot=True),
    ],
    "pulls": [
        {"number": 9, "title": "p9", "draft": True, "head": "feature/x"},
        {"number": 10, "title": "p10", "draft": False, "head": "bot/register-upstream-pr-3"},
    ],
}


class Roadmap(unittest.TestCase):
    def test_groups_by_label_in_fixed_order(self):
        text = roadmap.section(DATA)
        order = [text.index(f"### {t}") for t in ("Open pull requests", "Epics", "Bugs", "Research spikes", "Data layers", "Deployment and tooling", "Features and improvements")]
        self.assertEqual(order, sorted(order))
        self.assertIn("[#4](https://github.com/o/f/issues/4) t4", text.split("### Data layers")[0].split("### Research spikes")[1])

    def test_bot_issues_and_empty_groups_are_left_out(self):
        text = roadmap.section({**DATA, "issues": [issue(2, ["bug"]), issue(7, [], bot=True)], "pulls": []})
        self.assertNotIn("#7", text)
        self.assertNotIn("### Epics", text)
        self.assertNotIn("Open pull requests", text)

    def test_states_pull_request_readiness(self):
        text = roadmap.section(DATA)
        self.assertIn("p9 (draft)", text)
        self.assertNotIn("p10", text)

    def test_splice_is_idempotent_and_keeps_neighbours(self):
        text = f"top\n{roadmap.START}\nold\n{roadmap.END}\nrest\n"
        once = roadmap.splice(text, roadmap.section(DATA))
        self.assertEqual(once, roadmap.splice(once, roadmap.section(DATA)))
        self.assertTrue(once.startswith("top\n"))
        self.assertTrue(once.endswith(f"{roadmap.END}\nrest\n"))

    def test_collector_reduces_api_objects_and_skips_pull_requests_in_issues(self):
        class Client:
            def request(self, url):
                if "/pulls" in url:
                    return [{"number": 9, "title": "p", "draft": False, "head": {"ref": "feature/x"}}], ""
                return [
                    {"number": 2, "title": "b", "labels": [{"name": "z"}, {"name": "a"}], "user": {"type": "User"}},
                    {"number": 3, "title": "pr", "labels": [], "user": {"type": "User"}, "pull_request": {}},
                ], ""

        data = roadmap_data.collect_roadmap(Client(), "o/f")
        self.assertEqual(data["issues"], [{"number": 2, "title": "b", "labels": ["a", "z"], "bot": False}])
        self.assertEqual(data["pulls"], [{"number": 9, "title": "p", "draft": False, "head": "feature/x"}])


if __name__ == "__main__":
    unittest.main()
