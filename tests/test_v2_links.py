"""v2 preview: internal links resolve, search answers Bangla, English and misspelt queries, and the page works without JavaScript."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "v2"))
sys.dont_write_bytecode = True
from lib import testkit  # noqa: E402

HARNESS = r"""
const fs=require('fs'),vm=require('vm');
const [js,idx,qs]=process.argv.slice(1);
const el=()=>({addEventListener(){},setAttribute(){},getAttribute(){return null},classList:{remove(){}},toggleAttribute(){},hasAttribute(){return false}});
const win={};
vm.runInNewContext(fs.readFileSync(js,'utf8'),{window:win,document:{documentElement:el(),querySelector:()=>null,getElementById:()=>null,addEventListener(){}},location:{search:''},URLSearchParams});
const index=JSON.parse(fs.readFileSync(idx,'utf8')),out={};
for(const q of JSON.parse(qs)) out[q]=win.sosV2.search(index,q).slice(0,5).map(r=>r.u);
console.log(JSON.stringify(out));
"""


def resolves(url: str) -> bool:
    path = url.split("#")[0].split("?")[0]
    if path in ("", "/"):
        return True
    rel = path.strip("/")
    for base in (testkit.DIST, testkit.SITE):  # a few live pages (cart, quiz, tracking) are not re-skinned and stay governed
        if (base / rel).is_file() or (base / (rel + ".html")).is_file() or (base / rel / "index.html").is_file():
            return True
    return False


class V2Links(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = testkit.pages()

    def test_internal_links_and_assets_resolve(self):
        broken = []
        for rel, page in self.pages.items():
            for url in set(re.findall(r'(?:href|src|action|data-index)="(/[^"]*)"', page)):
                if not resolves(url):
                    broken.append(f"{rel} -> {url}")
        self.assertEqual(broken[:15], [], f"{len(broken)} broken internal links")

    def test_in_page_anchors_exist(self):
        for rel, page in self.pages.items():
            ids = set(re.findall(r'\bid="([^"]+)"', page))
            for frag in set(re.findall(r'href="#([^"]+)"', page)):
                self.assertIn(frag, ids, f"{rel}: #{frag} has no target")

    def test_heading_outline_never_skips_a_level(self):
        for rel, page in self.pages.items():
            levels = [int(n) for n in re.findall(r"<h([1-6])[ >]", re.search(r"<main.*</main>", page, re.S).group(0))]
            for before, after in zip(levels, levels[1:]):
                self.assertLessEqual(after - before, 1, f"{rel}: heading jumps from h{before} to h{after}")

    def test_search_finds_english_bangla_and_misspelt_queries(self):
        node = shutil.which("node")
        self.assertIsNotNone(node, "node is required for the search test (the repository's other JS tests need it too)")
        queries = {"chatgpt": "/p/chatgpt", "চ্যাটজিপিটি": "/p/chatgpt", "chatgtp": "/p/chatgpt", "netflix price": "/p/netflix", "নেটফ্লিক্স দাম": "/p/netflix",
                   "canva dam": "/p/canva-pro", "midjurney": "/p/midjourney", "claud": "/p/claude"}
        for code, prefix in (("en", ""), ("bn", "/bn")):
            out = subprocess.run([node, "-e", HARNESS, str(ROOT / "v2/ops/assets/v2.js"), str(testkit.DIST / f"assets/v2/search-{code}.json"),
                                  json.dumps(list(queries) + ["qqqzzzxxx"], ensure_ascii=False)], capture_output=True, text=True, check=True)
            got = json.loads(out.stdout)
            for query, want in queries.items():
                self.assertTrue(got[query] and got[query][0].startswith(prefix + want), f"{code}: {query!r} -> {got[query][:3]}")
            self.assertEqual(got["qqqzzzxxx"], [])

    def test_works_without_javascript(self):
        """Everything except search results is plain HTML: links, labels, prices and WhatsApp actions."""
        page = self.pages["p/chatgpt-plus.html"]
        self.assertIn('<details class="menu"><summary', page)  # the menu is a native disclosure: no script needed
        self.assertRegex(page, r'<a class="btn btn--accent label__cta" href="https://wa\.me/\d+\?text=')
        self.assertIn("<noscript>", self.pages["search.html"])

    def test_motion_respects_reduced_motion_and_targets_are_44px(self):
        css = (testkit.DIST / "assets/v2/v2.css").read_text(encoding="utf-8")
        self.assertIn("@media (prefers-reduced-motion:reduce)", css)
        self.assertNotRegex(re.sub(r"@media \(prefers-reduced-motion:no-preference\)\{.*?\}\s*\}\s*\}", "", css, flags=re.S), r"animation-timeline")
        self.assertIn("min-block-size:2.75rem", css)
        self.assertNotRegex(css, r"\b(?:margin|padding|border)-(?:left|right)\b|\btext-align:(?:left|right)\b", "use logical properties")
        self.assertEqual(len(set(re.findall(r"border-radius:(\d+px)", css))), 1 if re.search(r"border-radius:\d+px", css) else 0)


if __name__ == "__main__":
    unittest.main()
