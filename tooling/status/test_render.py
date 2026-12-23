import importlib.util
import shutil
import subprocess
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("render", HERE / "render.py")
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)


META = {"generated_at": "2026-12-16T09:03:13+00:00", "fork": "o/fork", "upstream": "o/up"}


def row(**over):
    base = {
        "priority": 1,
        "issue": 5,
        "issue_state": "open",
        "fork_pr": 10,
        "fork_pr_status": "open, checks passing",
        "fork_pr_state": "open",
        "upstream_issues": [],
        "upstream_pr": None,
        "upstream_pr_status": "not opened",
        "upstream_pr_state": "not opened",
        "fork_blocked_by": [],
        "upstream_blocked_by": [],
        "next_owner": "Owner",
        "next": "merge",
        "problem": None,
        "title": "A fix",
        "in_project": True,
        "fork_prs": [10],
    }
    base.update(over)
    return base


class Render(unittest.TestCase):
    def test_document_excludes_volatile_fields(self):
        text = render.document([row()])
        self.assertNotIn("next", text)

    def test_readme_text_has_no_cluster_dependent_words(self):
        text = render.markdown([row(fork_pr_status="merged, deployed", fork_pr_state="merged")], {"fork": "o/f", "upstream": "u/r"}, readme=True)
        self.assertIn("merged", text)
        self.assertNotIn("deployed", text)

    def test_readme_status(self):
        committed = [render.published(row())]
        self.assertEqual(render.readme_status(row(), committed), "current")
        self.assertEqual(render.readme_status(row(upstream_pr=816), committed), "missing")
        self.assertEqual(render.readme_status(row(upstream_pr_state="open", issue_state="closed"), committed), "stale")
        self.assertEqual(render.readme_status(row(issue_state="closed"), committed), "not listed")
        self.assertEqual(render.readme_status(row(issue=6), committed), "missing")
        self.assertEqual(render.readme_status(row(), None), "not generated")

    def test_readme_status_tells_rows_without_an_issue_apart(self):
        committed = [render.published(row(issue=None, fork_pr=None, upstream_pr=798)), render.published(row(issue=None, fork_pr=None, upstream_pr=799))]
        self.assertEqual(render.readme_status(row(issue=None, fork_pr=None, upstream_pr=799), committed), "current")

    def test_page_has_every_element_the_poll_swaps_and_a_version(self):
        page = render.page([row()], None, META)
        for needle in ("id='top'", "id='banner'", "id='sources'", "class='wrap'", "name='page-version' content='" + render.page_version() + "'"):
            self.assertIn(needle, page)

    def test_poll_reloads_once_when_the_server_page_lacks_an_element(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        harness = (
            "const store={};global.sessionStorage={getItem:k=>store[k]||null,setItem:(k,v)=>{store[k]=v}};"
            "let reloads=0;global.location={reload:()=>{reloads++}};"
            "const live={innerHTML:'x',getAttribute:()=>'v1'};let beacons=0;"
            "const current={querySelector:s=>live,querySelectorAll:()=>[],getElementById:()=>({}),addEventListener(){},hidden:false};"
            "const missing={querySelector:s=>s==='#banner'?null:live};"
            "global.document=current;global.Intl=Intl;global.DOMParser=function(){this.parseFromString=()=>missing};"
            "let outcome=[];global.fetch=(u,o)=>{if(o&&o.method==='POST')beacons++;return Promise.resolve({ok:true,text:()=>Promise.resolve('')})};"
            "let tick;global.setInterval=f=>{tick=f;return 1};global.clearInterval=()=>{};"
            "const el={textContent:''};current.getElementById=()=>el;"
            "const run=new Function(process.argv[1]);run();tick();tick();"
            "setTimeout(()=>{console.log(JSON.stringify({reloads,beacons,note:el.textContent}))},50);"
        )
        result = subprocess.run([node, "-e", harness, render.POLL], capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('"reloads":1', result.stdout)
        self.assertIn('"beacons":3', result.stdout)

    def test_markdown_has_all_columns(self):
        lines = render.markdown([row(upstream_blocked_by=[815])]).splitlines()
        self.assertEqual(lines[0].count("|"), len(render.HEADERS) + 1)
        self.assertIn("#815", lines[2])

    def test_page_escapes_and_counts_owner_work(self):
        page = render.page([row(fork_pr_status="<b>")], None, META)
        self.assertIn("&lt;b&gt;", page)
        self.assertIn("Waiting on you: <b>1</b>", page)

    def test_numbers_link_and_time_is_readable(self):
        page = render.page([row(upstream_pr=7, upstream_blocked_by=[3])], None, META)
        self.assertIn("href='https://github.com/o/fork/issues/5'", page)
        self.assertIn("href='https://github.com/o/up/issues/7'", page)
        self.assertIn("href='https://github.com/o/up/issues/3'", page)
        self.assertIn("16 Dec 2026, 09:03:13 UTC", page)
        self.assertIn("class='owner'", page)

    def test_upstream_review_commit_is_linked(self):
        page = render.page([row(upstream_pr=7, upstream_review_commit="a" * 40, upstream_head="b" * 40)], None, META)
        self.assertIn("pull/7/commits/" + "a" * 40, page)
        self.assertIn("review on", page)

    def test_row_without_fork_issue(self):
        page = render.page([row(issue=None, next_owner="Agent", next="x", problem="p")], None, META)
        self.assertIn("class='problem'", page)


if __name__ == "__main__":
    unittest.main()
