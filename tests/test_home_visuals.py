"""Home visuals (cohort 1): additive, no price/link/claim touched, no shared type, idempotent, anchors fail closed."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import home_visuals as hv  # noqa: E402

STEPS = "".join(f'<div class="step"><h3>{n}. Step</h3><p>Text {n}.</p></div>' for n in range(1, 5))
HOME = ('<html><body><header class="hero"><h1>Hello</h1></header>'
        '<section class="factband"></section>'
        '<section><div class="wrap"><a class="cattile" href="c/x">X</a></div></section>'
        f'<section><div class="wrap"><div class="steps mt3">{STEPS}</div></div></section>'
        '<section><div class="wrap"><div class="whyg mt3"><div>w</div></div></div></section>'
        '<footer>f</footer></body></html>')


def tags(text, pattern):
    return re.findall(pattern, text)


class HomeVisualsTest(unittest.TestCase):
    def test_adds_legend_story_and_four_pictograms_in_order(self):
        out = hv.apply(HOME, "index.html")
        self.assertEqual(hv.verify(out, "index.html"), [])
        order = [out.find(m) for m in ('class="factband"', "hv-legend-sec", 'class="cattile"', 'class="steps', "hv-story-sec", 'class="whyg')]
        self.assertEqual(order, sorted(order))
        self.assertEqual(out.count('class="hv-ico"'), 4)

    def test_nothing_existing_is_removed_or_changed(self):
        out = hv.apply(HOME, "index.html")
        stripped = re.sub(r'<section class="hv-band[^>]*>.*?</section>\n', "", out, flags=re.S)
        stripped = re.sub(r'<svg class="hv-ico".*?</svg>', "", stripped, flags=re.S).replace(' data-hv', "")
        self.assertEqual(stripped, HOME)

    def test_idempotent(self):
        once = hv.apply(HOME, "index.html")
        self.assertEqual(hv.apply(once, "index.html"), once)

    def test_no_price_link_or_shared_in_new_markup_both_languages(self):
        for rel, bn in (("index.html", False), ("bn.html", True)):
            added = hv.legend_section(bn) + hv.story_section(bn) + "".join(hv.STEP_ICONS)
            self.assertNotRegex(added, r"৳|BDT|\bUSD\b|\$\d|taka|টাকা", f"{rel}: a currency mention would be a price claim")
            self.assertNotIn("<a ", added)
            self.assertNotRegex(added, r"(?i)shared|শেয়ার্ড|official partner|cheapest|best price|guarantee")
            self.assertNotIn("{{", added)

    def test_legend_names_come_from_the_governed_helper(self):
        from commercial_truth_v2 import access_label
        for bn in (False, True):
            section = hv.legend_section(bn)
            for kind in ("personal", "team", "official"):
                self.assertIn(access_label({"type": kind}, bn).replace("&", "&amp;"), section.replace("&amp;amp;", "&amp;"))

    def test_story_has_six_captioned_illustrations_with_fixed_size(self):
        for bn in (False, True):
            section = hv.story_section(bn)
            self.assertEqual(section.count("<figure"), 6)
            self.assertEqual(section.count("<figcaption>"), 6)
            self.assertEqual(len(tags(section, r'<img [^>]*width="320" height="240"[^>]*loading="lazy"[^>]*alt=""')), 6)

    def test_no_word_is_printed_inside_the_pictures(self):
        for bn in (False, True):
            section = hv.story_section(bn)
            self.assertNotIn("hv-tag", section)
            self.assertNotIn("Illustration", section)
            self.assertNotIn("ইলাস্ট্রেশন", section)
        css = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")
        self.assertNotIn(".hv-tag", css)

    def test_fictional_person_note_stays_once_and_is_tied_to_the_list(self):
        for bn in (False, True):
            section = hv.story_section(bn)
            self.assertEqual(section.count('class="hv-note"'), 1)
            self.assertIn('aria-describedby="hv-story-note"', section)
            self.assertIn('id="hv-story-note"', section)
        self.assertIn("fictional", hv.TEXT[False]["note"])
        self.assertIn("not a review", hv.TEXT[False]["note"])
        self.assertIn("কাল্পনিক", hv.TEXT[True]["note"])
        self.assertIn("রিভিউ নয়", hv.TEXT[True]["note"])

    def test_missing_anchor_fails_closed(self):
        with self.assertRaises(ValueError):
            hv.apply(HOME.replace('class="whyg', 'class="other'), "index.html")
        with self.assertRaises(ValueError):
            hv.apply(HOME.replace('<div class="step"><h3>4.', '<div class="stepx"><h3>4.'), "index.html")

    def test_css_motion_is_inside_the_no_preference_block_and_shared_never_styled(self):
        css = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")
        block = css[css.index("home visuals 2026-12-02"):]
        motion = block[block.index("@media (prefers-reduced-motion: no-preference)"):]
        before_motion = block[:block.index("@media (prefers-reduced-motion: no-preference)")]
        self.assertNotRegex(before_motion, r"animation\s*:|@keyframes")
        self.assertIn("animation", motion)
        self.assertNotIn("shared", block.lower())

    def test_illustrations_exist_and_carry_no_script(self):
        for src in hv.SCENES:
            text = (ROOT / src).read_text(encoding="utf-8")
            self.assertTrue(text.lstrip().startswith("<svg"))
            self.assertNotRegex(text.lower(), r"<script|onload=|href=\"http|xlink:href")


if __name__ == "__main__":
    unittest.main()
