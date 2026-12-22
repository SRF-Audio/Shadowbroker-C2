import argparse
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import changed_paths as cp

RULES = json.loads((Path(__file__).parent / "paths.json").read_text(encoding="utf-8"))


def on(*files):
    return {name for name, value in cp.classify(files, RULES).items() if value}


class Classify(unittest.TestCase):
    def test_frontend_only(self):
        self.assertEqual(on("frontend/src/app/page.tsx"), {"frontend", "image_frontend", "code"})

    def test_privacy_core_change_runs_frontend_and_backend(self):
        self.assertEqual(
            on("privacy-core/src/lib.rs"),
            {"frontend", "backend", "windows", "image_frontend", "image_backend", "code"},
        )

    def test_backend_only(self):
        self.assertEqual(
            on("backend/services/x.py"),
            {"backend", "windows", "image_backend", "code"},
        )

    def test_readme_runs_docs_only(self):
        self.assertEqual(on("README.md", "docs/a.md"), {"docs"})

    def test_mesh_docs_also_run_backend(self):
        self.assertEqual(on("docs/mesh/threat-model.md"), {"docs", "backend"})

    def test_helm_chart(self):
        self.assertEqual(on("helm/chart/values.yaml"), {"helm", "code"})

    def test_tooling_runs_toolchain_and_code(self):
        self.assertEqual(on("tooling/hooks/x.py"), {"toolchain", "code"})

    def test_ci_workflow_runs_all_product_jobs(self):
        self.assertEqual(
            on(".github/workflows/ci.yml"),
            {"frontend", "backend", "windows", "code"},
        )

    def test_ignored_runs_nothing(self):
        self.assertEqual(on("viewer/README.md", "renovate.json"), set())

    def test_unmatched_file_runs_product_jobs(self):
        self.assertEqual(on("start.sh"), {"frontend", "backend", "windows", "code"})

    def test_mixed_change_unions(self):
        self.assertEqual(
            on("README.md", "frontend/src/a.ts"),
            {"docs", "frontend", "image_frontend", "code"},
        )

    def test_unknown_event_runs_everything(self):
        self.assertTrue(all(cp.all_groups(RULES).values()))

    def test_glob_matching(self):
        self.assertTrue(cp.matches("a/b/c.md", ["**/*.md"]))
        self.assertTrue(cp.matches("c.md", ["**/*.md"]))
        self.assertFalse(cp.matches("a/c.mdx", ["**/*.md"]))
        self.assertTrue(cp.matches("docker-compose.e2e.yml", ["docker-compose*.yml"]))


class WorkflowJobs(unittest.TestCase):
    PATH = ".github/workflows/ci.yml"

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.original_root = cp.ROOT
        cp.ROOT = self.root
        self.addCleanup(setattr, cp, "ROOT", self.original_root)
        self.git("init", "-q")

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    def write(self, text):
        target = self.root / self.PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def workflow(self, changes="a", frontend="a", backend="a", header="push"):
        return (
            f"on: {header}\n"
            "jobs:\n"
            f"  changes:\n    runs-on: {changes}\n    steps: [one]\n"
            f"  frontend:\n    runs-on: {frontend}\n    steps: [one]\n"
            f"  backend:\n    runs-on: {backend}\n    steps: [one]\n"
        )

    def groups(self, before, after):
        self.write(before)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")
        base = self.git("rev-parse", "HEAD")
        self.write(after)
        got = cp.classify_change([self.PATH], base, RULES)
        return {name for name, value in got.items() if value}

    def test_runner_label_change_runs_no_suite(self):
        got = self.groups(self.workflow(), self.workflow(changes="quick", frontend="b"))
        self.assertEqual(got, {"code"})

    def test_changed_step_runs_only_its_suite(self):
        after = self.workflow().replace("backend:\n    runs-on: a\n    steps: [one]", "backend:\n    runs-on: a\n    steps: [two]")
        self.assertEqual(self.groups(self.workflow(), after), {"code", "backend"})

    def test_changed_trigger_runs_every_suite(self):
        got = self.groups(self.workflow(), self.workflow(header="pull_request"))
        self.assertTrue({"frontend", "backend", "windows"} <= got)

    def test_unmapped_job_runs_every_suite(self):
        after = self.workflow() + "  extra:\n    steps: [one]\n"
        got = self.groups(self.workflow(), after)
        self.assertTrue({"frontend", "backend", "windows"} <= got)

    def test_unparseable_workflow_runs_every_suite(self):
        got = self.groups(self.workflow(), "jobs: [\n")
        self.assertTrue({"frontend", "backend", "windows"} <= got)

    def test_new_workflow_runs_every_suite(self):
        self.git("commit", "-q", "--allow-empty", "-m", "base")
        base = self.git("rev-parse", "HEAD")
        self.write(self.workflow())
        got = cp.classify_change([self.PATH], base, RULES)
        self.assertTrue(got["frontend"] and got["backend"] and got["windows"])


class PushRepo(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.git("init", "-q")
        self.shas = []
        self.original_root = cp.ROOT
        cp.ROOT = self.root
        self.addCleanup(setattr, cp, "ROOT", self.original_root)

    def git(self, *args):
        result = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()

    def commit(self, path):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(len(self.shas)))
        self.git("add", "-A")
        self.git("commit", "-q", "-m", path)
        sha = self.git("rev-parse", "HEAD")
        self.shas.append(sha)
        return sha

    def resolve(self, before, frontend="", backend=""):
        args = argparse.Namespace(
            event="push",
            before=before,
            published_frontend=frontend,
            published_backend=backend,
        )
        return {k for k, v in cp.resolve(args, RULES).items() if v}

    def test_docs_push_builds_nothing(self):
        first = self.commit("frontend/a.ts")
        self.commit("README.md")
        got = self.resolve(first, first, first)
        self.assertEqual(got, {"docs"})

    def test_unbuilt_earlier_commit_is_not_forgotten(self):
        published = self.commit("start.sh")
        self.commit("backend/a.py")
        before = self.commit("frontend/a.ts")
        self.commit("README.md")
        got = self.resolve(before, published, published)
        self.assertTrue({"image_frontend", "image_backend"} <= got)

    def test_frontend_only_since_published_skips_backend_image(self):
        published = self.commit("backend/a.py")
        before = self.commit("frontend/a.ts")
        self.commit("frontend/b.ts")
        got = self.resolve(before, published, published)
        self.assertIn("image_frontend", got)
        self.assertNotIn("image_backend", got)

    def test_unknown_published_revision_builds_both(self):
        before = self.commit("frontend/a.ts")
        self.commit("frontend/b.ts")
        got = self.resolve(before, "", "")
        self.assertTrue({"image_frontend", "image_backend"} <= got)

    def test_unknown_before_runs_everything(self):
        self.commit("frontend/a.ts")
        got = self.resolve("0" * 40)
        self.assertTrue({"frontend", "backend", "windows", "helm", "docs"} <= got)

    def test_tag_event_runs_everything(self):
        self.commit("README.md")
        args = argparse.Namespace(
            event="tag", before="", published_frontend="", published_backend=""
        )
        self.assertTrue(all(cp.resolve(args, RULES).values()))


if __name__ == "__main__":
    unittest.main()
