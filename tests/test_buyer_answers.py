"""Priced pages answer the price question with the price; notices and llms.txt match what is on sale."""
from __future__ import annotations

import html
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import product_rich_results as r  # noqa: E402
import product_seo_enrich as s  # noqa: E402

SITE = ROOT / "_site"
GOOGLE = json.loads((ROOT / "ops" / "GOOGLE-AI-COHORT-FACTS-2026-09-04.json").read_text(encoding="utf-8"))
NEW_FAQ = ("chatgpt-pro", "claude-max", "elevenlabs", "google-ai-ultra", "github-copilot", "windsurf")


class OfficialPriceBlock(unittest.TestCase):
    PRODUCT = {"id": "demo", "name": "Demo & Co", "category": "AI Assistants", "official_url": "https://example.com/pricing"}

    def test_heading_is_replaced_in_both_languages(self):
        for bn, old in ((False, "How much is"), (True, "-এর দাম কত?")):
            section = s.section_html(self.PRODUCT, {"demo": self.PRODUCT}, {}, bn)
            self.assertIn(old, section)
            out = r.official_price_block(section, "Demo & Co", bn)
            self.assertNotIn(old, out)
            self.assertIn('href="https://example.com/pricing"', out)
            self.assertEqual(out, r.official_price_block(out, "Demo & Co", bn))


class FaqRows(unittest.TestCase):
    def test_rows_name_no_price(self):
        for pid in NEW_FAQ:
            self.assertGreaterEqual(len(s.FAQS[pid]), 2, pid)
            for row in s.FAQS[pid]:
                for text in row:
                    self.assertNotRegex(text, r"[$৳]|\bUSD\b|\bBDT\b", pid)


@unittest.skipUnless((SITE / "p").exists(), "staged site not built")
class StagedSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.priced = r.priced(r.load_catalog(SITE))

    def pages(self):
        for pid in self.priced:
            for path, bn in ((SITE / "p" / f"{pid}.html", False), (SITE / "bn" / "p" / f"{pid}.html", True)):
                if path.exists():
                    yield path, path.read_text(encoding="utf-8"), pid, bn

    def test_price_question_is_asked_once_and_answered_with_a_price(self):
        seen = 0
        for path, t, pid, bn in self.pages():
            name = re.escape(r.esc(r.clean_name(self.priced[pid]["name"])))
            q = rf"বাংলাদেশে {name}-এর দাম কত\?" if bn else rf"How much is {name} in Bangladesh\?"
            answers = re.findall(rf"<h[23][^>]*>{q}</h[23]>\s*<p>(.*?)</p>", t, re.S)
            self.assertEqual(1, len(answers), path)
            self.assertIn("৳", answers[0], path)
            seen += 1
        self.assertGreater(seen, 100)

    def test_bangla_pages_have_no_english_order_notice(self):
        for path, t, _pid, bn in self.pages():
            if bn:
                self.assertNotIn("This listing is not a credential-sharing offer", t, path)
                self.assertNotIn("ChatGPT Business is a workspace product", t, path)

    def test_held_notice_says_listed_plans_are_open(self):
        for path, t, _pid, bn in self.pages():
            for note in re.findall(r'<div class="notice mt2" data-held-plans="1">(.*?)</div>', t):
                self.assertIn("উপরের প্ল্যানগুলো এখন অর্ডার করা যায়" if bn else "can be ordered now", note, path)

    def test_llms_txt_uses_the_gated_google_date_and_current_access_types(self):
        t = (SITE / "llms.txt").read_text(encoding="utf-8")
        self.assertIn(f"(verified {GOOGLE['verified_on']})", t)
        self.assertNotIn("{google_ai_verified_on}", t)
        sells_shared = any(pl.get("type") == "shared" for p in self.priced.values() for pl in p["plans"])
        self.assertEqual(sells_shared, "Shared account (multiple users)" in html.unescape(t))


if __name__ == "__main__":
    unittest.main()
