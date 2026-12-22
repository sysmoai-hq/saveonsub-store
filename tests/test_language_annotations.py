"""og:locale from the page's own language, and lang="bn" on Bangla links in English pages."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import language_annotations as la  # noqa: E402

SITE = ROOT / "_site"


def page(lang: str, head: str = '<meta property="og:title" content="T">', body: str = "") -> str:
    return f'<!doctype html><html lang="{lang}"><head><title>T</title>{head}</head><body>{body}</body></html>'


class OgLocale(unittest.TestCase):
    def test_added_from_html_lang(self):
        self.assertIn('<meta property="og:locale" content="en_BD">', la.annotate(page("en")))
        self.assertIn('<meta property="og:locale" content="bn_BD">', la.annotate(page("bn")))

    def test_existing_tag_is_left_alone(self):
        html = page("en", '<meta property="og:title" content="T"><meta property="og:locale" content="en_BD">')
        self.assertEqual(la.annotate(html), html)

    def test_page_without_open_graph_is_left_alone(self):
        html = page("en", "")
        self.assertEqual(la.annotate(html), html)
        self.assertEqual(la.problems(html), [])

    def test_unknown_language_is_left_alone(self):
        html = page("fr")
        self.assertEqual(la.annotate(html), html)

    def test_idempotent_and_clean(self):
        once = la.annotate(page("bn"))
        self.assertEqual(la.annotate(once), once)
        self.assertEqual(once.count('property="og:locale"'), 1)
        self.assertEqual(la.problems(once), [])

    def test_existing_tag_in_another_form_is_seen(self):
        for tag in ("<meta content='en_BD' property='og:locale'>", '<meta content="en_BD" property="og:locale" />'):
            html = page("en", '<meta property="og:title" content="T">' + tag)
            self.assertEqual(la.annotate(html), html)
            self.assertEqual(la.problems(html), [])

    def test_gt_inside_og_title_content_is_safe(self):
        out = la.annotate(page("en", '<meta property="og:title" content="A > B"><meta name="x" content="y">'))
        self.assertIn('<meta property="og:title" content="A > B">\n<meta property="og:locale" content="en_BD">', out)

    def test_two_tags_are_reported(self):
        tag = '<meta property="og:locale" content="en_BD">'
        self.assertTrue(la.problems(page("en", '<meta property="og:title" content="T">' + tag + tag)))

    def test_wrong_locale_is_reported(self):
        html = page("bn", '<meta property="og:title" content="T"><meta property="og:locale" content="en_BD">')
        self.assertTrue(la.problems(html))


class BanglaLinks(unittest.TestCase):
    def test_bangla_link_on_english_page_gets_lang(self):
        out = la.annotate(page("en", body='<a href="/bn" class="x">বাংলা</a>'))
        self.assertIn('<a href="/bn" class="x" lang="bn">বাংলা</a>', out)
        self.assertEqual(la.problems(out), [])

    def test_inner_markup_is_kept(self):
        out = la.annotate(page("en", body='<a href="/bn/p/x"><b>দাম</b> দেখুন</a>'))
        self.assertIn('<a href="/bn/p/x" lang="bn"><b>দাম</b> দেখুন</a>', out)

    def test_english_and_mixed_links_are_untouched(self):
        body = '<a href="/all">All plans</a><a href="/bn">বাংলা version</a><a href="/c/x">🤖 AI</a>'
        html = page("en", body=body)
        self.assertNotIn('lang="bn"', la.annotate(html))

    def test_existing_lang_is_kept(self):
        body = '<a href="/bn" lang="bn-BD">বাংলা</a>'
        self.assertIn(body, la.annotate(page("en", body=body)))

    def test_price_or_digits_alone_are_not_bangla_text(self):
        html = page("en", body='<a href="/p/x">৳1,690</a><a href="/p/y">১২৩</a>')
        self.assertEqual(la.mark_bangla_links(html), html)
        self.assertEqual(la.problems(la.add_og_locale(html)), [])

    def test_entities_do_not_hide_a_bangla_link(self):
        out = la.annotate(page("en", body='<a href="/bn/blog/x">বাংলা গাইড &rarr;</a>'))
        self.assertIn('<a href="/bn/blog/x" lang="bn">', out)

    def test_script_and_style_blocks_are_never_rewritten(self):
        js = '<script>el.innerHTML="<a href=\\"/bn\\">বাংলা</a>";</script><style>a{}</style>'
        html = page("en", body=js)
        self.assertEqual(la.mark_bangla_links(html), html)
        self.assertEqual(la.problems(la.add_og_locale(html)), [])

    def test_gt_inside_an_attribute_is_safe(self):
        out = la.annotate(page("en", body='<a href="/bn" title="a > b">বাংলা</a>'))
        self.assertIn('<a href="/bn" title="a > b" lang="bn">বাংলা</a>', out)

    def test_single_quoted_lang_is_seen(self):
        html = page("en", body="<a href='/bn' lang='bn'>বাংলা</a>")
        self.assertEqual(la.mark_bangla_links(html), html)

    def test_data_lang_is_not_a_lang_attribute(self):
        out = la.annotate(page("en", body='<a href="/bn" data-lang="x">বাংলা</a>'))
        self.assertIn('data-lang="x" lang="bn">', out)

    def test_bangla_pages_are_untouched(self):
        html = page("bn", '<meta property="og:title" content="T"><meta property="og:locale" content="bn_BD">',
                    '<a href="/bn/all">সব প্ল্যান</a>')
        self.assertEqual(la.mark_bangla_links(html), html)


@unittest.skipUnless((SITE / "index.html").exists(), "run python build_site.py first")
class Staged(unittest.TestCase):
    def test_staged_site_is_clean(self):
        bad = []
        for path in la.pages(SITE):
            bad += [f"{path.relative_to(SITE).as_posix()}: {p}"
                    for p in la.problems(path.read_text(encoding="utf-8", errors="replace"))]
        self.assertEqual(bad, [])

    def test_home_pages(self):
        self.assertIn('property="og:locale" content="en_BD"', (SITE / "index.html").read_text(encoding="utf-8"))
        self.assertIn('property="og:locale" content="bn_BD"', (SITE / "bn.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
