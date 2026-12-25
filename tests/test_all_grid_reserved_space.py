"""The /all product grid is filled by script, so it must reserve space while empty.

Without the reserve, the category links and the static A–Z index below the grid
are painted first and then pushed down a full screen when the cards arrive
(mobile CLS 0.61 on /all, measured 2026-11-30).
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")


class AllGridReservedSpace(unittest.TestCase):
    def test_empty_grid_reserves_a_screen(self):
        self.assertRegex(CSS, r"#grid:empty\s*\{\s*min-height:\s*100vh;?\s*\}")

    def test_all_pages_ship_an_empty_script_filled_grid(self):
        for name in ("all.html", "bn/all.html"):
            html = (ROOT / name).read_text(encoding="utf-8")
            self.assertTrue(re.search(r'<div class="grid g4" id="grid"></div>', html), name)


if __name__ == "__main__":
    unittest.main()
