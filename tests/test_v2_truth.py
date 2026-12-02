"""v2 preview: protected facts come only from governed data, structured data matches visible text, no forbidden claims."""
import hashlib
import json
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "v2"))
sys.dont_write_bytecode = True
from lib import data, testkit  # noqa: E402

FORBIDDEN = re.compile(r"#1\b|\bnumber one\b|\bbest\b|\bcheapest\b|\bmost trusted\b|\bonly store\b|\bguarantee|\bmoney[- ]back\b|\binstant|\bofficial (?:partner|reseller|distributor|seller)\b"
                       r"|\bauthori[sz]ed\b|\d+\s?%|\bwithin \d+|\b\d+\s?(?:minutes?|hours?|customers|orders|reviews)\b|সেরা|সবচেয়ে সস্তা|গ্যারান্টি|১ নম্বর", re.I)
PRICE_LITERAL = re.compile(r"(?:৳|BDT|Tk\.?|টাকা)\s?[\d০-৯][\d০-৯,]*|[\d০-৯][\d০-৯,]*\s?(?:৳|BDT|taka|টাকা)", re.I)


def plans_section(page: str) -> str:
    m = re.search(r'<h2 id="plans">.*?</section>', page, re.S)
    return m.group(0) if m else ""


class V2Truth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = testkit.pages()
        cls.products = data.load_products()
        cls.policy = data.load_policy()

    def test_product_prices_equal_the_price_authority_in_labels_and_json_ld(self):
        for p in self.products:
            book = {pl["bdt"] for pl in self.policy.get(p["id"], {}).get("plans", [])}
            for rel in (f"p/{p['id']}.html", f"bn/p/{p['id']}.html"):
                page = self.pages[rel]
                with self.subTest(page=rel):
                    self.assertEqual(testkit.prices(plans_section(page)), book)
                    offers = {int(o["price"]) for b in testkit.jsonld(page) if b.get("@type") == "Product" for o in b.get("offers", [])}
                    self.assertEqual(offers, book)
                    live = {int(o["price"]) for b in testkit.jsonld(testkit.governed(rel)) if isinstance(b, dict) and b.get("@type") == "Product" for o in b.get("offers", [])}
                    self.assertEqual(offers, live, "v2 Product offers differ from the governed page")

    def test_access_labels_come_from_the_governed_helper_and_held_plans_are_absent(self):
        for p in self.products:
            rule = self.policy.get(p["id"], {})
            held = {h["plan_id"] for h in rule.get("held_plans", [])}
            for rel, bn in ((f"p/{p['id']}.html", False), (f"bn/p/{p['id']}.html", True)):
                section = plans_section(self.pages[rel])
                shown = set(re.findall(r'data-plan="([^"]+)"', section))
                with self.subTest(page=rel):
                    self.assertEqual(shown, {pl["plan_id"] for pl in rule.get("plans", [])} if not p["ask"] else set())
                    self.assertFalse(shown & held, "a held plan is shown as orderable")
                    for pl in p["plans"]:
                        self.assertIn(data.truth.access_label(pl, bn), testkit.text(section))

    def test_price_on_request_products_show_no_price(self):
        asks = [p for p in self.products if p["ask"]]
        self.assertTrue(asks)
        for p in asks:
            for rel in (f"p/{p['id']}.html", f"bn/p/{p['id']}.html"):
                self.assertEqual(testkit.prices(plans_section(self.pages[rel])), set(), rel)

    def test_listing_cards_only_show_prices_that_exist_for_that_product(self):
        book = {p["id"]: {pl["bdt"] for pl in p["plans"]} for p in self.products}
        for rel in ("index.html", "bn.html", "all.html", "bn/all.html", "c/ai-assistants.html", "bn/c/entertainment.html"):
            for card in re.findall(r'<article class="label.*?</article>', self.pages[rel], re.S):
                pid = re.search(r'href="[^"]*/p/([a-z0-9-]+)"', card)
                if pid:
                    self.assertTrue(testkit.prices(card) <= book[pid.group(1)], f"{rel}: {pid.group(1)}")

    def test_whatsapp_order_prefill_equals_the_governed_prefill(self):
        checked = 0
        for p in self.products:
            for rel in (f"p/{p['id']}.html", f"bn/p/{p['id']}.html"):
                gov = re.search(r'class="buybar".*?<a class="btn btn-primary" href="([^"]+)"', testkit.governed(rel), re.S)
                mine = re.search(r'<div class="actionbar">.*?<a class="btn btn--accent" href="([^"]+)"', self.pages[rel], re.S)
                if gov and "text=" in gov.group(1):
                    self.assertEqual(unquote(mine.group(1).replace("&amp;", "&")), unquote(gov.group(1).replace("&amp;", "&")), rel)
                    checked += 1
        self.assertGreaterEqual(checked, 80)

    def test_json_ld_matches_visible_text(self):
        for rel, page in self.pages.items():
            visible = testkit.text(re.search(r"<main.*</main>", page, re.S).group(0))
            for block in testkit.jsonld(page):
                if block.get("@type") == "FAQPage":
                    for q in block["mainEntity"]:
                        self.assertIn(q["name"], visible, f"{rel}: FAQ question in JSON-LD is not visible")
                if block.get("@type") == "BreadcrumbList":
                    for item in block["itemListElement"]:
                        self.assertIn(item["name"], testkit.text(page), f"{rel}: breadcrumb name not visible")

    def test_no_price_literal_or_forbidden_claim_in_v2_source(self):
        files = [p for p in (ROOT / "v2").rglob("*") if p.is_file() and "_site" not in p.parts and p.suffix in {".py", ".html", ".tpl", ".css", ".js", ".json", ".md", ".mjs"}]
        self.assertGreater(len(files), 10)
        for path in files:
            body = path.read_text(encoding="utf-8")
            self.assertIsNone(PRICE_LITERAL.search(body.replace("BDT ___", "")), f"{path.name}: a price literal is typed in v2 source")
        for name in ("en.json", "bn.json"):
            strings = json.loads((ROOT / "v2" / "ops" / "i18n" / name).read_text(encoding="utf-8"))

            def walk(node, key=""):
                if isinstance(node, dict):
                    for k, v in node.items():
                        if k != "_meta":
                            walk(v, f"{key}.{k}")
                else:
                    self.assertIsNone(FORBIDDEN.search(str(node)), f"{name}{key}: forbidden claim wording: {node!r}")
            walk(strings)

    def test_story_character_is_always_labelled_as_illustration(self):
        for rel, page in self.pages.items():
            for fig in re.findall(r'<figure class="illus">.*?</figure>', page, re.S):
                self.assertIn("<figcaption>", fig, f"{rel}: an illustration has no Illustration tag")

    def test_brand_files_are_byte_identical_and_untouched(self):
        pins = json.loads((ROOT / "assets/brand/brand-export.json").read_text(encoding="utf-8"))["files"]
        for path in (testkit.DIST / "assets/brand").iterdir():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, pins[path.name]["sha256"], f"{path.name} differs from the pinned brand export")
        for page in list(self.pages.values())[:40]:
            self.assertIn('data-brand-lock="2026-08-19-approved"', page)

    def test_no_new_third_party_host_and_no_inline_script(self):
        allowed = set()
        for path in testkit.SITE.rglob("*.html"):
            allowed |= set(re.findall(r'href="https?://([^/"]+)', path.read_text(encoding="utf-8", errors="replace")))
        for rel, page in self.pages.items():
            self.assertTrue(set(re.findall(r'href="https?://([^/"]+)', page)) <= allowed | {"saveonsub.com"}, f"{rel}: links to a host the governed site does not link to")
            self.assertEqual(set(re.findall(r'<script[^>]*src="([^"]+)"', page)), {"/assets/v2/v2.js"}, rel)
            self.assertFalse(re.findall(r"<script(?![^>]*(?:src=|application/ld\+json))[^>]*>", page), f"{rel}: inline script")
            self.assertNotRegex(page, r'\son[a-z]+="', f"{rel}: inline event handler")
            self.assertNotRegex(page, r'<[^>]+\sstyle="', f"{rel}: inline style attribute (one hashed style block per page is the only inline style)")
            self.assertEqual(len(re.findall(r"<style>", page)), 1, rel)
            self.assertFalse(re.findall(r'(?:src|href)="https?://(?!saveonsub\.com|wa\.me)[^"]+\.(?:js|css|woff2?)"', page), f"{rel}: third-party asset")


if __name__ == "__main__":
    unittest.main()
