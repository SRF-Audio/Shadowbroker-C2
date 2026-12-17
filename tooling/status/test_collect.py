import importlib.util
import io
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("collect", HERE / "collect.py")
collect = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collect)


class Response(io.BytesIO):
    def __init__(self, payload, link=""):
        super().__init__(json.dumps(payload).encode())
        self.headers = {"Link": link}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class Client(unittest.TestCase):
    def test_pages_follow_next_links(self):
        calls = []

        def opener(request, timeout):
            calls.append(request.full_url)
            if len(calls) == 1:
                return Response([1, 2], '<https://api.github.com/x?page=2>; rel="next", <https://api.github.com/x?page=3>; rel="last"')
            return Response([3])

        client = collect.GitHub("t", opener)
        self.assertEqual(client.pages("repos/o/r/things"), [1, 2, 3])
        self.assertEqual(calls[0], "https://api.github.com/repos/o/r/things?per_page=100")
        self.assertEqual(calls[1], "https://api.github.com/x?page=2")

    def test_unchanged_responses_reuse_the_cached_body(self):
        calls = []

        def opener(request, timeout):
            calls.append(request.get_header("If-none-match"))
            if len(calls) == 1:
                response = Response({"a": 1})
                response.headers = {"ETag": "abc", "X-RateLimit-Resource": "core", "X-RateLimit-Remaining": "4990", "X-RateLimit-Limit": "5000"}
                return response
            raise collect.urllib.error.HTTPError(request.full_url, 304, "Not Modified", {}, None)

        client = collect.GitHub("t", opener)
        self.assertEqual(client.get("repos/o/r"), {"a": 1})
        self.assertEqual(client.get("repos/o/r"), {"a": 1})
        self.assertEqual(calls, [None, "abc"])
        self.assertEqual(client.limits["core"], {"remaining": 4990, "limit": 5000})

    def test_review_state_comes_from_the_latest_reviews(self):
        def node(states, decision=None):
            return {"latestReviews": {"nodes": [{"state": s} for s in states]}, "reviewDecision": decision}

        self.assertEqual(collect.review_state(node(["APPROVED"])), "approved")
        self.assertEqual(collect.review_state(node(["APPROVED", "CHANGES_REQUESTED"])), "changes_requested")
        self.assertEqual(collect.review_state(node([], "REVIEW_REQUIRED")), "review_required")
        self.assertEqual(collect.review_state(node([])), "")

    def test_graphql_raises_on_errors(self):
        client = collect.GitHub("t", lambda request, timeout: Response({"errors": [{"message": "no"}]}))
        with self.assertRaises(RuntimeError):
            client.graphql("query{}")

    def test_authorization_header_sent(self):
        seen = {}

        def opener(request, timeout):
            seen.update(request.headers)
            return Response({})

        collect.GitHub("secret", opener).get("repos/o/r")
        self.assertEqual(seen["Authorization"], "Bearer secret")


class Parsing(unittest.TestCase):
    def test_project_issues_reads_priority_and_state(self):
        class Fake:
            def graphql(self, query, **variables):
                return {"user": {"projectV2": {"items": {
                    "pageInfo": {"hasNextPage": False, "endCursor": None},
                    "nodes": [
                        {"content": {"number": 5, "state": "OPEN"}, "priority": {"number": 3.0}},
                        {"content": {"number": 6, "state": "CLOSED"}, "priority": None},
                        {"content": {}, "priority": None},
                    ],
                }}}}

        issues = collect.project_issues(Fake(), "o", 7)
        self.assertEqual(issues, {
            5: {"state": "open", "priority": 3, "blocked_by": []},
            6: {"state": "closed", "priority": None, "blocked_by": []},
        })

    def test_add_blockers_pulls_in_unlisted_blockers(self):
        class Fake:
            def get(self, path):
                return [{"number": 9, "state": "closed"}] if path.endswith("5/dependencies/blocked_by") else []

        issues = {5: {"state": "open", "priority": 1, "blocked_by": []}}
        collect.add_blockers(Fake(), "o/r", issues)
        self.assertEqual(issues[5]["blocked_by"], [9])
        self.assertEqual(issues[9]["state"], "closed")

    def test_conflict_and_newer_maintainer_comment_come_from_structured_fields(self):
        def node(comments, mergeable="MERGEABLE", state="CLEAN"):
            return {
                "mergeable": mergeable, "mergeStateStatus": state,
                "commits": {"nodes": [{"commit": {"committedDate": "2026-12-14T10:00:00Z"}}]},
                "comments": {"nodes": comments},
            }

        def comment(when, role, login):
            return {"createdAt": when, "authorAssociation": role, "author": {"login": login}}

        after = "2026-12-15T10:00:00Z"
        before = "2026-12-13T10:00:00Z"
        self.assertTrue(collect.maintainer_comment_after_head(node([comment(after, "OWNER", "maint")]), "fork"))
        self.assertFalse(collect.maintainer_comment_after_head(node([comment(before, "OWNER", "maint")]), "fork"))
        self.assertFalse(collect.maintainer_comment_after_head(node([comment(after, "CONTRIBUTOR", "other")]), "fork"))
        self.assertFalse(collect.maintainer_comment_after_head(node([comment(after, "OWNER", "Fork")]), "fork"))
        self.assertFalse(collect.maintainer_comment_after_head(dict(node([]), commits={"nodes": []}), "fork"))

    def test_upstream_prs_read_reviews_from_the_reviews_endpoint(self):
        node = {
            "mergeable": "CONFLICTING", "mergeStateStatus": "DIRTY",
            "commits": {"nodes": []}, "comments": {"nodes": []},
            "number": 795, "state": "OPEN", "isDraft": False, "merged": False, "headRefName": "b",
            "headRefOid": "new", "reviewDecision": "CHANGES_REQUESTED",
            "headRepositoryOwner": {"login": "Fork"}, "closingIssuesReferences": {"nodes": []},
        }
        other = dict(node, number=1, headRepositoryOwner={"login": "someone"})
        reviews = [
            {"state": "CHANGES_REQUESTED", "commit_id": "old", "submitted_at": "2026-12-12T10:00:00Z", "user": {"login": "m"}},
            {"state": "COMMENTED", "commit_id": "newer", "submitted_at": "2026-12-13T10:00:00Z", "user": {"login": "m"}},
        ]

        class Fake:
            def graphql(self, query, **variables):
                return {"repository": {"pullRequests": {"pageInfo": {"hasNextPage": False}, "nodes": [node, other]}}}

            def pages(self, path):
                self.path = path
                return reviews

        client = Fake()
        result = collect.upstream_prs(client, "up/stream", "fork")
        self.assertEqual(list(result), [795])
        self.assertEqual(client.path, "repos/up/stream/pulls/795/reviews")
        self.assertEqual(result[795]["review"], "changes_requested")
        self.assertEqual(result[795]["review_commit"], "old")
        self.assertTrue(result[795]["review_stale"])
        self.assertTrue(result[795]["conflict"])

    def test_ancestry_uses_compare_status_and_caches(self):
        calls = []

        class Fake:
            def get(self, path):
                calls.append(path)
                return {"status": "ahead"}

        is_ancestor = collect.ancestry(Fake(), "o/r")
        self.assertTrue(is_ancestor("a", "b"))
        self.assertTrue(is_ancestor("a", "b"))
        self.assertEqual(calls, ["repos/o/r/compare/a...b"])


if __name__ == "__main__":
    unittest.main()
