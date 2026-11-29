"""CEO 29 Nov 2026: ChatGPT Pro is on sale. A page that offers a cart button must not say the sale is paused."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import commercial_truth_v2 as ct  # noqa: E402

PRODUCT = {
    "id": "chatgpt-pro", "name": "ChatGPT Pro", "category": "AI Assistants",
    "official_url": "https://openai.com/chatgpt/pricing/",
    "plans": [{"plan_id": "personal-1-month", "label": "Personal", "bdt": 29900,
               "duration": "1 month", "type": "personal", "billing_unit": "month"}],
    "held_plans": [{"plan_id": "premium-shared-5-6-1-month"}],
}


class ChatGptProSale(unittest.TestCase):
    def test_sale_page_is_not_contradictory(self):
        for bn in (False, True):
            out = ct.product_main(PRODUCT, bn)
            self.assertIn("cartAdd(", out)
            self.assertNotIn("sale is paused", out)

    def test_held_plan_notice_stays(self):
        for bn in (False, True):
            out = ct.product_main(PRODUCT, bn)
            self.assertIn('data-held-plans="1"', out)
            self.assertNotIn("premium-shared-5-6-1-month", out)


if __name__ == "__main__":
    unittest.main()
