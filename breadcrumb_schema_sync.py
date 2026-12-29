#!/usr/bin/env python3
"""BreadcrumbList schema built from the visible breadcrumb (late build step).

Google wants structured data to match what the page shows (AGENTS.md SEO
contract, rule 7). Several builders write the visible trail (`<div
class="crumbs">`) and the BreadcrumbList JSON-LD separately, so on most pages
the two disagreed: product pages showed three levels and declared four, and
names and targets differed on the category, directory and Bangla pages.

This step makes the visible trail the single source:

* a page that shows a trail and already has a BreadcrumbList gets that list
  rebuilt from the trail: same names, same order, and each item is the URL
  the visible link really opens (resolved against the page's canonical URL,
  `.html` dropped); the last, unlinked crumb is the page's own canonical URL;
* an indexable sitemap page that shows a trail but has no BreadcrumbList gets
  one, written the same way;
* no visible text, price or claim is touched; pages without a visible trail
  are left alone.

`--check` verifies the staged artifact without writing.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
BASE = "https://saveonsub.com"
MARK = 'data-sos="breadcrumb-sync"'

CRUMBS = re.compile(r'<div\b[^>]*class="[^"]*\bcrumbs\b[^"]*"[^>]*>(.*?)</div>', re.S)
ANCHOR = re.compile(r"""<a\b[^>]*?\bhref\s*=\s*["']([^"']*)["'][^>]*>(.*?)</a>""", re.S)
LD = re.compile(r'(<script\b[^>]*type="application/ld\+json"[^>]*>)(.*?)(</script>)', re.S)
CANONICAL = re.compile(r"""<link\b[^>]*\brel=["']canonical["'][^>]*\bhref=["']([^"']+)["']""")
NOINDEX = re.compile(r"""<meta\b[^>]*name=["']robots["'][^>]*content=["'][^"']*noindex""", re.I)
TAG = re.compile(r"<[^>]+>")
SEP = "›"
SEP_ENTITIES = ("&rsaquo;", "&#8250;", "&#x203a;", "&#x203A;")
SLOT = "\x00{}\x00"


def text_of(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(TAG.sub("", fragment))).strip()


def clean_url(url: str) -> str:
    """Absolute site URL in the canonical form: no .html, no index, no query."""
    parts = urlsplit(url)
    path = parts.path or "/"
    if path.endswith("/index.html"):
        path = path[: -len("index.html")]
    elif path.endswith(".html"):
        path = path[: -len(".html")]
    return f"{parts.scheme}://{parts.netloc}{path}"


def canonical(t: str) -> str | None:
    m = CANONICAL.search(t)
    return m.group(1) if m else None


def visible_trail(t: str) -> list[tuple[str, str | None]] | None:
    """[(name, href or None), ...] from the first visible crumbs block.

    Links are cut out before the trail is split on the separator, so a "›"
    inside link text never splits a link, and the separator is recognised
    whether it is written as the character or as an entity.
    """
    m = CRUMBS.search(t)
    if not m:
        return None
    anchors = []

    def hold(a: re.Match) -> str:
        anchors.append((a.group(1), a.group(2)))
        return SLOT.format(len(anchors) - 1)

    body = ANCHOR.sub(hold, m.group(1))
    for ent in SEP_ENTITIES:
        body = body.replace(ent, SEP)
    out = []
    for piece in body.split(SEP):
        slot = re.search(r"\x00(\d+)\x00", piece)
        if slot:
            href, inner = anchors[int(slot.group(1))]
            name = text_of(inner)
        else:
            href, name = None, text_of(piece)
        if name:
            out.append((name, href))
    return out or None


_CANON_CACHE: dict[str, str] = {}


def target_canonical(url: str, site: Path | None) -> str:
    """The canonical URL the linked page itself declares (falls back to the link)."""
    if site is None:
        return url
    path = urlsplit(url).path.strip("/")
    key = f"{site}|{path}"
    if key not in _CANON_CACHE:
        found = url
        for f in ((site / "index.html") if not path else site / f"{path}.html", site / path / "index.html"):
            if f.is_file():
                c = canonical(f.read_text(encoding="utf-8", errors="replace"))
                if c and c.startswith(BASE):
                    found = c
                break
        _CANON_CACHE[key] = found
    return _CANON_CACHE[key]


def expected_items(t: str, site: Path | None = None) -> list[dict] | None:
    trail = visible_trail(t)
    page = canonical(t)
    if not trail or not page or not page.startswith(BASE):
        return None
    items = []
    for i, (name, href) in enumerate(trail, 1):
        if href is not None:
            url = target_canonical(clean_url(urljoin(page, href)), site)
        else:
            url = page
        items.append({"@type": "ListItem", "position": i, "name": name, "item": url})
    return items


def ld_blocks(t: str):
    """(match, parsed json) for every JSON-LD block that parses."""
    for m in LD.finditer(t):
        try:
            yield m, json.loads(m.group(2))
        except ValueError:
            continue


def crumb_objects(data):
    """Every BreadcrumbList dict inside one parsed JSON-LD value."""
    if isinstance(data, list):
        for x in data:
            yield from crumb_objects(x)
    elif isinstance(data, dict):
        if data.get("@type") == "BreadcrumbList":
            yield data
        for x in data.get("@graph", []) if isinstance(data.get("@graph"), list) else []:
            yield from crumb_objects(x)


def current_lists(t: str) -> list[dict]:
    return [obj for _, data in ld_blocks(t) for obj in crumb_objects(data)]


def dump(data, compact: bool = False) -> str:
    # "<" escaped so no name can close the <script> element it is written into.
    # A block keeps the spacing it had: other steps read compact blocks with a regex.
    seps = (",", ":") if compact else None
    return json.dumps(data, ensure_ascii=False, separators=seps).replace("<", "\\u003c")


def sync(t: str, in_sitemap: bool, site: Path | None = None) -> str:
    items = expected_items(t, site)
    if items is None:
        return t
    found = False
    pieces, last = [], 0
    for m, data in ld_blocks(t):
        lists = list(crumb_objects(data))
        if not lists:
            continue
        found = True
        for obj in lists:
            obj["itemListElement"] = items
        pieces.append(t[last:m.start(2)])
        pieces.append(dump(data, compact='": ' not in m.group(2)))
        last = m.end(2)
    if found:
        pieces.append(t[last:])
        return "".join(pieces)
    if not in_sitemap or NOINDEX.search(t) or "</head>" not in t:
        return t
    block = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}
    tag = f'<script type="application/ld+json" {MARK}>{dump(block)}</script>\n'
    return t.replace("</head>", tag + "</head>", 1)


def problems(t: str, in_sitemap: bool, site: Path) -> list[str]:
    items = expected_items(t, site)
    lists = current_lists(t)
    out = []
    if len(lists) > 1:
        out.append(f"{len(lists)} BreadcrumbList blocks")
    for m in LD.finditer(t):
        if "BreadcrumbList" in m.group(2):
            try:
                json.loads(m.group(2))
            except ValueError:
                out.append("a JSON-LD block with a BreadcrumbList does not parse")
    if items is None:
        return out
    trail = visible_trail(t) or []
    block = CRUMBS.search(t)
    if block and len(ANCHOR.findall(block.group(1))) != sum(1 for _, h in trail if h is not None):
        out.append("visible breadcrumb links were not all read")
    if any(h is None for _, h in trail[:-1]):
        out.append("a breadcrumb before the last has no link")
    for it in items:
        path = urlsplit(it["item"]).path.strip("/")
        if path and not ((site / f"{path}.html").exists() or (site / path / "index.html").exists()):
            out.append(f"crumb target missing: {it['item']}")
    if lists:
        if lists[0].get("itemListElement") != items:
            out.append("BreadcrumbList differs from the visible breadcrumb")
    elif in_sitemap and not NOINDEX.search(t):
        out.append("visible breadcrumb but no BreadcrumbList")
    return out


def sitemap_urls(site: Path) -> set[str]:
    sm = site / "sitemap.xml"
    if not sm.exists():
        return set()
    return {clean_url(u) for u in re.findall(r"<loc>([^<]+)</loc>", sm.read_text(encoding="utf-8"))}


def pages(site: Path):
    for path in sorted(site.rglob("*.html")):
        if path.relative_to(site).parts[0] != "tests":
            yield path


def main(argv: list[str]) -> int:
    check = "--check" in argv
    if not (SITE / "index.html").exists():
        raise SystemExit("[breadcrumb-sync] _site missing; run the build first")
    listed = sitemap_urls(SITE)
    bad, changed, total = [], 0, 0
    for path in pages(SITE):
        try:
            t = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # never rewrite a file we cannot read exactly
        total += 1
        in_sitemap = (canonical(t) or "") in listed
        if not check:
            new = sync(t, in_sitemap, SITE)
            if new != t:
                path.write_text(new, encoding="utf-8")
                changed += 1
                t = new
        bad += [f"{path.relative_to(SITE).as_posix()}: {p}" for p in problems(t, in_sitemap, SITE)]
    if bad:
        print(f"[breadcrumb-sync] FAIL — {len(bad)} problem(s): " + "; ".join(bad[:12]))
        return 1
    print(f"[breadcrumb-sync] PASS — {changed} page(s) synced; {total} page(s) checked")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
