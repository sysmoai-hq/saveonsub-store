"""Plans a provider no longer sells to new customers must not come back from an old export."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pricebook import load_policy  # noqa: E402

EXPORT = json.loads((ROOT / "ops" / "utsho" / "sos-prices.json").read_text(encoding="utf-8"))

# (product, plan id, UTSHO row): read on the provider's own pages on the date in the comment.
RETIRED = [
    # 2026-12-29: lovable.dev/pricing (signed out) and docs.lovable.dev list Free, Pro, Business
    # and Enterprise. Lite ($5) shows only to an account that already has it.
    ("lovable", "lite-personal-1-month", "90.45"),
]


class RetiredPlans(unittest.TestCase):
    def test_not_in_the_price_export(self):
        refs = {r["ref"] for r in EXPORT["prices"]}
        specs = {(s["product"], s["plan_id"]) for r in EXPORT["prices"] for s in r["store"]}
        for product, plan_id, ref in RETIRED:
            self.assertNotIn(ref, refs)
            self.assertNotIn((product, plan_id), specs)

    def test_not_sold_and_other_plans_unchanged(self):
        book = load_policy(ROOT / "ops" / "PRICING-V2-2026-09-17.json")["approved_products"]
        for product, plan_id, _ in RETIRED:
            self.assertNotIn(plan_id, [p["plan_id"] for p in book[product]["plans"]])
        self.assertEqual(
            {p["plan_id"]: p["bdt"] for p in book["lovable"]["plans"]},
            {"pro-100-credits-personal-1-month": 4240, "business-personal-1-month": 8440},
        )

    def test_directory_does_not_link_the_row(self):
        text = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "ops" / "utsho" / "directory").rglob("*.json"))
        for _, _, ref in RETIRED:
            self.assertNotIn(f'"{ref}"', text)


if __name__ == "__main__":
    unittest.main()
