"""Shared helpers for tests/test_v2_*.py: build the preview once per test run and read its pages."""
from __future__ import annotations

import html
import json
import re
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
V2 = Path(__file__).resolve().parent.parent
ROOT = V2.parent
SITE = ROOT / "_site"
DIST = V2 / "_site"
if str(V2) not in sys.path:
    sys.path.insert(0, str(V2))

_state: dict = {}


def build() -> dict:
    """Build v2/_site once. Skips (as the other build-dependent tests do) when the governed build has not been run."""
    if "report" not in _state:
        if not (SITE / "index.html").is_file():
            raise unittest.SkipTest("run python build_site.py first (v2 reads the governed _site/ output)")
        import build_v2
        _state["report"] = build_v2.Builder(DIST).run()
        _state["site"] = None
    return _state["report"]


def pages() -> dict[str, str]:
    build()
    if "pages" not in _state:
        _state["pages"] = {p.relative_to(DIST).as_posix(): p.read_text(encoding="utf-8") for p in sorted(DIST.rglob("*.html"))}
    return _state["pages"]


def governed(rel: str) -> str:
    return (SITE / rel).read_text(encoding="utf-8")


def meta(page: str, name: str) -> str:
    m = re.search(rf'<meta name="{re.escape(name)}" content="([^"]*)"', page)
    return html.unescape(m.group(1)) if m else ""


def tag(page: str, pattern: str) -> str:
    m = re.search(pattern, page, re.S)
    return html.unescape(m.group(1)).strip() if m else ""


def text(fragment: str) -> str:
    fragment = re.sub(r"<(script|style|template)[^>]*>.*?</\1>", " ", fragment, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def jsonld(page: str) -> list:
    return [json.loads(b) for b in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S)]


BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def prices(fragment: str) -> set[int]:
    return {int(x.replace(",", "")) for x in re.findall(r"৳\s?([\d,]{2,})", text(fragment).translate(BN_DIGITS))}
