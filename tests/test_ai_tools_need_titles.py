"""Need pages under /ai-tools/need/ keep their label intact in the title and intro.

The first template spliced the label into "AI tools to <label>" and lower-cased its first
letter, which produced titles such as "AI tools to aI agents ..." and "AI tools to vPN, ...".
"""
from __future__ import annotations

import html
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import ai_tools_directory as atd  # noqa: E402


class NeedPageTitles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = atd.load()
        cls.needs = cls.d["index"]["needs"]

    def test_there_are_need_pages(self):
        self.assertGreater(len(self.needs), 0)

    def test_title_keeps_the_label_unchanged(self):
        for n in self.needs:
            title, _desc, _main = atd.need_page(self.d, n)
            with self.subTest(need=n["key"]):
                self.assertTrue(title.startswith(n["en"] + ":"), title)
                self.assertTrue(title.endswith(" | SAVEONSUB"), title)
                self.assertLessEqual(len(title), 68, title)
                self.assertNotIn("AI tools to ", title)

    def test_titles_are_unique(self):
        titles = [atd.need_page(self.d, n)[0] for n in self.needs]
        self.assertEqual(len(titles), len(set(titles)))

    def test_intro_keeps_the_label_unchanged(self):
        for n in self.needs:
            main = atd.need_page(self.d, n)[2]
            lead = re.search(r'<p class="uts-lead">(.*?)</p>', main, re.S)
            with self.subTest(need=n["key"]):
                self.assertIsNotNone(lead)
                text = html.unescape(lead.group(1))
                self.assertIn(n["en"], text)
                self.assertNotIn("Tools that help you ", text)


if __name__ == "__main__":
    unittest.main()
