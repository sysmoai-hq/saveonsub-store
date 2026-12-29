"""/ai-tools tool links name the tool in the fragment (#t=), never a query string (crawl trap)."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import ai_tools_directory as atd  # noqa: E402

SITE = ROOT / "_site"


class ToolUrl(unittest.TestCase):
    def test_fragment_not_query(self):
        self.assertEqual(atd.tool_url("chatgpt"), "/ai-tools/tool#t=chatgpt")
        self.assertNotIn("?", atd.tool_url("a b"))

    def test_slug_is_quoted(self):
        self.assertEqual(atd.tool_url("a b"), "/ai-tools/tool#t=a%20b")


class ToolScript(unittest.TestCase):
    def test_reads_fragment_then_old_query(self):
        js = atd.TOOL_JS
        self.assertIn('location.hash.replace(/^#/,"")', js)
        self.assertIn('new URLSearchParams(location.search).get("t")', js)  # old ?t= links keep working

    def test_rerenders_on_fragment_change(self):
        self.assertIn('addEventListener("hashchange"', atd.TOOL_JS)

    def test_no_query_links_in_scripts(self):
        self.assertNotIn("tool?t=", atd.TOOL_JS)
        src = Path(atd.__file__).read_text(encoding="utf-8")  # hub search script and card links too
        self.assertNotIn('href="/ai-tools/tool?t=', src)
        self.assertNotIn("tool?t={", src)


@unittest.skipUnless(shutil.which("node"), "node not on PATH")
class ToolScriptBehaviour(unittest.TestCase):
    """Runs TOOL_JS for real (fake fetch and location) and reads the heading it shows."""

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            js = Path(d) / "tool.js"
            js.write_text(atd.TOOL_JS, encoding="utf-8")
            res = subprocess.run(["node", str(ROOT / "tests" / "ai_tools_tool_js_harness.js"), str(js)],
                                 capture_output=True, text=True, timeout=60, check=True)
        cls.out = json.loads(res.stdout)

    def test_fragment_and_old_query(self):
        self.assertEqual(self.out["encoded"], "AB")
        self.assertEqual(self.out["oldQuery"], "ChatGPT")
        self.assertEqual(self.out["hashWins"], "ChatGPT")

    def test_in_page_anchor_keeps_the_tool(self):
        self.assertEqual(self.out["skipLink"], "ChatGPT")
        self.assertEqual(self.out["emptyHash"], "ChatGPT")

    def test_compare_with_switches_tool(self):
        self.assertEqual(self.out["compareWith"], "Claude")

    def test_slower_older_load_never_overwrites_the_newer_tool(self):
        self.assertEqual(self.out["race"], "Claude")

    def test_unknown_tool(self):
        self.assertEqual(self.out["unknown"], "Tool not found")


@unittest.skipUnless((atd.SRC / "directory" / "index.json").exists(), "UTSHO export not present")
class RenderedPages(unittest.TestCase):
    def test_no_rendered_page_links_a_query_url(self):
        d = atd.load()
        bad = [rel for rel, (_, _, main, _) in atd.pages(d).items() if "tool?t=" in main]
        self.assertEqual(bad, [])

    def test_cards_link_the_fragment_url(self):
        d = atd.load()
        mains = "".join(main for _, (_, _, main, _) in atd.pages(d).items())
        self.assertIn('href="/ai-tools/tool#t=', mains)


@unittest.skipUnless((SITE / "index.html").exists(), "built _site not present")
class StagedSite(unittest.TestCase):
    def test_no_staged_file_links_a_query_url(self):
        files = [*SITE.rglob("*.html"), *(SITE / "ai-tools" / "data").rglob("*.js")]
        bad = [f.relative_to(SITE).as_posix() for f in files if "tool?t=" in f.read_text(encoding="utf-8", errors="replace")]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
