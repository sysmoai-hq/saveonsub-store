"""Article dateModified on guides = the date the page prints (guide_article_dates.py)."""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import guide_article_dates as g  # noqa: E402

BLOG = ROOT / "_site" / "blog"
ARTICLE = {"@context": "https://schema.org", "@type": "Article", "headline": "H"}


def page(pill: str, article: dict | None = ARTICLE) -> str:
    ld = f'<script type="application/ld+json">{json.dumps(article)}</script>' if article else ""
    faq = '<script type="application/ld+json">{"@type": "FAQPage"}</script>'
    return f"<head>{ld}{faq}</head><main><span class=\"pill\">{pill}</span><span class=\"pill\">OTHER 2020-01-01</span></main>"


def article_of(html: str) -> dict:
    return g.article_block(html)[1]


class Stamp(unittest.TestCase):
    def test_copies_the_visible_date(self):
        out = g.stamp(page("GUIDE · UPDATED 2026-09-03"))
        self.assertEqual(article_of(out)["dateModified"], "2026-09-03")
        self.assertNotIn("datePublished", article_of(out))
        self.assertEqual(g.problems(out), [])

    def test_a_fact_check_date_is_not_a_modified_date(self):
        for pill in ("PRICE SHEET · RUNWAY VERIFIED 2026-11-20", "PRICE SHEET · VERIFIED 2026-09-09"):
            html = page(pill)
            self.assertEqual(g.stamp(html), html)
            self.assertEqual(g.problems(html), [])

    def test_script_close_stays_escaped(self):
        raw = '{"@type": "Article", "headline": "a <\\/script> b"}'
        html = f'<script type="application/ld+json">{raw}</script><span class="pill">GUIDE · UPDATED 2026-09-03</span>'
        out = g.stamp(html)
        self.assertEqual(out.count("</script>"), 1)
        self.assertEqual(article_of(out)["headline"], "a </script> b")
        self.assertEqual(article_of(out)["dateModified"], "2026-09-03")

    def test_never_invents_a_date(self):
        for pill in ("GUIDE", "GUIDE · UPDATED 2026-13-45", "GUIDE · UPDATED soon"):
            html = page(pill)
            self.assertEqual(g.stamp(html), html)

    def test_existing_date_is_left_alone(self):
        html = page("GUIDE · UPDATED 2026-09-03", dict(ARTICLE, dateModified="2026-08-01"))
        self.assertEqual(g.stamp(html), html)
        self.assertTrue(g.problems(html))  # and the mismatch is reported

    def test_other_blocks_are_untouched(self):
        html = page("GUIDE · UPDATED 2026-09-03")
        out = g.stamp(html)
        self.assertIn('{"@type": "FAQPage"}', out)
        self.assertEqual(g.stamp(out), out)  # idempotent

    def test_page_without_article_is_ignored(self):
        html = page("GUIDE · UPDATED 2026-09-03", None)
        self.assertEqual(g.stamp(html), html)
        self.assertEqual(g.problems(html), [])

    def test_published_after_modified_is_a_problem(self):
        html = page("GUIDE", dict(ARTICLE, datePublished="2026-10-01", dateModified="2026-09-01"))
        self.assertTrue(g.problems(html))


@unittest.skipUnless(BLOG.is_dir(), "run python build_site.py first")
class Staged(unittest.TestCase):
    def test_every_dated_guide_says_the_same_date_in_schema(self):
        seen = 0
        for path in sorted(BLOG.glob("*.html")):
            html = path.read_text(encoding="utf-8")
            self.assertEqual(g.problems(html), [], path.name)
            data = article_of(html)
            if data and g.visible_date(html):
                seen += 1
                self.assertEqual(data["dateModified"][:10], g.visible_date(html), path.name)
                self.assertIn(g.visible_date(html), re.sub(r"<[^>]+>", " ", html))
        self.assertGreaterEqual(seen, 10)


if __name__ == "__main__":
    unittest.main()
