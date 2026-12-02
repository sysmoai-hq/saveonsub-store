"""Sitemap truth: image entries exist in the staged output; guide lastmod never comes from the clock."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import bangla_guides as g  # noqa: E402
import stage_deploy as sd  # noqa: E402

B = "https://saveonsub.com"


class Fixture(unittest.TestCase):
    def setUp(self):
        self.site = Path(tempfile.mkdtemp())
        self.old = (g.SITE, sd.DEST)
        g.SITE = sd.DEST = self.site

    def tearDown(self):
        g.SITE, sd.DEST = self.old
        shutil.rmtree(self.site)

    def test_image_entries_without_a_staged_file_are_removed(self):
        (self.site / "assets").mkdir()
        (self.site / "assets" / "og-image.png").write_bytes(b"x")
        img = "<image:image><image:loc>{}</image:loc><image:title>t</image:title></image:image>"
        (self.site / "sitemap.xml").write_text(
            f"<urlset><url><loc>{B}/</loc>{img.format(B + '/assets/og-image.png')}</url>"
            f"<url><loc>{B}/p/a</loc>{img.format(B + '/assets/social/a.png')}</url></urlset>", encoding="utf-8")
        sd.prune_sitemap_images()
        text = (self.site / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn("/assets/og-image.png", text)
        self.assertNotIn("/assets/social/", text)
        self.assertEqual(text.count("<url>"), 2)  # no page URL is removed

    def test_guide_lastmod_is_the_guide_date_not_the_clock(self):
        class NoClock:
            fromisoformat = staticmethod(g.date.fromisoformat)

            @staticmethod
            def today():
                raise AssertionError("the build clock must not be read")

        (self.site / "sitemap.xml").write_text("<urlset></urlset>", encoding="utf-8")
        real, g.date = g.date, NoClock
        try:
            g.add_to_sitemap([{"slug": "one", "date": "2026-11-14"}, {"slug": "two"}])
        finally:
            g.date = real
        text = (self.site / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn(f"<loc>{B}/blog/one</loc><lastmod>2026-11-14</lastmod>", text)
        self.assertIn(f"<loc>{B}/blog/two</loc><lastmod>{g.DEFAULT_GUIDE_DATE}</lastmod>", text)

    def test_malformed_guide_date_fails_closed(self):
        for bad in ("14-11-2026", "2026-13-40", "today"):
            with self.assertRaises(SystemExit):
                g.guide_date({"slug": "x", "date": bad})

    def test_no_clock_call_in_the_guide_step(self):
        src = (ROOT / "bangla_guides.py").read_text(encoding="utf-8")
        self.assertNotIn("today()", src)
        self.assertNotIn(".now(", src)


if __name__ == "__main__":
    unittest.main()
