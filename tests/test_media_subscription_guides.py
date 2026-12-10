"""Night SEO batch 2026-12-10: four Bangla buyer guides for streaming/music
subscriptions (needs a built _site). Every price must be the provider's own
BDT figure, dated, with the first-party source linked on the page."""
import json
import re
import unittest
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
BLOG = ROOT / "_site" / "blog"

GUIDES = {
    "youtube-premium-student-family-dam-bangladesh": {
        "sources": ["https://www.youtube.com/premium/student"],
        "facts": ["BDT 279", "BDT 419", "BDT 639", "BDT 169"],
        "products": ["youtube-premium"],
    },
    "spotify-premium-plan-dam-bangladesh": {
        "sources": ["https://www.spotify.com/bd-en/premium/"],
        "facts": ["BDT 219", "BDT 109", "BDT 299", "BDT 379", "৩১ ডিসেম্বর ২০২৬"],
        "products": ["spotify"],
    },
    "youtube-premium-naki-spotify-premium-bangladesh": {
        "sources": ["https://www.youtube.com/premium/student", "https://www.spotify.com/bd-en/premium/"],
        "facts": ["BDT 279", "BDT 219", "BDT 639", "BDT 379"],
        "products": ["youtube-premium", "spotify"],
    },
    "hoichoi-subscription-dam-bangladesh": {
        "sources": ["https://hoichoi.tv/plans"],
        "facts": ["BDT 899", "BDT 1299", "১টি", "৩টি"],
        "products": ["hoichoi"],
    },
}


def page(slug: str) -> Path:
    return BLOG / f"{slug}.html"


@unittest.skipUnless(all(page(s).exists() for s in GUIDES), "run python build_site.py first")
class MediaSubscriptionGuides(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = {s: page(s).read_text(encoding="utf-8") for s in GUIDES}

    def main_text(self, slug):
        main = re.search(r"<main\b.*?</main>", self.html[slug], re.S).group(0)
        return main, re.sub(r"<[^>]+>", " ", main)

    def test_metadata(self):
        for slug, html in self.html.items():
            with self.subTest(slug=slug):
                title = re.search(r"<title>(.*?)</title>", html).group(1)
                self.assertLessEqual(len(title), 60)
                self.assertIn(f'rel="canonical" href="https://saveonsub.com/blog/{slug}"', html)
                self.assertEqual(html.count("<h1"), 1)
                self.assertIn('hreflang="bn-bd"', html)

    def test_faq_schema_matches_visible_text(self):
        for slug, html in self.html.items():
            with self.subTest(slug=slug):
                blocks = [json.loads(b) for b in re.findall(r'application/ld\+json">(.*?)</script>', html, re.S)]
                self.assertEqual([b["@type"] for b in blocks], ["Article", "FAQPage"])
                _, text = self.main_text(slug)
                self.assertEqual(len(blocks[1]["mainEntity"]), 4)
                for q in blocks[1]["mainEntity"]:
                    self.assertIn(q["name"], text)

    def test_facts_are_dated_and_sourced(self):
        for slug, spec in GUIDES.items():
            with self.subTest(slug=slug):
                main, text = self.main_text(slug)
                self.assertIn("১০ ডিসেম্বর ২০২৬", text)
                for url in spec["sources"]:
                    self.assertIn(f'href="{url}"', main)
                for fact in spec["facts"]:
                    self.assertIn(fact, text)

    def test_no_store_price_or_unsafe_claims(self):
        for slug in GUIDES:
            with self.subTest(slug=slug):
                _, text = self.main_text(slug)
                for bad in ("৳", "শেয়ার্ড", "সস্তা", "গ্যারান্টি", "SaveOnSub", "SAVEONSUB", "সবচেয়ে কম"):
                    self.assertNotIn(bad, text)
                self.assertIn("লগইন কারও সঙ্গে ভাগ করবেন না", text)

    def test_cta_is_a_question_not_an_offer(self):
        for slug, html in self.html.items():
            with self.subTest(slug=slug):
                href = re.search(r'data-guide-cta="whatsapp".*?href="([^"]+)"', html, re.S).group(1).replace("&amp;", "&")
                u = urlsplit(href)
                self.assertEqual((u.netloc, u.path), ("wa.me", "/8801305869242"))
                self.assertNotRegex(unquote(parse_qs(u.query)["text"][0]), r"[0-9০-৯]")
                cta = re.search(r'data-guide-cta="whatsapp"><p>(.*?)</p>', html, re.S).group(1)
                self.assertIn("পাসওয়ার্ড", cta)
                self.assertNotRegex(cta, r"[0-9০-৯]|৳|ছাড়|অফার|সস্তা")

    def test_product_pages_link_back(self):
        for slug, spec in GUIDES.items():
            for product in spec["products"]:
                with self.subTest(slug=slug, product=product):
                    p = (ROOT / "_site" / "p" / f"{product}.html").read_text(encoding="utf-8")
                    self.assertIn(f"blog/{slug}", p)

    def test_in_sitemap(self):
        sm = (ROOT / "_site" / "sitemap.xml").read_text(encoding="utf-8")
        for slug in GUIDES:
            self.assertIn(f"https://saveonsub.com/blog/{slug}</loc>", sm)


if __name__ == "__main__":
    unittest.main()
