#!/usr/bin/env python3
"""Bangla guide hub at /bn/blog (build step, _site only).

Why: Search Console (30 Nov 2026) lists 18 of the 19 "Discovered - currently not
indexed" URLs as the Bangla guides under /blog/<slug>. Google found them but has
not crawled them; their only hub was the English /blog/ index, and /bn/blog
returned 404. This step gives the guides a Bangla hub and a crawl path from
every Bangla page:

  1. stages /bn/blog (bn/blog.html): a Bangla list of every guide from
     ops/seo/guides/*.md (title, description, the guide's own date), with
     CollectionPage + BreadcrumbList data that matches the visible page;
  2. points the "গাইড" navigation links on Bangla pages (lang="bn") at /bn/blog
     instead of the English /blog/ index, and the "গাইড" crumb on each Bangla
     guide at /bn/blog;
  3. adds /bn/blog to sitemap.xml (lastmod = newest guide date).

No prices, claims, products or guide text change. `--check` verifies only.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

import bangla_guides as bg

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
BASE = "https://saveonsub.com"
URL = f"{BASE}/bn/blog"
MARK = 'data-sos="bn-guide-hub-2026-12-04"'
SHELL_FROM = "bn/faq.html"
TITLE = "বাংলা গাইড: AI টুল ও সাবস্ক্রিপশন | SAVEONSUB"
H1 = "বাংলা গাইড: AI টুল ও সাবস্ক্রিপশন"
DESC = ("বাংলাদেশ থেকে AI টুল ও সাবস্ক্রিপশন বেছে নেওয়া, কেনা, ব্যবহার আর রিনিউ করা নিয়ে "
        "সব বাংলা গাইড এক জায়গায়।")
BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
NAV_LINK = re.compile(r'href="((?:\.\./)*)blog/"')


def esc(v) -> str:
    return html.escape(str(v or ""), quote=True)


def guides() -> list[dict]:
    _, items = bg.load()
    return sorted(items, key=lambda g: (bg.guide_date(g), g["slug"]), reverse=True)


def main_html(items: list[dict]) -> str:
    cards = "".join(
        f'<a class="pcard" href="../blog/{esc(g["slug"])}"><h2 style="font-size:16px;margin:0">{esc(g["title"])}</h2>'
        f'<p class="sub" style="font-size:13.5px">{esc(g["description"])}</p>'
        f'<span class="sub" style="font-size:12.5px">হালনাগাদ: <time datetime="{bg.guide_date(g)}">'
        f'{bg.guide_date(g).translate(BN_DIGITS)}</time></span></a>'
        for g in items
    )
    return (
        f'<main id="main" {MARK}><div class="wrap" style="max-width:980px">'
        '<div class="crumbs"><a href="../bn">হোম</a> › গাইড</div>'
        f'<h1 style="font-size:clamp(26px,4vw,38px)">{esc(H1)}</h1>'
        f'<p class="sub mt2">{esc(DESC)}</p>'
        '<div class="grid mt3" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px">'
        f"{cards}</div>"
        '<p class="mt3">ইংরেজিতে পড়তে চাইলে: <a href="../blog/" lang="en">English guides</a></p>'
        "</div></main>"
    )


def ld_html(items: list[dict]) -> str:
    blocks = [
        {
            "@context": "https://schema.org", "@type": "CollectionPage", "name": H1, "description": DESC,
            "url": URL, "inLanguage": "bn-BD",
            "mainEntity": {
                "@type": "ItemList",
                "itemListElement": [
                    {"@type": "ListItem", "position": i, "url": f"{BASE}/blog/{g['slug']}", "name": g["title"]}
                    for i, g in enumerate(items, 1)
                ],
            },
        },
        {
            "@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "হোম", "item": f"{BASE}/bn"},
                {"@type": "ListItem", "position": 2, "name": "গাইড", "item": URL},
            ],
        },
    ]
    return "".join(f'<script type="application/ld+json">{json.dumps(b, ensure_ascii=False)}</script>\n' for b in blocks)


def render(shell: str, items: list[dict]) -> str:
    t = shell
    t = bg.set_once(t, r"<title>.*?</title>", f"<title>{esc(TITLE)}</title>")
    t = bg.set_once(t, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(DESC)}">')
    t = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{esc(TITLE)}">', t, count=1)
    t = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{esc(DESC)}">', t, count=1)
    t = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{URL}">', t, count=1)
    t = re.sub(r'<meta name="twitter:title" content="[^"]*">', f'<meta name="twitter:title" content="{esc(TITLE)}">', t, count=1)
    t = re.sub(r'<meta name="twitter:description" content="[^"]*">', f'<meta name="twitter:description" content="{esc(DESC)}">', t, count=1)
    t = bg.set_once(t, r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{URL}">')
    # The hub lists Bangla guides only; the English /blog/ index is not a translation of it.
    t = re.sub(r'<link rel="alternate" hreflang="[^"]*" href="[^"]*">\s*', "", t)
    t = t.replace(f'<link rel="canonical" href="{URL}">',
                  f'<link rel="canonical" href="{URL}">\n<link rel="alternate" hreflang="bn-bd" href="{URL}">', 1)
    t = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', "", t, flags=re.S)
    t = t.replace("</head>", ld_html(items) + "</head>", 1)
    t = bg.set_once(t, r"<main\b[^>]*>.*?</main>", main_html(items).replace("\\", "\\\\"))
    return t


def is_bangla(text: str) -> bool:
    return bool(re.search(r'<html lang="bn"', text))


def relink(page: Path, text: str) -> str:
    """Bangla pages: the 'গাইড' nav link (…/blog/) and a guide's 'গাইড' crumb go to /bn/blog."""
    rel = page.relative_to(SITE).as_posix()
    up = "../" * rel.count("/")
    hub = f'href="{up}bn/blog"'
    text = NAV_LINK.sub(lambda m: hub if m.group(1) == up else m.group(0), text)
    if rel.startswith("blog/"):
        text = text.replace('› <a href="./">গাইড</a> ›', f'› <a {hub}>গাইড</a> ›')
    return text


def add_to_sitemap(items: list[dict]) -> None:
    sm = SITE / "sitemap.xml"
    text = sm.read_text(encoding="utf-8")
    if f"<loc>{URL}</loc>" in text:
        return
    newest = max(bg.guide_date(g) for g in items)
    entry = f"<url><loc>{URL}</loc><lastmod>{newest}</lastmod><changefreq>weekly</changefreq><priority>0.7</priority></url>"
    sm.write_text(text.replace("</urlset>", entry + "</urlset>", 1), encoding="utf-8")


def bangla_pages() -> list[Path]:
    out = []
    for page in sorted(SITE.rglob("*.html")):
        if page.relative_to(SITE).as_posix() == "bn/blog.html":
            continue
        if is_bangla(page.read_text(encoding="utf-8")):
            out.append(page)
    return out


def check(items: list[dict]) -> list[str]:
    errors = []
    hub = SITE / "bn" / "blog.html"
    if not hub.is_file():
        return ["bn/blog.html missing"]
    t = hub.read_text(encoding="utf-8")
    if MARK not in t:
        errors.append("hub marker missing")
    if f'<link rel="canonical" href="{URL}">' not in t or "noindex" in t:
        errors.append("hub must be indexable and self-canonical")
    for g in items:
        if f'href="../blog/{g["slug"]}"' not in t:
            errors.append(f"hub missing guide {g['slug']}")
    if f"<loc>{URL}</loc>" not in (SITE / "sitemap.xml").read_text(encoding="utf-8"):
        errors.append("sitemap missing /bn/blog")
    if 'href="bn/blog"' not in (SITE / "bn.html").read_text(encoding="utf-8"):
        errors.append("/bn does not link /bn/blog")
    if t.count('href="../blog/"') != 1:
        errors.append("hub nav must point at /bn/blog; only the 'English guides' link may point at /blog/")
    for page in bangla_pages():
        text = page.read_text(encoding="utf-8")
        if relink(page, text) != text:
            errors.append(f"{page.relative_to(SITE).as_posix()}: Bangla nav still points at the English guide index")
    if re.search(r"৳|[0-9০-৯][0-9০-৯,.]*\s*টাকা|সবচেয়ে সস্তা|সস্তার|গ্যারান্টি|cheapest|#1\b|guarantee",
                 re.sub(r"<script.*?</script>", "", t, flags=re.S), re.I):
        errors.append("hub contains a price or claim")
    return errors


def main(argv: list[str]) -> int:
    if not SITE.is_dir():
        print("[bn-guide-hub] FAIL — _site missing; run build_site.py first")
        return 1
    items = guides()
    if "--check" not in argv:
        # The shell's own nav "গাইড" link is relinked first (bn/faq.html and bn/blog.html
        # sit at the same depth); the hub's "English guides" link is added afterwards.
        shell = relink(SITE / SHELL_FROM, (SITE / SHELL_FROM).read_text(encoding="utf-8"))
        (SITE / "bn" / "blog.html").write_text(render(shell, items), encoding="utf-8")
        changed = 0
        for page in bangla_pages():
            text = page.read_text(encoding="utf-8")
            new = relink(page, text)
            if new != text:
                page.write_text(new, encoding="utf-8")
                changed += 1
        add_to_sitemap(items)
        print(f"[bn-guide-hub] staged /bn/blog with {len(items)} guides; Bangla nav relinked on {changed} page(s)")
    errors = check(items)
    if errors:
        print("[bn-guide-hub] FAIL — " + "; ".join(errors[:20]))
        return 1
    print("[bn-guide-hub] PASS — /bn/blog lists every Bangla guide, is in the sitemap and is linked from Bangla pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
