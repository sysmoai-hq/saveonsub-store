"""The plan table says what a plan is for, and Netflix's row says what Netflix lists in Bangladesh."""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import conversion_upgrade as cu  # noqa: E402

FACTS = json.loads((ROOT / "ops" / "ENTERTAINMENT-COHORT-FACTS-2026-09-09.json").read_text(encoding="utf-8"))["netflix"]
NETFLIX = {"id": "netflix", "name": "Netflix", "category": "Entertainment"}
PRICES = {"Mobile": 11, "Basic": 22, "Standard": 33, "Premium": 44}


def plan(label, bdt=11, kind="personal"):
    return {"label": label, "bdt": bdt, "type": kind, "billing_unit": "month"}


def rows(html_text):
    return [re.sub(r"<[^>]+>", "|", r) for r in re.findall(r"<tr>(<td.*?)</tr>", html_text, re.S)]


class NetflixTable(unittest.TestCase):
    plans = [plan(f"{name} — Personal", bdt) for name, bdt in PRICES.items()]

    def test_each_price_stands_beside_its_own_quality_and_screens(self):
        got = rows(cu.compare_table(NETFLIX, self.plans, False))
        self.assertEqual(len(got), 4)
        for row, name in zip(got, PRICES):
            self.assertIn(f"{name} — Personal", row)
            self.assertIn(f"৳{PRICES[name]} / month", row)
            self.assertIn(FACTS["plans"][name]["quality"], row)
            self.assertIn(FACTS["plans"][name]["devices"].split(",")[0], row)
        self.assertIn("phone, tablet", got[0])
        self.assertNotIn("TV", got[0])

    def test_bangla_table_has_the_same_facts(self):
        t = cu.compare_table(NETFLIX, self.plans, True)
        got = rows(t)
        self.assertIn("একসঙ্গে ১টি স্ক্রিন: ফোন, ট্যাবলেট", got[0])
        self.assertIn("একসঙ্গে ৪টি স্ক্রিন: ফোন, ট্যাবলেট, ল্যাপটপ, টিভি", got[3])
        self.assertNotIn("phone", t)

    def test_source_and_read_date_are_shown(self):
        y, _, d = FACTS["verified_on"].split("-")
        t = cu.compare_table(NETFLIX, self.plans, False)
        self.assertIn(FACTS["official_source"], t)
        self.assertRegex(t, rf"read on {int(d)} [A-Z][a-z]{{2}} {y}")

    def test_a_plan_netflix_does_not_list_stops_the_build(self):
        with self.assertRaises(SystemExit):
            cu.compare_table(NETFLIX, [*self.plans, plan("Family — Personal", 55)], False)


class GoodFor(unittest.TestCase):
    def test_private_chats_only_on_assistants(self):
        for category in ("AI Voice & Music", "AI Video", "VPN & Security", "Entertainment", "Workspace & Productivity"):
            p = {"id": "demo", "name": "Demo", "category": category}
            for bn, words in ((False, "private chats"), (True, "চ্যাট")):
                self.assertNotIn(words, cu.compare_table(p, [plan("A"), plan("B", 22)], bn), category)
        p = {"id": "demo", "name": "Demo", "category": "AI Assistants"}
        self.assertIn("private chats", cu.compare_table(p, [plan("A"), plan("B", 22)], False))

    def test_other_access_types_keep_their_text(self):
        for kind in ("shared", "team", "official", "bundle"):
            self.assertEqual(cu.good_for(kind, "AI Video"), cu.GOOD_FOR[kind])


class NetflixCopy(unittest.TestCase):
    """The page described plans sold in other countries (an ad-supported tier)."""

    def test_copy_names_only_the_bangladesh_plans(self):
        copy = json.loads((ROOT / "ops" / "seo" / "PRODUCT-COPY-2026-11-01.json").read_text(encoding="utf-8"))
        text = json.dumps(copy, ensure_ascii=False)
        en, bn = re.search(r'"netflix": \[(".*?"), (".*?")\]', text).groups()
        for t in (en, bn):
            self.assertNotIn("with ads and", t)
            self.assertNotIn("Standard with ads", t)
            for name, fact in FACTS["plans"].items():
                self.assertIn(name, t)
                self.assertIn(fact["quality"].split()[0], t)

    def test_plan_differences_are_answered_first(self):
        faq = json.loads((ROOT / "ops" / "seo" / "PRODUCT-FAQ-2026-11-01.json").read_text(encoding="utf-8"))
        q, a, bq, ba = faq["products"]["netflix"][0]
        self.assertEqual(q, "What does each Netflix plan give in Bangladesh?")
        for fact in FACTS["plans"].values():
            if fact["quality"] != "480p":
                self.assertIn(fact["quality"].split()[0], a)
                self.assertIn(fact["quality"].split()[0], ba)
        self.assertNotIn("৳", a + ba)


if __name__ == "__main__":
    unittest.main()
