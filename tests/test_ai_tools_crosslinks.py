"""Store pages link the AI Tools Directory category that covers the same job.

/c/<category> pages follow the STORE_TO_DIRECTORY table; /p/<product> pages follow the category
of the tools named by that product's approved price rows. The staged check lives in
`ai_tools_directory.py --check`; these tests cover the mapping and the markup.
"""
from __future__ import annotations

import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import ai_tools_directory as atd  # noqa: E402


class CrossLinkMapping(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = atd.load()
        cls.known = {c["key"] for c in cls.d["index"]["categories"]}

    def test_every_mapped_directory_category_exists(self):
        for slug, keys in atd.STORE_TO_DIRECTORY.items():
            with self.subTest(store_category=slug):
                self.assertTrue(keys)
                self.assertLessEqual(len(keys), atd.CROSS_MAX)
                self.assertFalse(set(keys) - self.known, f"unknown directory category in {keys}")

    def test_every_mapped_store_category_page_exists(self):
        for slug in atd.STORE_TO_DIRECTORY:
            with self.subTest(store_category=slug):
                self.assertTrue((ROOT / "c" / f"{slug}.html").is_file())

    def test_product_categories_come_from_price_rows(self):
        cats = atd.product_categories(self.d)
        self.assertGreater(len(cats), 0)
        tool_category = {t["slug"]: t["category"] for t in self.d["index"]["tools"]}
        allowed: dict[str, set[str]] = {}
        for row in self.d["prices"]["prices"]:
            for store in row.get("store") or []:
                allowed.setdefault(store["product"], set()).update(
                    tool_category[s] for s in row.get("tools") or [] if s in tool_category)
        for product, keys in cats.items():
            with self.subTest(product=product):
                self.assertTrue(1 <= len(keys) <= atd.CROSS_MAX)
                self.assertEqual(len(keys), len(set(keys)))
                self.assertFalse(set(keys) - self.known)
                self.assertFalse(set(keys) - allowed[product])

    def test_targets_cover_both_languages(self):
        targets = atd.crosslink_targets(self.d)
        for rel, keys in targets.items():
            if rel.startswith("bn/"):
                continue
            with self.subTest(page=rel):
                self.assertEqual(targets.get("bn/" + rel), keys)
        self.assertIn("c/ai-video", targets)
        self.assertNotIn("c/bundles", targets)

    def test_markup_uses_relative_links_and_the_page_language(self):
        en = atd.crosslink_html(self.d, "c/ai-video", ["video", "editing"])
        bn = atd.crosslink_html(self.d, "bn/p/runway", ["video"])
        self.assertEqual(re.findall(r'href="([^"]+)"', en), ["../ai-tools/c/video", "../ai-tools/c/editing"])
        self.assertEqual(re.findall(r'href="([^"]+)"', bn), ["../../ai-tools/c/video"])
        names = {c["key"]: c for c in self.d["index"]["categories"]}
        self.assertIn(">" + atd.esc(names["video"]["en"]) + "<", en)
        self.assertIn(">" + atd.esc(names["video"]["bn"]) + "<", bn)
        self.assertIn("AI টুল ডিরেক্টরিতে", bn)
        for block in (en, bn):
            self.assertEqual(block.count(atd.CROSS), 1)
            self.assertNotIn("৳", block)
            self.assertFalse(re.search(r"cheapest|best|#1", block, re.I))


class CrossLinkWriter(unittest.TestCase):
    def setUp(self):
        self.d = atd.load()
        self._site = atd.SITE
        self.tmp = tempfile.TemporaryDirectory()
        atd.SITE = Path(self.tmp.name)
        for rel in ("c/ai-video", "bn/c/ai-video", "c/bundles"):
            page = atd.SITE / f"{rel}.html"
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text("<html><body><main><h1>x</h1></main></body></html>", encoding="utf-8")

    def tearDown(self):
        atd.SITE = self._site
        self.tmp.cleanup()

    def test_writes_once_at_the_end_of_main_and_skips_unmapped_pages(self):
        self.assertEqual(atd.cross_link(self.d), 2)
        self.assertEqual(atd.cross_link(self.d), 0)  # second run changes nothing
        en = (atd.SITE / "c/ai-video.html").read_text(encoding="utf-8")
        self.assertEqual(en.count(atd.CROSS), 1)
        self.assertRegex(en, r"</p>\n</main>")
        self.assertIn('href="../ai-tools/c/video"', en)
        self.assertIn('href="../../ai-tools/c/video"', (atd.SITE / "bn/c/ai-video.html").read_text(encoding="utf-8"))
        self.assertNotIn(atd.CROSS, (atd.SITE / "c/bundles.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
