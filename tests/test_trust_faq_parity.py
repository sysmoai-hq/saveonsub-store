"""FAQPage structured data must say what the page visibly says (AGENTS.md, SEO rule 7)."""
from __future__ import annotations

import html
import importlib.util
import json
import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "_site"
PAGE = Path("blog") / "how-we-source-subscriptions-transparency.html"
LD = re.compile(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', re.S)
NOINDEX = re.compile(r'<meta[^>]*name="robots"[^>]*noindex')


def squash(text: str) -> str:
    """Comparable form: no tags, entities decoded, no whitespace."""
    return re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", "", text)))


def faq_pairs(page: str) -> list[tuple[str, str]]:
    pairs = []
    for block in LD.findall(page):
        data = json.loads(block)
        for node in data if isinstance(data, list) else [data]:
            if node.get("@type") == "FAQPage":
                pairs += [(q["name"], q["acceptedAnswer"]["text"]) for q in node["mainEntity"]]
    return pairs


def mismatches(page: str) -> list[str]:
    visible = squash(re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S))
    return [q for q, a in faq_pairs(page) if squash(q) not in visible or squash(a) not in visible]


class TransparencyCohortParity(unittest.TestCase):
    """Runs without a build: applies the cohort to a copy of the source page."""

    def test_faq_markup_matches_visible_answers_after_trust_cohort(self):
        previous = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "_site" / PAGE
            target.parent.mkdir(parents=True)
            shutil.copyfile(ROOT / PAGE, target)
            os.chdir(tmp)
            try:
                spec = importlib.util.spec_from_file_location("trust_cohort_under_test", ROOT / "trust_cohort.py")
                cohort = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(cohort)
                cohort.harden_transparency()
                page = target.read_text(encoding="utf-8")
            finally:
                os.chdir(previous)
        self.assertEqual(len(faq_pairs(page)), 3)
        self.assertEqual(mismatches(page), [])


@unittest.skipUnless(SITE.is_dir(), "run build_site.py first")
class BuiltSiteFaqParity(unittest.TestCase):
    def test_every_indexable_faq_page_matches_its_visible_text(self):
        checked, bad = 0, []
        for path in sorted(SITE.rglob("*.html")):
            page = path.read_text(encoding="utf-8")
            if NOINDEX.search(page) or not faq_pairs(page):
                continue
            checked += 1
            bad += [f"{path.relative_to(SITE).as_posix()}: {q}" for q in mismatches(page)]
        self.assertGreater(checked, 0, "no FAQPage markup found in _site")
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
