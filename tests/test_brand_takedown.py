"""Brand takedowns 2026-12-14: Grammarly/Canva and the local-payable delist (Hoichoi, Chorki, Bongo,
Foodpanda pro, Spotify, YouTube Premium/Music). Site checks need a built _site."""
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


DELIST = ROOT / "ops" / "BRAND-TAKEDOWN-2026-12-14-LOCAL-PAYABLE.json"
LOCAL = {"hoichoi", "chorki", "bongo-bd", "pandapro", "spotify", "youtube-premium"}
LOCAL_TOOLS = {"hoichoi", "spotify-premium", "youtube-premium"}
LOCAL_ROWS = {"2.1", "2.2", "3.18", "3.19", "4.2", "5.1", "6.1"}


class LocalPayableDelistSource(unittest.TestCase):
    """CEO rule 2026-12-14: subscriptions payable in Bangladesh without an international card are not
    listed. Checks the committed sources, so it runs without a build."""

    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(DELIST.read_text(encoding="utf-8"))

    def test_manifest(self):
        self.assertEqual(set(self.manifest["products"]), LOCAL)
        self.assertEqual(set(self.manifest["directory_tools"]), LOCAL_TOOLS)
        self.assertEqual(self.manifest["approved_by"], "CEO Emon Hossain")
        import brand_takedown as bt
        self.assertTrue(LOCAL <= set(bt.M["products"]))  # every manifest is enforced
        for name in ("Hoichoi", "Chorki", "Bongo BD", "Foodpanda pro", "Spotify Premium", "YouTube Premium",
                     "YouTube Music Premium", "হইচই", "স্পটিফাই"):
            self.assertIsNotNone(bt.BRAND.search(name), name)
        for fact in ("YouTube Premium Lite", "Bongobondhu", "Canvas"):
            self.assertIsNone(bt.BRAND.search(fact), fact)

    def test_no_catalog_pricebook_or_utsho_row(self):
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        self.assertFalse({p["id"] for p in catalog["products"]} & LOCAL)
        book = json.loads((ROOT / "ops" / "PRICING-V2-2026-09-17.json").read_text(encoding="utf-8"))
        self.assertFalse(set(book["approved_products"]) & LOCAL)
        export = json.loads((ROOT / "ops" / "utsho" / "sos-prices.json").read_text(encoding="utf-8"))
        for row in export["prices"]:
            self.assertNotIn(row["ref"], LOCAL_ROWS)
            self.assertFalse({s["product"] for s in row["store"]} & LOCAL, row["ref"])
            self.assertFalse(set(row.get("tools") or []) & LOCAL_TOOLS, row["ref"])

    def test_no_directory_entry(self):
        d = ROOT / "ops" / "utsho" / "directory"
        index = json.loads((d / "index.json").read_text(encoding="utf-8"))
        self.assertFalse({t["slug"] for t in index["tools"]} & LOCAL_TOOLS)
        ent = json.loads((d / "tools" / "entertainment.json").read_text(encoding="utf-8"))
        self.assertFalse({t["slug"] for t in ent["tools"]} & LOCAL_TOOLS)
        for t in ent["tools"]:
            self.assertFalse(set(t.get("alternatives") or []) & LOCAL_TOOLS, t["slug"])
        cat = next(c for c in index["categories"] if c["key"] == "entertainment")
        self.assertEqual(cat["count"], len(ent["tools"]))

    def test_no_committed_page_or_listing(self):
        for pid in LOCAL:
            for rel in (f"p/{pid}.html", f"bn/p/{pid}.html", f"assets/social/{pid}.png"):
                self.assertFalse((ROOT / rel).exists(), rel)
        self.assertFalse((ROOT / "blog" / "netflix-spotify-youtube-premium-price-bd.html").exists())
        for rel in ("sitemap.xml", "llms.txt"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            for pid in LOCAL:
                self.assertNotIn(f"saveonsub.com/p/{pid}.html", text, rel)
                self.assertNotIn(f"saveonsub.com/bn/p/{pid}.html", text, rel)
        for rel in ("quiz.html", "bn/quiz.html", "checkout.html", "bn/checkout.html"):
            self.assertNotRegex((ROOT / rel).read_text(encoding="utf-8"), r"['\"](?:spotify|youtube-premium)['\"]", rel)

    def test_old_urls_redirect(self):
        rules = (ROOT / "_redirects").read_text(encoding="utf-8").splitlines()
        for pid in LOCAL:
            for a, b in ((f"/p/{pid}", "/all"), (f"/bn/p/{pid}", "/bn/all")):
                self.assertIn(f"{a} {b} 301", rules)
                self.assertIn(f"{a}.html {b} 301", rules)
            self.assertLess(rules.index(f"/p/{pid} /all 301"), rules.index("/p/aips-* /all 301"))
        guide = "/blog/netflix-spotify-youtube-premium-price-bd"
        self.assertIn(f"{guide} /p/netflix 301", rules)
        self.assertIn(f"{guide}.html /p/netflix 301", rules)


@unittest.skipUnless((SITE / "assets" / "catalog.js").exists(), "run python build_site.py first")
class LocalPayableDelistSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import brand_takedown as bt
        cls.bt = bt
        cls.local = re.compile(json.loads(DELIST.read_text(encoding="utf-8"))["brand_pattern"], re.I)

    def test_pages_are_gone(self):
        for pid in LOCAL:
            for rel in (f"p/{pid}.html", f"bn/p/{pid}.html"):
                self.assertFalse((SITE / rel).exists(), rel)
        self.assertFalse((SITE / "blog" / "netflix-spotify-youtube-premium-price-bd.html").exists())
        self.assertTrue((SITE / "p" / "netflix.html").exists())

    def test_browser_catalog_search_and_quiz(self):
        js = (SITE / "assets" / "catalog.js").read_text(encoding="utf-8")
        cat = json.loads(re.search(r"const CATALOG = (\{.*?\});\s*$", js, re.S | re.M).group(1))
        self.assertFalse({p["id"] for p in cat["products"]} & LOCAL)
        self.assertIsNone(self.local.search(js))
        for rel in ("assets/search.js", "quiz.html", "bn/quiz.html", "checkout.html", "bn/checkout.html"):
            self.assertIsNone(self.local.search((SITE / rel).read_text(encoding="utf-8")), rel)

    def test_sitemap_llms_and_listings(self):
        for rel in ("sitemap.xml", "llms.txt", "sitemap.html", "all.html", "bn/all.html", "index.html", "bn.html",
                    "c/entertainment.html", "bn/c/entertainment.html", "prices.html", "bn/prices.html",
                    "blog/index.html", "faq.html", "p/netflix.html", "p/prime-video.html", "p/tinder-plus.html"):
            text = (SITE / rel).read_text(encoding="utf-8")
            self.assertIsNone(self.local.search(text), rel)
            for pid in LOCAL:
                self.assertNotRegex(text, rf'(?:/|")p/{re.escape(pid)}(?:\.html)?"', rel)

    def test_directory_has_no_entry_or_price(self):
        data = json.loads((SITE / "ai-tools" / "data" / "prices.json").read_text(encoding="utf-8"))
        self.assertFalse({r["ref"] for r in data["prices"]} & LOCAL_ROWS)
        ent = json.loads((SITE / "ai-tools" / "data" / "c" / "entertainment.json").read_text(encoding="utf-8"))
        self.assertFalse({t["slug"] for t in ent["tools"]} & LOCAL_TOOLS)
        self.assertIn("netflix", {t["slug"] for t in ent["tools"]})


if __name__ == "__main__":
    unittest.main()
