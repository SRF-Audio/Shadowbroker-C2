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

    def test_cache_keeps_only_the_reduced_body_and_still_answers_not_modified(self):
        calls = []
        big = {"status": "ahead", "commits": list(range(5000)), "files": [{"patch": "x" * 1000}] * 300}

        def opener(request, timeout):
            calls.append(request.get_header("If-none-match"))
            if len(calls) == 1:
                response = Response(big)
                response.headers = {"ETag": "abc"}
                return response
            raise collect.urllib.error.HTTPError(request.full_url, 304, "Not Modified", {}, None)

        client = collect.GitHub("t", opener)
        keep = collect.pick("status")
        self.assertEqual(client.get("repos/o/r/compare/a...b", keep=keep), {"status": "ahead"})
        self.assertEqual(client.get("repos/o/r/compare/a...b", keep=keep), {"status": "ahead"})
        self.assertEqual(calls, [None, "abc"])
        self.assertEqual(next(iter(client.cache.values()))[1], {"status": "ahead"})

    def test_sweep_drops_responses_not_requested_since_the_last_sweep(self):
        def opener(request, timeout):
            response = Response({"a": 1})
            response.headers = {"ETag": "e"}
            return response

        client = collect.GitHub("t", opener)
        client.get("repos/o/r/one")
        client.get("repos/o/r/two")
        client.sweep()
        self.assertEqual(len(client.cache), 2)
        client.get("repos/o/r/one")
        client.sweep()
        self.assertEqual(list(client.cache), ["https://api.github.com/repos/o/r/one"])

    def test_pages_reduce_every_item(self):
        def opener(request, timeout):
            return Response([{"filename": "a", "patch": "p"}, {"filename": "b", "patch": "q"}])

        client = collect.GitHub("t", opener)
        self.assertEqual(client.pages("repos/o/r/pulls/1/files", keep=collect.pick("filename")), [{"filename": "a"}, {"filename": "b"}])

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


class Completeness(unittest.TestCase):
    def test_repo_issues_drop_pull_requests_and_keep_closed_ones(self):
        class Fake:
            def pages(self, path, keep=None):
                self.path = path
                items = [
                    {"number": 1, "node_id": "I_1", "state": "open", "title": "a", "pull_request": None, "created_at": "c", "closed_at": None},
                    {"number": 2, "node_id": "I_2", "state": "closed", "title": "b", "pull_request": None, "created_at": "c", "closed_at": "d"},
                    {"number": 3, "node_id": "I_3", "state": "open", "title": "p", "pull_request": {"url": "u"}, "created_at": "c", "closed_at": None},
                ]
                return [keep(i) for i in items]

        fake = Fake()
        found = collect.repo_issues(fake, "o/r")
        self.assertEqual(sorted(found), [1, 2])
        self.assertIn("state=all", fake.path)
        self.assertFalse(found[1]["in_project"])

    def test_github_totals_ask_the_search_endpoint_for_each_count(self):
        asked = []

        class Fake:
            def get(self, path, keep=None):
                asked.append(path)
                return {"total_count": 7}

        totals = collect.github_totals(Fake(), "o/f", "u/r", "me")
        self.assertEqual(totals["fork_issues"], 7)
        self.assertEqual(len(asked), 6)
        self.assertTrue(all(path.startswith("search/issues?q=") for path in asked))


class ForkOnly(unittest.TestCase):
    def test_a_change_is_fork_only_when_every_file_is_on_a_fork_path(self):
        only = collect.load_fork_only()
        self.assertTrue(only(["tooling/status/table.py", "AGENTS.md"]))
        self.assertFalse(only(["tooling/status/table.py", "frontend/src/app/page.tsx"]))
        self.assertFalse(only([]))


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
            def pages(self, path, keep=None):
                return [{"number": 9, "state": "closed"}] if path.endswith("5/dependencies/blocked_by") else []

        issues = {5: {"state": "open", "priority": 1, "blocked_by": []}}
        collect.add_blockers(Fake(), "o/r", issues)
        self.assertEqual(issues[5]["blocked_by"], [9])
        self.assertEqual(issues[9]["state"], "closed")

    def test_newer_maintainer_comment_comes_from_structured_fields(self):
        def comment(when, role, login):
            return {"created_at": when, "author_association": role, "user": {"login": login}}

        head = "2026-12-14T10:00:00Z"
        after = "2026-12-15T10:00:00Z"
        before = "2026-12-13T10:00:00Z"
        check = collect.maintainer_comment_after_head
        self.assertTrue(check([comment(after, "OWNER", "maint")], head, "fork"))
        self.assertFalse(check([comment(before, "OWNER", "maint")], head, "fork"))
        self.assertFalse(check([comment(after, "CONTRIBUTOR", "other")], head, "fork"))
        self.assertFalse(check([comment(after, "OWNER", "Fork")], head, "fork"))
        self.assertFalse(check([], head, "fork"))

    def test_upstream_prs_read_reviews_from_the_reviews_endpoint(self):
        node = {
            "id": "PR_x", "number": 795, "title": "t", "mergedAt": None, "state": "OPEN", "isDraft": False, "merged": False, "headRefName": "b",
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

            def pages(self, path, keep=None):
                if path.endswith("/comments"):
                    return [{"created_at": "2026-12-15T10:00:00Z", "author_association": "OWNER", "user": {"login": "maint"}}]
                self.path = path
                return reviews

            def get(self, path, keep=None):
                if "/commits/" in path:
                    return {"commit": {"committer": {"date": "2026-12-14T10:00:00Z"}}}
                return {"mergeable_state": "dirty"}

        client = Fake()
        result = collect.upstream_prs(client, "up/stream", "fork")
        self.assertEqual(list(result), [795])
        self.assertEqual(client.path, "repos/up/stream/pulls/795/reviews")
        self.assertEqual(result[795]["review"], "changes_requested")
        self.assertEqual(result[795]["review_commit"], "old")
        self.assertTrue(result[795]["review_stale"])
        self.assertTrue(result[795]["conflict"])
        self.assertTrue(result[795]["maintainer_commented_after_head"])

    def test_ancestry_uses_compare_status_and_caches(self):
        calls = []

        class Fake:
            def get(self, path, keep=None):
                calls.append(path)
                return {"status": "ahead"}

        is_ancestor = collect.ancestry(Fake(), "o/r")
        self.assertTrue(is_ancestor("a", "b"))
        self.assertTrue(is_ancestor("a", "b"))
        self.assertEqual(calls, ["repos/o/r/compare/a...b"])


class Lookups(unittest.TestCase):
    def client(self, code):
        def opener(request, timeout):
            raise collect.urllib.error.HTTPError(request.full_url, code, "x", {}, None)

        return collect.GitHub("t", opener)

    def test_only_a_404_counts_as_missing(self):
        with self.assertRaises(RuntimeError) as gone:
            self.client(404).get("repos/o/r/x")
        with self.assertRaises(RuntimeError) as failed:
            self.client(502).get("repos/o/r/x")
        self.assertTrue(collect.missing(gone.exception))
        self.assertFalse(collect.missing(failed.exception))
        self.assertFalse(collect.missing(RuntimeError("404 in the text only")))

    def test_a_missing_list_is_empty_and_other_failures_still_raise(self):
        self.assertEqual(collect.or_default(lambda: self.client(404).pages("repos/o/r/x"), []), [])
        with self.assertRaises(RuntimeError):
            collect.or_default(lambda: self.client(500).pages("repos/o/r/x"), [])

    def test_blockers_children_and_check_runs_of_a_vanished_issue_are_empty(self):
        issues = {1: {"state": "open", "sub_issue_count": 2}}
        collect.add_blockers(self.client(404), "o/r", issues)
        collect.add_children(self.client(404), "o/r", issues)
        self.assertEqual((issues[1]["blocked_by"], issues[1]["children"]), ([], []))

    def test_an_unknown_commit_is_not_an_ancestor_and_a_server_error_is_not_swallowed(self):
        self.assertFalse(collect.ancestry(self.client(404), "o/r")("a", "b"))
        with self.assertRaises(RuntimeError):
            collect.ancestry(self.client(500), "o/r")("a", "b")


class SubmissionRuns(unittest.TestCase):
    def client(self, runs, checks):
        calls = []

        def opener(request, timeout):
            calls.append(request.full_url)
            url = request.full_url
            if "/actions/workflows/" in url:
                status = url.split("status=")[1].split("&")[0]
                return Response({"workflow_runs": [{"id": r, "status": status, "html_url": f"https://x/runs/{r}", "extra": 1} for r in runs.get(status, [])]})
            sha = url.split("/commits/")[1].split("/")[0]
            return Response({"check_runs": checks.get(sha, [])})

        return collect.GitHub("t", opener), calls

    def forks(self):
        return {
            7: {"merged": True, "merge_sha": "aaa", "head_ref": "fix/a"},
            8: {"merged": True, "merge_sha": "bbb", "head_ref": "fix/b"},
            9: {"merged": True, "merge_sha": "ccc", "head_ref": "feature/c"},
            10: {"merged": False, "merge_sha": None, "head_ref": "fix/d"},
        }

    def test_each_active_run_maps_to_the_fork_pr_whose_merge_commit_it_was_recorded_on(self):
        app = {"slug": "github-actions"}
        client, calls = self.client({"waiting": [11], "in_progress": [12], "queued": [13]}, {"aaa": [{"external_id": "11", "app": app}], "bbb": [{"external_id": "12", "app": app}, {"external_id": "99", "app": app}]})
        found = collect.submission_runs(client, "o/f", self.forks(), set())
        self.assertEqual(found["by_pr"], {7: {"state": "Waiting for approval", "url": "https://x/runs/11", "run": 11}, 8: {"state": "Running", "url": "https://x/runs/12", "run": 12}})
        self.assertEqual(found["unmapped"], [13])
        self.assertFalse([u for u in calls if "/commits/ccc/" in u or "/commits/None/" in u])

    def test_a_finished_run_or_a_foreign_check_is_ignored(self):
        client, _ = self.client({"waiting": [11]}, {"aaa": [{"external_id": "11", "app": {"slug": "other"}}, {"external_id": None, "app": None}]})
        found = collect.submission_runs(client, "o/f", self.forks(), set())
        self.assertEqual(found, {"by_pr": {}, "unmapped": [11]})

    def test_no_active_run_means_no_check_lookups(self):
        client, calls = self.client({}, {})
        self.assertEqual(collect.submission_runs(client, "o/f", self.forks(), set()), {"by_pr": {}, "unmapped": []})
        self.assertFalse([u for u in calls if "/commits/" in u])

    def test_a_branch_already_submitted_upstream_is_not_looked_up(self):
        client, calls = self.client({"waiting": [11]}, {})
        collect.submission_runs(client, "o/f", self.forks(), {"fix/a", "fix/b"})
        self.assertFalse([u for u in calls if "/commits/" in u])


if __name__ == "__main__":
    unittest.main()
