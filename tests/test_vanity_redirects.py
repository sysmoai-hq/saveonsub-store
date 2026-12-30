"""Vanity redirects reach the clean URL in one hop (_redirects)."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = [line.split() for line in (ROOT / "_redirects").read_text(encoding="utf-8").splitlines()
         if line.strip() and not line.lstrip().startswith("#")]


def first_match(rules):
    """Cloudflare Pages uses the first rule that matches, so keep the first one per source."""
    got = {}
    for rule in rules:
        got.setdefault(rule[0], rule[1:])
    return got


class VanityRedirects(unittest.TestCase):
    def test_vanity_urls_go_straight_to_the_clean_url(self):
        got = first_match(RULES)
        self.assertEqual(got["/home"], ["/", "301"])
        for src in ("/shop", "/products", "/subscriptions.html", "/subscriptions"):
            self.assertEqual(got[src], ["/all", "301"], src)

    def test_addresses_crawlers_ask_for_reach_the_real_page(self):
        got = first_match(RULES)
        for src, dst in (("/refund-policy", "/refund"), ("/sitemap_index.xml", "/sitemap.xml"),
                         ("/sitemaps.xml", "/sitemap.xml"), ("/p/higgsfield-basic", "/p/higgsfield")):
            self.assertEqual(got[src], [dst, "301"], src)

    def test_no_permanent_redirect_targets_a_html_url(self):
        # Cloudflare Pages strips .html with a second redirect, so a .html target is two hops.
        for rule in RULES:
            self.assertGreaterEqual(len(rule), 2, " ".join(rule))
            status = rule[2] if len(rule) > 2 else "302"  # Cloudflare's default
            if status in ("301", "302", "308"):
                self.assertFalse(rule[1].endswith(".html"), " ".join(rule))

    def test_vercel_preview_redirects_say_the_same(self):
        got = {r["source"]: r["destination"] for r in json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))["redirects"]}
        self.assertEqual(got["/home"], "/")
        for src in ("/shop", "/products", "/subscriptions.html", "/subscriptions"):
            self.assertEqual(got[src], "/all", src)

    def test_targets_exist_as_pages(self):
        self.assertTrue((ROOT / "index.html").is_file())
        self.assertTrue((ROOT / "all.html").is_file())

    def test_source_blocks_are_still_404(self):
        blocked = first_match(r for r in RULES if len(r) == 3 and r[2] == "404")
        for src in ("/catalog.json", "/*.py", "/*.sh"):
            self.assertEqual(blocked[src], ["/404.html", "404"], src)


if __name__ == "__main__":
    unittest.main()
