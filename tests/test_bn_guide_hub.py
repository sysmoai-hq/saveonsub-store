"""Tests for bn_guide_hub.py (Bangla guide hub at /bn/blog and Bangla nav links)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import bn_guide_hub as hub  # noqa: E402

SHELL = ('<!DOCTYPE html>\n<html lang="bn">\n<head>\n<title>প্রশ্নোত্তর | SAVEONSUB</title>\n'
         '<meta name="description" content="x">\n<link rel="canonical" href="https://saveonsub.com/bn/faq">\n'
         '<link rel="alternate" hreflang="bn-bd" href="https://saveonsub.com/bn/faq">\n'
         '<link rel="alternate" hreflang="en-bd" href="https://saveonsub.com/faq">\n'
         '<meta property="og:title" content="x"><meta property="og:url" content="https://saveonsub.com/bn/faq">\n'
         '<script type="application/ld+json">{"@type": "FAQPage"}</script>\n</head><body>'
         '<nav><a href="../blog/">গাইড</a></nav><main id="main"><h1>প্রশ্নোত্তর</h1></main></body></html>')


class BnGuideHub(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.site = Path(self.tmp.name)
        (self.site / "bn").mkdir()
        (self.site / "blog").mkdir()
        self._site = hub.SITE
        hub.SITE = self.site
        self.items = hub.guides()

    def tearDown(self):
        hub.SITE = self._site
        self.tmp.cleanup()

    def test_hub_lists_every_guide_and_is_self_canonical(self):
        out = hub.render(SHELL, self.items)
        # 18 Bangla guides when the hub was written; the 16 Dec takedowns and
        # delistings (#264, #265) removed some, so keep a floor, not the old count.
        self.assertGreaterEqual(len(self.items), 15)
        for g in self.items:
            self.assertIn(f'href="../blog/{g["slug"]}"', out)
        self.assertIn('<link rel="canonical" href="https://saveonsub.com/bn/blog">', out)
        self.assertIn('hreflang="bn-bd" href="https://saveonsub.com/bn/blog"', out)
        self.assertNotIn('hreflang="en-bd"', out)
        self.assertNotIn("FAQPage", out)
        self.assertIn('"@type": "CollectionPage"', out)
        self.assertIn("<title>বাংলা গাইড: AI টুল ও সাবস্ক্রিপশন | SAVEONSUB</title>", out)
        self.assertNotRegex(out, r"৳|cheapest|guarantee")

    def test_relink_only_matching_depth(self):
        page = self.site / "bn" / "faq.html"
        text = '<a href="../blog/">গাইড</a> <a href="../blog/some-guide">x</a> <a href="../../blog/">y</a>'
        out = hub.relink(page, text)
        self.assertIn('<a href="../bn/blog">গাইড</a>', out)
        self.assertIn('href="../blog/some-guide"', out)
        self.assertIn('href="../../blog/"', out)  # different depth: not a nav link of this page

    def test_relink_root_page_and_guide_crumb(self):
        self.assertEqual(hub.relink(self.site / "bn.html", '<a href="blog/">গাইড</a>'), '<a href="bn/blog">গাইড</a>')
        crumb = '<div class="crumbs"><a href="../bn">হোম</a> › <a href="./">গাইড</a> › X</div>'
        out = hub.relink(self.site / "blog" / "x.html", crumb)
        self.assertIn('› <a href="../bn/blog">গাইড</a> ›', out)

    def test_sitemap_entry_added_once(self):
        sm = self.site / "sitemap.xml"
        sm.write_text('<?xml version="1.0"?><urlset></urlset>', encoding="utf-8")
        hub.add_to_sitemap(self.items)
        hub.add_to_sitemap(self.items)
        self.assertEqual(sm.read_text(encoding="utf-8").count("<loc>https://saveonsub.com/bn/blog</loc>"), 1)


if __name__ == "__main__":
    unittest.main()
