"""Store pages link the AI Tools Directory category that covers the same job.

/p/<product> pages follow the category of the tools named by that product's approved price
rows; /c/<category> pages follow the categories most of their listed products fall in. The
staged check lives in `ai_tools_directory.py --check`; these tests cover the mapping, the
markup, and that the line leaves the end of <main> as the other build steps expect it.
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

    def test_store_category_follows_its_listed_products(self):
        products = {"a": ["video"], "b": ["video", "editing"], "c": ["editing"], "d": ["avatar"]}
        page = "".join(f'<a class="pcard" href="../p/{p}">x</a>' for p in ("a", "b", "c", "d", "a", "zz"))
        keys = atd.store_category_keys(self.d, page, products)
        order = [c["key"] for c in self.d["index"]["categories"]]
        self.assertEqual(set(keys), {"video", "editing", "avatar"})
        self.assertEqual(keys[:2], sorted(["video", "editing"], key=order.index))  # 2 products each
        self.assertEqual(keys[2], "avatar")
        self.assertEqual(atd.store_category_keys(self.d, "<p>no products</p>", products), [])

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


PRODUCT_TAIL = '<section class="mt3"><a href="https://wa.me/x">Ask</a></section>\n  </div></main>'
CATEGORY_TAIL = '<div class="notice mt3">Not sure which one?</div>\n</div></main>'


class CrossLinkWriter(unittest.TestCase):
    def setUp(self):
        self.d = atd.load()
        self.product = next(iter(atd.product_categories(self.d)))
        self._site = atd.SITE
        self.tmp = tempfile.TemporaryDirectory()
        atd.SITE = Path(self.tmp.name)
        cards = f'<a class="pcard" href="../p/{self.product}">x</a>'
        pages = {
            f"p/{self.product}": PRODUCT_TAIL, f"bn/p/{self.product}": PRODUCT_TAIL,
            "c/some-category": cards + CATEGORY_TAIL, "bn/c/some-category": cards + CATEGORY_TAIL,
            "c/empty-category": CATEGORY_TAIL, "p/not-in-price-rows": PRODUCT_TAIL,
        }
        for rel, tail in pages.items():
            page = atd.SITE / f"{rel}.html"
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(f'<html><body><main id="main"><div class="wrap"><h1>x</h1>{tail}</body></html>',
                            encoding="utf-8")

    def tearDown(self):
        atd.SITE = self._site
        self.tmp.cleanup()

    def read(self, rel: str) -> str:
        return (atd.SITE / f"{rel}.html").read_text(encoding="utf-8")

    def test_targets_cover_both_languages_and_skip_pages_without_a_match(self):
        targets = atd.crosslink_targets(self.d)
        keys = atd.product_categories(self.d)[self.product]
        for rel in (f"p/{self.product}", "c/some-category"):
            self.assertEqual(targets[rel], keys)
            self.assertEqual(targets["bn/" + rel], keys)
        self.assertNotIn("c/empty-category", targets)
        self.assertNotIn("p/not-in-price-rows", targets)

    def test_writes_once_inside_the_container_and_keeps_the_end_of_main(self):
        self.assertEqual(atd.cross_link(self.d), 4)
        self.assertEqual(atd.cross_link(self.d), 0)  # second run changes nothing
        key = atd.product_categories(self.d)[self.product][0]
        for rel, up in ((f"p/{self.product}", "../"), ("c/some-category", "../"),
                        (f"bn/p/{self.product}", "../../"), ("bn/c/some-category", "../../")):
            text = self.read(rel)
            with self.subTest(page=rel):
                self.assertEqual(text.count(atd.CROSS), 1)
                self.assertIn(f'href="{up}ai-tools/c/{key}"', text)
                # Other build steps and tests match "</div></main>" at the end of the page body.
                self.assertRegex(text, r"</a></p>\n?\s*</div></main>")
                self.assertEqual(text.count("</div></main>"), 1)
        for rel in ("c/empty-category", "p/not-in-price-rows"):
            self.assertNotIn(atd.CROSS, self.read(rel))

    def test_staged_check_passes_after_writing_and_names_a_page_that_lost_its_line(self):
        for key in {k for keys in atd.crosslink_targets(self.d).values() for k in keys}:
            page = atd.SITE / "ai-tools" / "c" / f"{key}.html"
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text("<html></html>", encoding="utf-8")
        self.assertTrue(atd.check_crosslinks(self.d))  # nothing written yet: every staged target is reported
        atd.cross_link(self.d)
        self.assertEqual(atd.check_crosslinks(self.d), [])
        rel = f"bn/p/{self.product}"
        page = atd.SITE / f"{rel}.html"
        page.write_text(re.sub(rf"<p {atd.CROSS}[^>]*>.*?</p>", "", self.read(rel), flags=re.S), encoding="utf-8")
        errors = atd.check_crosslinks(self.d)
        self.assertEqual(len(errors), 1)
        self.assertIn(rel, errors[0])

    def test_a_page_without_the_expected_end_is_left_alone_and_reported(self):
        rel = f"p/{self.product}"
        (atd.SITE / f"{rel}.html").write_text("<html><body><main><h1>x</h1></main></body></html>", encoding="utf-8")
        atd.cross_link(self.d)
        self.assertNotIn(atd.CROSS, self.read(rel))
        self.assertTrue(any(e.startswith(rel + ":") for e in atd.check_crosslinks(self.d)))


if __name__ == "__main__":
    unittest.main()
