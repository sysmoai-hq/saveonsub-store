"""Brand takedown 2026-12-14: no Grammarly or Canva page, link, price or offer (needs a built _site)."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"
sys.path.insert(0, str(ROOT))


@unittest.skipUnless((SITE / "assets" / "catalog.js").exists(), "run python build_site.py first")
class BrandTakedown(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import brand_takedown as bt
        cls.bt = bt
        cls.manifest = json.loads((ROOT / "ops" / "BRAND-TAKEDOWN-2026-12-14.json").read_text(encoding="utf-8"))

    def test_manifest(self):
        self.assertEqual(set(self.manifest["products"]), {"grammarly", "canva-pro", "bundle-starter"})
        self.assertEqual(self.manifest["approved_by"], "CEO Emon Hossain")

    def test_pages_are_gone(self):
        for pid in self.manifest["products"]:
            for rel in (f"p/{pid}.html", f"bn/p/{pid}.html", f"modes/{pid}.html"):
                self.assertFalse((SITE / rel).exists(), rel)
        for slug in self.manifest["guides"]:
            self.assertFalse((SITE / "blog" / f"{slug}.html").exists(), slug)

    def test_old_urls_redirect(self):
        rules = (SITE / "_redirects").read_text(encoding="utf-8").splitlines()
        for path in ("/p/grammarly", "/p/canva-pro", "/p/bundle-starter", "/modes/bundle-starter",
                     "/blog/canva-free-naki-pro-bangladesh-bangla-guide"):
            self.assertIn(f"{path} /all 301", rules)
            self.assertIn(f"{path}.html /all 301", rules)
        for pid in ("grammarly", "canva-pro", "bundle-starter"):
            self.assertIn(f"/bn/p/{pid} /bn/all 301", rules)
        # static rules must come before the splat rules
        self.assertLess(rules.index("/p/grammarly /all 301"), rules.index("/p/aips-* /all 301"))

    def test_browser_catalog_has_no_brand(self):
        js = (SITE / "assets" / "catalog.js").read_text(encoding="utf-8")
        cat = json.loads(re.search(r"const CATALOG = (\{.*?\});\s*$", js, re.S | re.M).group(1))
        ids = {p["id"] for p in cat["products"]}
        self.assertFalse(ids & set(self.manifest["products"]))
        self.assertIn("chatgpt-plus", ids)
        self.assertIsNone(self.bt.BRAND.search(js))

    def test_sitemap_and_llms(self):
        sm = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        llms = (SITE / "llms.txt").read_text(encoding="utf-8")
        for text in (sm, llms):
            self.assertIsNone(self.bt.BRAND.search(text))
            for pid in self.manifest["products"]:
                self.assertNotIn(f"saveonsub.com/p/{pid}", text)
        self.assertIn("https://saveonsub.com/p/chatgpt-plus", sm)

    def test_directory_keeps_facts_without_offer(self):
        prices = (SITE / "ai-tools" / "prices.html").read_text(encoding="utf-8")
        self.assertIsNone(self.bt.BRAND.search(prices))
        data = json.loads((SITE / "ai-tools" / "data" / "prices.json").read_text(encoding="utf-8"))
        self.assertFalse({r["ref"] for r in data["prices"]} & {"1.17", "1.20", "3.4"})
        design = json.loads((SITE / "ai-tools" / "data" / "c" / "design.json").read_text(encoding="utf-8"))
        canva = next(t for t in design["tools"] if t["slug"] == "canva")
        self.assertEqual(canva["sos"], [])

    def test_whole_site_check_passes(self):
        self.assertEqual(self.bt.check(SITE), [])


if __name__ == "__main__":
    unittest.main()
