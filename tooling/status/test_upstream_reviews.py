import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("upstream_reviews", HERE / "upstream_reviews.py")
ur = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ur)


class Fake:
    def __init__(self, routes):
        self.routes = routes

    def pages(self, path):
        return self.routes[path]

    def get(self, path):
        return self.routes[path]


def pr(number, owner, ref):
    return {
        "number": number,
        "html_url": f"https://github.com/up/r/pull/{number}",
        "title": "t",
        "draft": False,
        "head": {"ref": ref, "sha": "h" + str(number), "repo": {"owner": {"login": owner}}},
    }


class Reviews(unittest.TestCase):
    def test_only_our_open_prs_with_their_review_commits(self):
        routes = {
            "repos/up/r/pulls?state=open": [pr(795, "SRF-Audio", "fix/a"), pr(1, "someone", "x")],
            "repos/up/r/pulls/795": {"mergeable_state": "clean"},
            "repos/up/r/pulls/795/reviews": [
                {"id": 1, "user": {"login": "m"}, "state": "CHANGES_REQUESTED", "commit_id": "c1", "submitted_at": "t", "body": "fix it", "html_url": "u"}
            ],
            "repos/up/r/pulls/795/comments": [
                {"id": 2, "pull_request_review_id": 1, "user": {"login": "m"}, "path": "a.py", "line": 3, "commit_id": "c1", "created_at": "t", "body": "here", "html_url": "u"}
            ],
            "repos/up/r/issues/795/comments": [],
        }
        data = ur.build(Fake(routes), "up/r", "srf-audio", datetime(2026, 12, 16, tzinfo=timezone.utc))
        self.assertEqual([p["number"] for p in data["pull_requests"]], [795])
        item = data["pull_requests"][0]
        self.assertEqual(item["head_sha"], "h795")
        self.assertEqual(item["reviews"][0]["commit"], "c1")
        self.assertEqual(item["review_comments"][0]["path"], "a.py")


if __name__ == "__main__":
    unittest.main()
