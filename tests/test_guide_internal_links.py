"""Tests for guide_internal_links.py: product pages link guides in their own language."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import guide_internal_links as gl  # noqa: E402


def guide(lang: str, h1: str) -> str:
    return f'<!DOCTYPE html><html lang="{lang}"><head></head><body><main><h1>{h1}</h1><p>x</p></main></body></html>'


def product(lang: str, extra: str = "") -> str:
    return (f'<!DOCTYPE html><html lang="{lang}"><head></head><body><main><div class="wrap">'
            f'<h1>P</h1>{extra}</div></main></body></html>')


class GuideLinks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.site = Path(self.tmp.name)
        for d in ("blog", "p", "bn/p"):
            (self.site / d).mkdir(parents=True)
        w = lambda rel, t: (self.site / rel).write_text(t, encoding="utf-8")  # noqa: E731
        w("blog/index.html", guide("en", "Guides"))
        w("blog/chatgpt-plus-price-in-bangladesh.html", guide("en", "ChatGPT Plus price in Bangladesh"))
        w("blog/how-to-pay-for-ai-tools-with-bkash.html", guide("en", "How to pay with bKash"))
        w("blog/chatgpt-free-go-plus-konta-niben-bangla.html", guide("bn", "ChatGPT Free, Go নাকি Plus"))
        w("blog/ai-subscription-kenar-age-7ti-proshno.html", guide("bn", "কেনার আগে ৭টি প্রশ্ন"))
        # EN product page that only links a Bangla guide (the old state on live)
        w("p/chatgpt-plus.html", product("en", '<a href="../blog/chatgpt-free-go-plus-konta-niben-bangla">বাংলা</a>'))
        # BN product page that only links an English guide
        w("bn/p/chatgpt-plus.html", product("bn", '<a href="../../blog/chatgpt-plus-price-in-bangladesh">EN</a>'))
        # EN product page that already links its EN guide: left alone
        w("p/chatgpt-go.html", product("en", '<a href="../blog/chatgpt-plus-price-in-bangladesh">guide</a>'))
        self._site = gl.SITE
        gl.SITE = self.site

    def tearDown(self):
        gl.SITE = self._site
        self.tmp.cleanup()

    def read(self, rel: str) -> str:
        return (self.site / rel).read_text(encoding="utf-8")

    def test_languages_from_html_lang(self):
        langs = gl.languages()
        self.assertEqual(langs["chatgpt-plus-price-in-bangladesh"], "en")
        self.assertEqual(langs["chatgpt-free-go-plus-konta-niben-bangla"], "bn")

    def test_en_product_gets_own_language_guide(self):
        gl.run()
        block = gl.BLOCK.search(self.read("p/chatgpt-plus.html")).group(0)
        self.assertIn('href="/blog/chatgpt-plus-price-in-bangladesh"', block)
        self.assertNotIn("konta-niben", block)
        self.assertIn("Related guides", block)

    def test_bn_product_gets_bangla_guide(self):
        gl.run()
        block = gl.BLOCK.search(self.read("bn/p/chatgpt-plus.html")).group(0)
        self.assertIn('href="/blog/chatgpt-free-go-plus-konta-niben-bangla"', block)
        self.assertNotIn("chatgpt-plus-price-in-bangladesh", block)
        self.assertIn("আরও গাইড", block)

    def test_page_with_own_language_guide_untouched(self):
        before = self.read("p/chatgpt-go.html")
        gl.run()
        self.assertEqual(self.read("p/chatgpt-go.html"), before)

    def test_cross_language_guide_link_marked(self):
        gl.run()
        block = gl.BLOCK.search(self.read("blog/chatgpt-plus-price-in-bangladesh.html")).group(0)
        self.assertIn('href="/blog/how-to-pay-for-ai-tools-with-bkash">', block)
        self.assertIn('lang="bn"', block)  # filled with a Bangla guide, marked as Bangla

    def test_same_topic_guide_beats_generic_same_language_guide(self):
        gl.run()
        block = gl.BLOCK.search(self.read("blog/chatgpt-free-go-plus-konta-niben-bangla.html")).group(0)
        topic = block.find('href="/blog/chatgpt-plus-price-in-bangladesh" lang="en"')
        generic = block.find('href="/blog/ai-subscription-kenar-age-7ti-proshno"')
        self.assertNotEqual(topic, -1)
        self.assertTrue(generic == -1 or topic < generic, block)

    def test_run_is_idempotent(self):
        gl.run()
        first = self.read("p/chatgpt-plus.html")
        gl.run()
        self.assertEqual(self.read("p/chatgpt-plus.html"), first)


if __name__ == "__main__":
    unittest.main()
