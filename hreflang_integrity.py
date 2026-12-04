#!/usr/bin/env python3
"""Hreflang integrity for the staged site (build step, _site only).

Why: an hreflang alternate must point at a page Google can index. Search Console
and the 2026-12-04 crawl found English pages whose ``bn-bd`` alternate pointed at
Bangla pages that are ``noindex`` (/bn/warranty, /bn/refund, /bn/privacy,
/bn/terms) and at pages outside the sitemap (F-061). Google ignores such pairs
and reports them as hreflang errors.

Rule: in every staged HTML page, a ``<link rel="alternate" hreflang=...>`` that
points at a saveonsub.com page is kept only if that page
  - is staged in ``_site``,
  - has no ``noindex`` robots meta, and
  - declares itself as canonical.
Otherwise the tag is removed. Nothing is added; no URL, title, price or body text
changes. A page's alternate to itself is always kept when the page is
indexable. Alternates on ``noindex`` pages are left alone (Google ignores them).

``--check`` verifies without writing: fails if any alternate points at a
non-indexable or non-canonical target.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
BASE = "https://saveonsub.com"
ALT = re.compile(r'<link\s+rel="alternate"\s+hreflang="([^"]+)"\s+href="([^"]+)"\s*/?>[ \t]*\n?', re.I)
CANON = re.compile(r'<link\s+rel="canonical"\s+href="([^"]+)"', re.I)
NOINDEX = re.compile(r'<meta\s+name="robots"\s+content="[^"]*noindex', re.I)


def url_to_file(site: Path, url: str) -> Path | None:
    """The staged file for a clean saveonsub.com URL, or None if external/missing."""
    if not url.startswith(BASE + "/"):
        return None
    path = url[len(BASE) + 1:].split("#", 1)[0].split("?", 1)[0]
    if path in ("", "bn") and (site / ("index.html" if path == "" else "bn.html")).is_file():
        return site / ("index.html" if path == "" else "bn.html")
    for cand in (f"{path}.html", f"{path.rstrip('/')}/index.html", path):
        if cand and (site / cand).is_file():
            return site / cand
    return None


def target_ok(site: Path, url: str, cache: dict) -> bool:
    """True if the URL is a staged, indexable, self-canonical page (or not ours)."""
    if not url.startswith(BASE + "/"):
        return True  # external or relative: not this step's business
    if url not in cache:
        f = url_to_file(site, url)
        if f is None:
            cache[url] = False
        else:
            t = f.read_text(encoding="utf-8")
            canon = CANON.search(t)
            cache[url] = (not NOINDEX.search(t)) and bool(canon) and canon.group(1) == url
    return cache[url]


def fix(site: Path, text: str, cache: dict) -> tuple[str, list[str]]:
    if NOINDEX.search(text):
        return text, []
    removed: list[str] = []

    def sub(m: re.Match) -> str:
        if target_ok(site, m.group(2), cache):
            return m.group(0)
        removed.append(f"{m.group(1)} -> {m.group(2)}")
        return ""

    return ALT.sub(sub, text), removed


def run(site: Path, check: bool) -> tuple[int, list[str]]:
    cache: dict = {}
    problems: list[str] = []
    changed = 0
    for page in sorted(site.rglob("*.html")):
        text = page.read_text(encoding="utf-8")
        new, removed = fix(site, text, cache)
        if removed:
            rel = page.relative_to(site).as_posix()
            problems += [f"{rel}: {r}" for r in removed]
            changed += 1
            if not check:
                page.write_text(new, encoding="utf-8")
    return changed, problems


def main(argv: list[str]) -> int:
    check = "--check" in argv
    if not SITE.is_dir():
        print("[hreflang-integrity] FAIL — _site missing; run build_site.py first")
        return 1
    changed, problems = run(SITE, check)
    if check:
        if problems:
            print(f"[hreflang-integrity] FAIL — {len(problems)} alternate(s) point at non-indexable pages:")
            for p in problems[:40]:
                print("  " + p)
            return 1
        print("[hreflang-integrity] PASS — every hreflang alternate points at an indexable, self-canonical page")
        return 0
    for p in problems:
        print("  removed " + p)
    print(f"[hreflang-integrity] removed {len(problems)} alternate(s) to non-indexable pages on {changed} page(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
