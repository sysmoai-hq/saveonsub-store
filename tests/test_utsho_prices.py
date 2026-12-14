"""UTSHO is the only source of SaveOnSub selling prices (ops/utsho/sos-prices.json)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import hold_content_price_guard as guard  # noqa: E402
from pricebook import load_policy  # noqa: E402

POLICY = ROOT / "ops" / "PRICING-V2-2026-09-17.json"
EXPORT = ROOT / "ops" / "utsho" / "sos-prices.json"
HELD = ROOT / "ops" / "HELD-PLANS-2026-11-14.json"


class UtshoPrices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.export = json.loads(EXPORT.read_text(encoding="utf-8"))
        cls.policy = load_policy(POLICY)
        cls.book = cls.policy["approved_products"]

    def test_export_is_saveonsub_and_has_no_private_field(self):
        self.assertEqual(self.export["business_id"], "sos")
        text = EXPORT.read_text(encoding="utf-8")
        for key in ("our_cost_bdt", "kept_after_payment_fee", "price_to_keep_500", "resale_or_sharing_policy"):
            self.assertNotIn(key, text)

    def test_every_store_row_sells_at_exactly_the_approved_price(self):
        rows = 0
        takedown = {pid for f in (ROOT / "ops").glob("BRAND-TAKEDOWN-*.json")
                    for pid in json.loads(f.read_text(encoding="utf-8"))["products"]}
        for row in self.export["prices"]:
            for spec in row["store"]:
                if spec["product"] in takedown:  # brand takedown 2026-12-14: never sold
                    self.assertEqual(self.book[spec["product"]]["plans"], [], spec["product"])
                    continue
                plans = {p["plan_id"]: p for p in self.book[spec["product"]]["plans"]}
                self.assertIn(spec["plan_id"], plans, f"{row['ref']} not sold on {spec['product']}")
                self.assertEqual(plans[spec["plan_id"]]["bdt"], row["bdt"], row["ref"])
                rows += 1
        self.assertGreater(rows, 0)

    def test_no_sellable_plan_without_a_utsho_price(self):
        for pid, rule in self.book.items():
            for plan in rule.get("plans") or []:
                self.assertIn("utsho_ref", plan, f"{pid}/{plan['plan_id']} has no UTSHO price")

    def test_held_plans_stay_held(self):
        held = json.loads(HELD.read_text(encoding="utf-8"))["held_plans"]
        for pid, ids in held.items():
            sold = {p["plan_id"] for p in self.book[pid].get("plans") or []}
            self.assertFalse(set(ids) & sold, pid)

    def test_removed_listings_are_not_sold(self):
        takedown = {pid for f in (ROOT / "ops").glob("BRAND-TAKEDOWN-*.json")
                    for pid in json.loads(f.read_text(encoding="utf-8"))["products"]}
        for item in self.export["remove_products"]:
            if item["product"] in takedown:  # delisted 2026-12-14: no pricebook entry at all
                self.assertNotIn(item["product"], self.book)
                continue
            rule = self.book[item["product"]]
            self.assertEqual(rule["plans"], [])
            self.assertEqual(rule["mode"], "inquiry")
            self.assertTrue(rule.get("withdrawn"))

    def test_shared_access_row_is_refused(self):
        import shutil
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            ops = Path(d) / "ops"
            (ops / "utsho").mkdir(parents=True)
            shutil.copy(POLICY, ops / POLICY.name)
            shutil.copy(HELD, ops / HELD.name)
            data = json.loads(EXPORT.read_text(encoding="utf-8"))
            row = next(r for r in data["prices"] if r["store"])
            row["store"][0]["access_type"] = "shared"
            (ops / "utsho" / "sos-prices.json").write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(SystemExit):
                load_policy(ops / POLICY.name)

    def test_provider_list_price_comes_from_utsho(self):
        rows = {r["ref"]: r for r in self.export["prices"]}
        for pid, rule in self.book.items():
            if pid.startswith("aips-"):
                continue
            plans = rule.get("plans") or []
            expected = rows[plans[0]["utsho_ref"]]["officialUsd"] if plans else None
            self.assertEqual(rule.get("official_usd"), expected, pid)

    def test_other_business_unit_stays_price_on_request(self):
        for pid, rule in self.book.items():
            if pid.startswith("aips-"):
                self.assertFalse(rule.get("plans"), pid)


class DirectoryPriceGuard(unittest.TestCase):
    def setUp(self):
        self.rows = {r["ref"]: r["bdt"] for r in json.loads(EXPORT.read_text(encoding="utf-8"))["prices"]}
        self.ref, self.bdt = next(iter(self.rows.items()))

    def span(self, amount: int) -> str:
        return f'<p><span class="uts-price" data-utsho-ref="{self.ref}">৳{amount:,}</span> / month</p>'

    def test_approved_directory_price_is_kept(self):
        html = self.span(self.bdt)
        self.assertEqual(guard.residues(html), [])
        self.assertEqual(guard.sanitize(html, unlock=True, book={}), html)

    def test_wrong_directory_price_is_caught(self):
        self.assertTrue(guard.residues(self.span(self.bdt + 10)))


if __name__ == "__main__":
    unittest.main()
