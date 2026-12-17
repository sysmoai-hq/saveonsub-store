"""Tests for hreflang_integrity.py (alternates must point at indexable, self-canonical pages)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import hreflang_integrity as hi  # noqa: E402

B = "https://saveonsub.com"


def page(canonical: str, alts: dict[str, str], noindex: bool = False) -> str:
    head = f'<link rel="canonical" href="{canonical}">\n'
    head += "".join(f'<link rel="alternate" hreflang="{k}" href="{v}">\n' for k, v in alts.items())
    if noindex:
        head += '<meta name="robots" content="noindex,follow">\n'
    return f"<!DOCTYPE html><html><head>\n{head}</head><body><h1>x</h1></body></html>"


class HreflangIntegrity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.site = Path(self.tmp.name)
        (self.site / "bn").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel: str, text: str) -> None:
        (self.site / rel).write_text(text, encoding="utf-8")

    def test_drops_alternate_to_noindex_page(self):
        self.write("warranty.html", page(f"{B}/warranty", {"en-bd": f"{B}/warranty", "bn-bd": f"{B}/bn/warranty",
                                                            "x-default": f"{B}/warranty"}))
        self.write("bn/warranty.html", page(f"{B}/bn/warranty", {"bn-bd": f"{B}/bn/warranty"}, noindex=True))
        changed, problems = hi.run(self.site, check=False)
        out = (self.site / "warranty.html").read_text(encoding="utf-8")
        self.assertEqual(changed, 1)
        self.assertNotIn('hreflang="bn-bd"', out)
        self.assertIn(f'hreflang="en-bd" href="{B}/warranty"', out)
        self.assertIn('hreflang="x-default"', out)
        self.assertEqual(hi.run(self.site, check=True)[1], [])

    def test_drops_alternate_to_page_canonicalised_elsewhere(self):
        self.write("all.html", page(f"{B}/all", {"en-bd": f"{B}/all", "bn-bd": f"{B}/bn/all"}))
        self.write("bn/all.html", page(f"{B}/all", {"bn-bd": f"{B}/bn/all"}))
        _, problems = hi.run(self.site, check=True)
        self.assertIn("all.html: bn-bd -> https://saveonsub.com/bn/all", problems)

    def test_keeps_valid_pair(self):
        self.write("all.html", page(f"{B}/all", {"en-bd": f"{B}/all", "bn-bd": f"{B}/bn/all"}))
        self.write("bn/all.html", page(f"{B}/bn/all", {"en-bd": f"{B}/all", "bn-bd": f"{B}/bn/all"}))
        self.assertEqual(hi.run(self.site, check=True), (0, []))

    def test_drops_alternate_to_missing_page_and_ignores_noindex_source(self):
        self.write("faq.html", page(f"{B}/faq", {"en-bd": f"{B}/faq", "bn-bd": f"{B}/bn/faq"}))
        self.write("track.html", page(f"{B}/track", {"bn-bd": f"{B}/bn/track"}, noindex=True))
        _, problems = hi.run(self.site, check=True)
        self.assertEqual(problems, ["faq.html: bn-bd -> https://saveonsub.com/bn/faq"])

    def test_home_urls_resolve(self):
        self.write("index.html", page(f"{B}/", {"en-bd": f"{B}/", "bn-bd": f"{B}/bn"}))
        self.write("bn.html", page(f"{B}/bn", {"en-bd": f"{B}/", "bn-bd": f"{B}/bn"}))
        self.assertEqual(hi.run(self.site, check=True), (0, []))

    def test_attribute_order_and_quotes_do_not_matter(self):
        self.write("warranty.html", "<html><head>"
                   f"<link href='{B}/warranty' rel='canonical'>\n"
                   f'<link hreflang="bn-bd" rel="alternate" href="{B}/bn/warranty">\n'
                   f'<link href="{B}/warranty" hreflang="en-bd" rel="alternate">\n'
                   "</head><body></body></html>")
        self.write("bn/warranty.html", "<html><head>"
                   f'<link rel="canonical" href="{B}/bn/warranty">'
                   "<meta content='noindex' name='robots'></head></html>")
        changed, problems = hi.run(self.site, check=False)
        out = (self.site / "warranty.html").read_text(encoding="utf-8")
        self.assertEqual(changed, 1)
        self.assertNotIn("bn/warranty", out)
        self.assertIn('hreflang="en-bd"', out)


if __name__ == "__main__":
    unittest.main()
