"""v2 preview: the build runs, stays inside v2/, and every page maps one-to-one to its governed live page."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "v2"))
sys.dont_write_bytecode = True
from lib import carry, testkit  # noqa: E402


def snapshot(folder: Path) -> dict:
    return {p.as_posix(): (p.stat().st_size, p.stat().st_mtime_ns) for p in folder.rglob("*") if p.is_file()}


class V2Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = snapshot(testkit.SITE)
        cls.tracked = {n: (ROOT / n).stat().st_mtime_ns for n in ("catalog.json", "assets/catalog.js", "ops/PRICING-V2-2026-09-17.json")}
        testkit._state.clear()
        cls.report = testkit.build()
        cls.pages = testkit.pages()

    def test_build_reports_all_templates_and_no_missing_keys(self):
        self.assertGreaterEqual(self.report["pages_built"], 200)
        self.assertEqual(self.report["missing_keys"], {})
        templates = {p["template"] for p in self.report["pages"]}
        self.assertTrue({"home", "all", "category", "product", "prices", "page", "guide", "search", "notfound", "styleguide"} <= templates)

    def test_build_never_writes_outside_v2(self):
        self.assertEqual(snapshot(testkit.SITE), self.before, "v2 build changed the governed _site/ output")
        for name, mtime in self.tracked.items():
            self.assertEqual((ROOT / name).stat().st_mtime_ns, mtime, f"v2 build touched {name}")
        self.assertFalse(list(ROOT.glob("__pycache__/v2*")))

    def test_live_pipeline_does_not_reference_v2(self):
        for path in ROOT.glob("*.py"):
            self.assertNotRegex(path.read_text(encoding="utf-8", errors="replace"), r"\bv2/|build_v2|v2\.dist", f"{path.name} references the v2 preview")
        self.assertFalse((testkit.SITE / "v2").exists(), "v2 must never be part of _site/")

    def test_governed_staging_would_copy_nothing_from_v2(self):
        """Apply stage_deploy.py's own exclusion lists to every file under v2/: none may be publishable."""
        sys.path.insert(0, str(ROOT))
        import stage_deploy
        leaked = []
        for path in (ROOT / "v2").rglob("*"):
            if not path.is_file():
                continue
            parts = path.relative_to(ROOT).parts
            excluded = (any(part in stage_deploy.EXCLUDE_DIRS for part in parts[:-1]) or path.name in stage_deploy.EXCLUDE_FILES
                        or path.suffix.lower() in stage_deploy.EXCLUDE_EXT)
            if not excluded:
                leaked.append("/".join(parts))
        self.assertEqual(leaked, [], "these v2 files would be staged into the live release")

    def test_every_page_is_noindex_with_lang_and_single_h1(self):
        for rel, page in self.pages.items():
            with self.subTest(page=rel):
                self.assertRegex(page, r'<html lang="[a-zA-Z-]+" dir="ltr"')
                self.assertIn('<meta name="robots" content="noindex,nofollow">', page)
                self.assertEqual(len(re.findall(r"<h1[ >]", page)), 1)
                self.assertNotIn("{{t.", page)
        self.assertEqual((testkit.DIST / "robots.txt").read_text().strip(), "User-agent: *\nDisallow: /")

    def test_canonical_title_description_h1_hreflang_match_the_governed_page(self):
        checked = 0
        for entry in self.report["pages"]:
            rel = entry["file"]
            if not entry["live"] or entry["locale"] == "en-XA":
                continue
            facts = carry.head_facts(testkit.governed(rel))
            page = self.pages[rel]
            with self.subTest(page=rel):
                self.assertEqual(testkit.tag(page, r'<link rel="canonical" href="([^"]+)"'), facts["canonical"])
                self.assertEqual(testkit.tag(page, r"<title>(.*?)</title>"), facts["title"])
                self.assertEqual(testkit.meta(page, "description"), facts["description"])
                self.assertEqual(testkit.text(re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S).group(1)), facts["h1"])
                self.assertEqual(testkit.meta(page, "v2-live-hreflang"), "|".join(f"{k}={v}" for k, v in sorted(facts["hreflang"].items())))
                self.assertEqual(testkit.tag(page, r'<html lang="([^"]+)"'), facts["lang"])
            checked += 1
        self.assertGreaterEqual(checked, 200)

    def test_every_governed_sitemap_url_has_a_preview_page(self):
        urls = re.findall(r"<loc>https://saveonsub\.com([^<]*)</loc>", (testkit.SITE / "sitemap.xml").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(urls), 190)
        skipped = {"/quiz", "/bn/quiz", "/sitemap", "/bn/sitemap"}
        for url in urls:
            if url in skipped:
                continue
            rel = "index.html" if url in ("", "/") else url.strip("/") + ("/index.html" if url.endswith("/") else ".html")
            self.assertIn(rel, self.pages, f"sitemap URL {url} has no v2 preview page")

    def test_page_weight_budgets(self):
        import gzip
        css = gzip.compress((testkit.DIST / "assets/v2/v2.css").read_bytes())
        self.assertLessEqual((testkit.DIST / "assets/v2/v2.js").stat().st_size, 10 * 1024, "v2.js is over 10 KB")
        fonts = sum(p.stat().st_size for p in (testkit.DIST / "assets/v2/fonts").glob("*.woff2"))
        self.assertLessEqual(fonts, 160 * 1024, "fonts are over 160 KB in total")
        for rel, page in self.pages.items():
            self.assertLessEqual(len(gzip.compress(page.encode())) + len(css), 60 * 1024, f"{rel}: HTML plus CSS over 60 KB gzipped")


if __name__ == "__main__":
    unittest.main()
