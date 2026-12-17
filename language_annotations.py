#!/usr/bin/env python3
"""Language annotations for the staged site (build step, after the page builders).

Two additive fixes, no copy, price or claim is touched:

1. `og:locale` — pages that already carry Open Graph tags (og:title) but no
   `og:locale` get one from their own `<html lang>`, in the site's existing
   convention (`en` → en_BD, `bn` → bn_BD). Pages that already have one are
   left alone.
2. `lang="bn"` on Bangla links inside English pages — a link whose text is in
   Bangla script (the language switch, Bangla guide titles) says so, which is
   what screen readers and search engines read to pick the right language for
   that text. Links that already have a `lang` are left alone. Script and
   style blocks are never rewritten.

`--check` verifies the staged artifact without writing.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
LOCALE = {"en": "en_BD", "bn": "bn_BD"}
ATTRS = r"""(?:[^>"']|"[^"]*"|'[^']*')*"""  # attributes, with ">" allowed inside quotes
HTML_LANG = re.compile(r"""<html\b[^>]*\blang=["']([a-zA-Z-]+)["']""")
META = re.compile(rf"<meta\b{ATTRS}>")
PROP = re.compile(r"""\bproperty\s*=\s*["']([^"']+)["']""")
CONTENT = re.compile(r"""\bcontent\s*=\s*(?:"([^"]*)"|'([^']*)')""")
LINK = re.compile(rf"<a\b({ATTRS})>(.*?)</a>", re.S)
HAS_LANG = re.compile(r"""(?:^|\s)lang\s*=""")
RAW_BLOCK = re.compile(r"(<(script|style)\b.*?</\2\s*>)", re.S | re.I)
BANGLA_LETTER = re.compile(r"[অ-হৎড়-য়]")  # letters only: no ৳, digits or signs
LATIN_WORD = re.compile(r"[A-Za-z]{2,}")
TAG = re.compile(r"<[^>]+>")


def page_lang(t: str) -> str | None:
    m = HTML_LANG.search(t)
    return m.group(1).split("-")[0].lower() if m else None


def og_tags(t: str, name: str) -> list[re.Match]:
    """Every <meta property="<name>"> tag, whatever the attribute order or quote style."""
    out = []
    for m in META.finditer(t):
        prop = PROP.search(m.group(0))
        if prop and prop.group(1) == name:
            out.append(m)
    return out


def og_locales(t: str) -> list[str]:
    out = []
    for m in og_tags(t, "og:locale"):
        c = CONTENT.search(m.group(0))
        out.append((c.group(1) or c.group(2) or "") if c else "")
    return out


def add_og_locale(t: str) -> str:
    locale = LOCALE.get(page_lang(t) or "")
    if not locale or og_tags(t, "og:locale"):
        return t
    titles = og_tags(t, "og:title")
    if not titles:
        return t
    end = titles[0].end()
    return t[:end] + f'\n<meta property="og:locale" content="{locale}">' + t[end:]


def is_bangla_text(inner: str) -> bool:
    """True when the link's visible text has Bangla letters and no English words."""
    text = html.unescape(TAG.sub("", inner))
    return bool(BANGLA_LETTER.search(text)) and not LATIN_WORD.search(text)


def needs_lang(m: re.Match) -> bool:
    return not HAS_LANG.search(m.group(1)) and is_bangla_text(m.group(2))


def _mark(m: re.Match) -> str:
    if not needs_lang(m):
        return m.group(0)
    return f'<a{m.group(1)} lang="bn">{m.group(2)}</a>'


def markup_parts(t: str) -> list[str]:
    """The page split so that odd items are whole <script>/<style> blocks (left untouched)."""
    parts = RAW_BLOCK.split(t)
    # re.split with two groups yields: text, block, tagname, text, block, tagname, ...
    out = []
    for i in range(0, len(parts), 3):
        out.append(parts[i])
        if i + 1 < len(parts):
            out.append(parts[i + 1])
    return out


def mark_bangla_links(t: str) -> str:
    if page_lang(t) != "en":
        return t
    parts = markup_parts(t)
    return "".join(LINK.sub(_mark, p) if i % 2 == 0 else p for i, p in enumerate(parts))


def annotate(t: str) -> str:
    return mark_bangla_links(add_og_locale(t))


def problems(t: str) -> list[str]:
    out = []
    lang = page_lang(t)
    found = og_locales(t)
    if len(found) > 1:
        out.append(f"{len(found)} og:locale tags")
    if og_tags(t, "og:title") and lang in LOCALE:
        if not found:
            out.append("og:title but no og:locale")
        elif found[0] != LOCALE[lang]:
            out.append(f'og:locale {found[0]} on a lang="{lang}" page')
    if lang == "en":
        for i, part in enumerate(markup_parts(t)):
            if i % 2:
                continue
            for m in LINK.finditer(part):
                if needs_lang(m):
                    out.append("Bangla link without lang: " + TAG.sub("", m.group(2)).strip()[:30])
                    return out
    return out


def pages(site: Path):
    for path in sorted(site.rglob("*.html")):
        if path.relative_to(site).parts[0] != "tests":
            yield path


def main(argv: list[str]) -> int:
    check = "--check" in argv
    if not (SITE / "index.html").exists():
        raise SystemExit("[lang-annotations] _site missing; run the build first")
    bad, changed, total = [], 0, 0
    for path in pages(SITE):
        try:
            t = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # never rewrite a file we cannot read exactly
        total += 1
        if not check:
            new = annotate(t)
            if new != t:
                path.write_text(new, encoding="utf-8")
                changed += 1
                t = new
        bad += [f"{path.relative_to(SITE).as_posix()}: {p}" for p in problems(t)]
    if bad:
        print(f"[lang-annotations] FAIL — {len(bad)} problem(s): " + "; ".join(bad[:12]))
        return 1
    print(f"[lang-annotations] PASS — {changed} page(s) annotated; {total} page(s) checked")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
