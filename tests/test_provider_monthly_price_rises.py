"""A plan sold for one month must carry the provider's month-to-month list price.

On 2026-12-30 several rows still carried an old provider price, or the per-month
figure of a yearly plan. The provider directory in this repository already held the
right monthly figure for some of them, so the two are now compared on every build.
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pricebook import load_policy  # noqa: E402

EXPORT = json.loads((ROOT / "ops" / "utsho" / "sos-prices.json").read_text(encoding="utf-8"))
TOOLS = ROOT / "ops" / "utsho" / "directory" / "tools"

# No longer sold at a fixed price: (product, plan id, UTSHO row). Read on the provider's own
# pages on 2026-12-30; "VEED Pro" from the directory entry checked on 2026-12-04.
WITHDRAWN = [
    ("frase", "starter-personal-1-month", "10.16"),
    ("frase", "professional-personal-1-month", "90.33"),
    ("frase", "scale-personal-1-month", "90.34"),
    ("lindy", "team-team-seat-1-month", "10.1"),
    ("zapier", "team-team-seat-1-month", "90.97"),
    ("sudowrite", "max-personal-1-month", "90.89"),
    ("argil", "pro-personal-1-month", "11.9"),
    ("veed", "pro-personal-1-month", "90.93"),
    ("invideo", "basic-personal-1-month", None),
    ("invideo", "pro-personal-1-month", "4.16"),
    ("invideo", "ultra-personal-1-month", "5.13"),
    ("luma", "lite-personal-1-month", "90.51"),
    ("rytr", "lite-personal-1-month", "11.16"),
    ("clickup", "clickup-unlimited-personal-1-month", "90.17"),
]

# UTSHO row: (provider's month-to-month USD list price, SaveOnSub taka price)
REPRICED = {
    "2.17": (39, 6190), "4.15": (20, 3440), "8.9": (29.99, 4890), "11.2": (16.99, 2990),
    "90.4": (54, 8390), "90.55": (18.82, 3240), "90.56": (34.12, 5490),
    "90.85": (29.99, 4890), "90.86": (35.99, 5740), "90.90": (59, 9090),
}


def directory():
    found = {}

    def walk(node):
        if isinstance(node, dict):
            if "slug" in node and "plans" in node:
                found[node["slug"]] = node
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for path in sorted(TOOLS.glob("*.json")):
        walk(json.loads(path.read_text(encoding="utf-8")))
    return found


def words(text):
    return re.sub(r"\(.*?\)", "", text).split(",")[0].strip().lower()


def below_directory(rows, tools):
    """Month rows whose provider price is under every directory price of the same plan."""
    low = []
    for row in rows:
        if row["period"] != "month" or not row["officialUsd"]:
            continue
        for slug in row["tools"]:
            same = [p["usd"] for p in tools.get(slug, {}).get("plans", [])
                    if p["period"] == "month" and p["usd"] and words(row["product"]).endswith(" " + words(p["name"]))]
            if same and row["officialUsd"] < min(same):
                low.append(row["ref"])
    return low


class MonthlyProviderPrice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {r["ref"]: r for r in EXPORT["prices"]}
        cls.tools = directory()
        cls.book = load_policy(ROOT / "ops" / "PRICING-V2-2026-09-17.json")["approved_products"]

    def test_no_month_row_is_below_the_directory_price(self):
        self.assertEqual(below_directory(EXPORT["prices"], self.tools), [])

    def test_the_comparison_catches_a_yearly_figure(self):
        stale = dict(self.rows["90.4"], officialUsd=45)
        self.assertEqual(below_directory([stale], self.tools), ["90.4"])

    def test_withdrawn_plans_are_not_sold(self):
        for product, plan_id, ref in WITHDRAWN:
            with self.subTest(product=product, plan=plan_id):
                self.assertNotIn(plan_id, [p["plan_id"] for p in self.book[product]["plans"]])
                if ref:
                    self.assertNotIn(ref, self.rows)

    def test_products_left_without_a_price_ask_on_whatsapp(self):
        for product in ("frase", "lindy", "zapier", "argil"):
            self.assertEqual(self.book[product]["plans"], [])
            self.assertEqual(self.book[product]["mode"], "inquiry")

    def test_new_prices(self):
        for ref, (usd, bdt) in REPRICED.items():
            with self.subTest(ref=ref):
                self.assertEqual((self.rows[ref]["officialUsd"], self.rows[ref]["bdt"]), (usd, bdt))

    def test_directory_links_only_existing_rows(self):
        for slug, tool in self.tools.items():
            for ref in tool.get("sos") or []:
                self.assertIn(ref, self.rows, slug)


if __name__ == "__main__":
    unittest.main()
