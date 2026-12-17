"""The "subscription in BD" description variant is limited to a named cohort.

Claude Pro's English title cannot fit "Subscription Price in BD" (61 > 60 characters),
so its title says "Bangladesh" and its description carries the "BD" wording instead.
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import product_rich_results as r  # noqa: E402

PLANS = [
    {"label": "Personal (your email)", "bdt": 3390, "duration": "1 month", "type": "personal", "billing_unit": "month"},
    {"label": "Personal 3 months", "bdt": 9990, "duration": "3 months", "type": "personal", "billing_unit": "month"},
]
PAGE = ('<html><head><title>Old</title><meta name="description" content="old">'
        '<meta property="og:image" content="https://saveonsub.com/assets/og.png"></head><body>'
        '<main id="main"><div class="wrap"><h1>X Price in Bangladesh</h1>'
        '<h2 class="mt3">Current public offer</h2><p>cards</p>'
        '<h2 class="mt3">Frequently asked questions</h2><h3>What is X?</h3><p>An assistant.</p>'
        '\n</div></main></body></html>')


def meta_desc(t: str) -> str:
    return re.search(r'<meta name="description" content="([^"]*)"', t).group(1)


def title_of(t: str) -> str:
    return re.search(r"<title>([^<]*)</title>", t).group(1)


def product_ld_desc(t: str) -> str:
    for raw in re.findall(r'<script type="application/ld\+json" data-sos="[^"]+">(.*?)</script>', t, re.S):
        obj = json.loads(raw)
        if obj.get("@type") == "Product":
            return obj["description"]
    raise AssertionError("no Product JSON-LD")


class DescBdVariant(unittest.TestCase):
    def test_cohort_is_small_and_named(self):
        self.assertEqual(r.DESC_BD_COHORT, frozenset({"claude-pro"}))

    def test_claude_pro_english_carries_both_wordings(self):
        t = r.enrich(PAGE, "claude-pro", {"id": "claude-pro", "name": "Claude Pro", "plans": PLANS}, "2026-12-07", False)
        self.assertIn("Price in Bangladesh", title_of(t))
        self.assertNotIn(" BD ", title_of(t))
        d = meta_desc(t)
        self.assertTrue(d.startswith("Claude Pro subscription in BD from ৳3,390"), d)
        self.assertLessEqual(len(d), r.DESC_MAX)
        self.assertEqual(product_ld_desc(t), d)
        self.assertIsNone(r.FORBIDDEN.search(d))

    def test_bangla_page_is_unchanged(self):
        t = r.enrich(PAGE, "claude-pro", {"id": "claude-pro", "name": "Claude Pro", "plans": PLANS}, "2026-12-07", True)
        self.assertNotIn("subscription in BD", meta_desc(t))
        self.assertEqual(meta_desc(t), r.make_desc("Claude Pro", PLANS, True))

    def test_pages_outside_the_cohort_are_unchanged(self):
        for pid, name in (("chatgpt-plus", "ChatGPT Plus"), ("midjourney", "Midjourney"), ("perplexity-pro", "Perplexity Pro")):
            t = r.enrich(PAGE, pid, {"id": pid, "name": name, "plans": PLANS}, "2026-12-07", False)
            self.assertEqual(meta_desc(t), r.make_desc(name, PLANS, False), pid)
            self.assertIn(f"{name} in Bangladesh from", meta_desc(t), pid)

    def test_no_variant_when_the_title_already_says_bd(self):
        # A cohort page whose title does fit the BD form keeps the "in Bangladesh" description.
        one_price = [PLANS[0]]
        short = {"id": "claude-pro", "name": "Claude", "plans": one_price}
        t = r.enrich(PAGE, "claude-pro", short, "2026-12-07", False)
        self.assertIn(" BD ", title_of(t))
        self.assertIn("Claude in Bangladesh from", meta_desc(t))


if __name__ == "__main__":
    unittest.main()
