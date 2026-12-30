#!/usr/bin/env python3
"""Internal links between guides and product pages (build step, _site only).

GSC 17 Nov 2026: four new guides sat in "Discovered, not indexed" and every guide
had a single inbound link (the blog index); only 17 of 67 product pages linked to
any guide. This step adds plain crawlable links, no claims and no prices:
  - "Related guides" (3-4 topic-matched guides) at the end of every guide
  - "Guides" (2-3 topic-matched guides) on every EN /p and BN /bn/p page that
    has no guide link yet
  - an order line after the first table of each single-product guide. ChatGPT opens
    /blog/elevenlabs-dam-bangladesh as often as the ChatGPT Pro page (Cloudflare,
    24-30 Dec 2026), but the only link to the ElevenLabs plans was the last line.
Anchor text is the guide's own <h1>. Idempotent via data-sos marker.
`--check` verifies without writing.
"""
from __future__ import annotations

import html
import re
import sys
import zlib
from pathlib import Path

import product_rich_results as rr

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
MARK = "guide-links-2026-11-17"
BLOCK = re.compile(rf'<section[^>]*data-sos="{MARK}"[^>]*>.*?</section>\s*', re.S)
GUIDE_SLUG = re.compile(r'href="(?:https://saveonsub\.com)?(?:(?:\.\./)+|/)blog/([a-z0-9-]+)')

ORDER_MARK = "guide-order-line-2026-12-30"
ORDER_BLOCK = re.compile(rf'<p[^>]*data-sos="{ORDER_MARK}"[^>]*>.*?</p>\n?', re.S)
# Bangla guide about one product -> that product. The line is staged only while we sell it.
ORDER_GUIDES = {
    "bangladeshe-netflix-plan-kivabe-bechhe-neben": "netflix",
    "capcut-pro-dam-bangladesh": "capcut-pro",
    "claude-pro-bangladesh-kivabe-kinben": "claude-pro",
    "coursera-plus-dam-bangladesh": "coursera-plus",
    "deepseek-free-naki-api-bangla-guide": "deepseek",
    "descript-dam-bangladesh": "descript",
    "elevenlabs-dam-bangladesh": "elevenlabs",
    "envato-elements-dam-bangladesh": "envato-elements",
    "google-ai-plans-bangladesh-guide": "google-ai-pro",
    "grok-supergrok-bangladesh-guide": "supergrok",
    "perplexity-free-naki-pro-bangla-guide": "perplexity-pro",
    "quillbot-premium-dam-bangladesh": "quillbot",
}

# topic -> keywords found in the guide slug
TOPICS = {
    "chatgpt": ("chatgpt",), "claude": ("claude",), "google": ("gemini", "google-ai"),
    "grok": ("grok",), "deepseek": ("deepseek",), "canva": ("canva",),
    "image": ("midjourney",), "video": ("video", "capcut"), "stream": ("netflix",),
    "money": ("bkash", "kenar-age", "bangladesh-theke", "renewal", "shared", "parthokko", "sourc"),
    "learn": ("student", "porashona", "prompt", "shikhte", "coursera", "free-ai"),
}
GENERIC = ["shared-personal-official-plan-parthokko-bangla", "how-to-pay-for-ai-tools-with-bkash",
           "ai-subscription-kenar-age-7ti-proshno", "shared-vs-personal-ai-subscriptions-honest-guide",
           "how-we-source-subscriptions-transparency", "bangladesh-theke-ai-subscription-kivabe-kinben",
           "ai-subscription-renewal-cancel-checklist-bangla"]
# product id fragment -> topics
PRODUCT_TOPICS = [
    ("chatgpt", ["chatgpt"]), ("claude", ["claude"]), ("google-ai", ["google"]), ("gemini", ["google"]),
    ("grok", ["grok"]), ("deepseek", ["deepseek"]), ("canva", ["canva"]),
    ("midjourney", ["image"]), ("leonardo", ["image"]), ("ideogram", ["image"]),
    ("netflix", ["stream"]), ("spotify", ["stream"]), ("youtube", ["stream"]), ("prime", ["stream"]),
    ("hoichoi", ["stream"]), ("capcut", ["video"]), ("invideo", ["video"]), ("runway", ["video"]),
    ("kling", ["video"]), ("heygen", ["video"]), ("synthesia", ["video"]), ("descript", ["video"]),
]


def text(frag: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", frag))).strip()


def guides() -> dict[str, str]:
    out = {}
    for f in sorted((SITE / "blog").glob("*.html")):
        if f.stem == "index":
            continue
        m = re.search(r"<h1[^>]*>(.*?)</h1>", f.read_text(encoding="utf-8"), re.S)
        if m and text(m.group(1)):
            out[f.stem] = text(m.group(1))
    return out


def languages() -> dict[str, str]:
    """Guide slug -> "bn" or "en", from the guide's own <html lang>."""
    out = {}
    for f in sorted((SITE / "blog").glob("*.html")):
        m = re.search(r'<html lang="([a-z]+)', f.read_text(encoding="utf-8"))
        out[f.stem] = "bn" if m and m.group(1) == "bn" else "en"
    return out


def same_language(g: dict[str, str], langs: dict[str, str], lang: str) -> dict[str, str]:
    return {s: h for s, h in g.items() if langs.get(s, "en") == lang}


def has_guide_in(t: str, langs: dict[str, str], lang: str) -> bool:
    """True if the page already links at least one guide written in `lang`."""
    return any(langs.get(s) == lang for s in GUIDE_SLUG.findall(t))


def topics_of(slug: str) -> set[str]:
    return {t for t, keys in TOPICS.items() if any(k in slug for k in keys)}


def topical(want: set[str], exclude: str, g: dict[str, str]) -> list[str]:
    """Guides sharing a topic with `want`, best overlap first."""
    return sorted((s for s in g if s != exclude and want & topics_of(s)),
                  key=lambda s: (-len(want & topics_of(s)), s))


def pick(want: set[str], exclude: str, g: dict[str, str], n: int, seed: str = "") -> list[str]:
    chosen = topical(want, exclude, g)[:n]
    off = zlib.crc32((seed or exclude).encode()) % len(GENERIC)
    for s in GENERIC[off:] + GENERIC[:off]:
        if len(chosen) >= n:
            break
        if s in g and s != exclude and s not in chosen:
            chosen.append(s)
    return chosen


def section(slugs: list[str], g: dict[str, str], bn: bool, langs: dict[str, str] | None = None) -> str:
    head = "আরও গাইড" if bn else "Related guides"
    page_lang = "bn" if bn else "en"
    items = "".join(
        f'<li><a href="/blog/{s}"'
        + (f' lang="{langs[s]}"' if langs and langs.get(s, page_lang) != page_lang else "")
        + f'>{html.escape(g[s])}</a></li>'
        for s in slugs)
    return (f'<section data-sos="{MARK}" class="related-guides"><h2 class="mt3" style="font-size:22px">{head}</h2>'
            f'<ul style="line-height:1.9;padding-left:20px">{items}</ul></section>\n')


def insert(t: str, sec: str) -> str:
    i = t.rfind("</div></main>")
    if i == -1:
        i = t.rfind("</main>")
    return t[:i] + sec + t[i:] if i != -1 else t


def order_line(pid: str, name: str) -> str:
    """No amount and no store name: the guides carry only the provider's facts (bangla_guides.FORBIDDEN)."""
    n = html.escape(name)
    return (f'<p class="notice mt2" data-sos="{ORDER_MARK}"><b>{n} নিতে চান?</b> '
            f'আমাদের প্ল্যান, টাকায় দাম আর বিকাশ, নগদ বা রকেটে অর্ডারের নিয়ম '
            f'<a href="../bn/p/{pid}">{n}-এর পাতায়</a> আছে।</p>\n')


def add_order_line(t: str, pid: str, name: str) -> str:
    """After the guide's first table, where the reader has just compared the plans."""
    t = ORDER_BLOCK.sub("", t)
    end = "</table></div>"
    i = t.find(end)
    if i < 0:
        raise SystemExit(f"[guide-links] no table to place the {pid} order line after")
    i += len(end)
    if t[i:i + 1] == "\n":
        i += 1
    return t[:i] + order_line(pid, name) + t[i:]


def on_sale() -> dict[str, str]:
    """Product id -> name for products with at least one priced plan that has a Bangla page."""
    return {pid: rr.clean_name(p["name"]) for pid, p in rr.priced(rr.load_catalog(SITE)).items()
            if (SITE / "bn" / "p" / f"{pid}.html").exists()}


def stage_order_lines(names: dict[str, str]) -> int:
    n = 0
    for slug, pid in ORDER_GUIDES.items():
        f = SITE / "blog" / f"{slug}.html"
        if not f.exists():
            continue
        old = f.read_text(encoding="utf-8")
        new = add_order_line(old, pid, names[pid]) if pid in names else ORDER_BLOCK.sub("", old)
        if new != old:
            f.write_text(new, encoding="utf-8")
        n += pid in names
    return n


def run() -> int:
    g = guides()
    langs = languages()
    n_blog = n_prod = 0
    for f in sorted((SITE / "blog").glob("*.html")):
        if f.stem == "index":
            continue
        t = BLOCK.sub("", f.read_text(encoding="utf-8"))
        have = {m.split("/")[-1].removesuffix(".html") for m in re.findall(r'href="([^"#?]+)"', t)} & set(g)
        if len(have - {f.stem}) >= 2:
            continue
        lang = langs.get(f.stem, "en")
        # Topic beats language: same-topic guides (own language first, then the
        # other language) come before generic guides, so a Bangla Netflix guide
        # links the English Netflix guide before general AI-subscription guides.
        want, same = topics_of(f.stem), same_language(g, langs, lang)
        slugs: list[str] = []
        for s in (topical(want, f.stem, same) + topical(want, f.stem, g)
                  + pick(want, f.stem, same, 4) + pick(want, f.stem, g, 4)):
            if s not in slugs and len(slugs) < 4:
                slugs.append(s)
        if slugs:
            f.write_text(insert(t, section(slugs, g, lang == "bn", langs)), encoding="utf-8")
            n_blog += 1
    for base, bn in ((SITE / "p", False), (SITE / "bn" / "p", True)):
        for f in sorted(base.glob("*.html")):
            t = BLOCK.sub("", f.read_text(encoding="utf-8"))
            lang = "bn" if bn else "en"
            # A page that already links a guide in its own language keeps its links.
            # (EN product pages used to carry only Bangla guide lists, and BN pages
            # only English ones, so the reader's own-language guide was missing.)
            if has_guide_in(t, langs, lang):
                f.write_text(t, encoding="utf-8")
                continue
            want = set()
            for frag, tops in PRODUCT_TOPICS:
                if frag in f.stem:
                    want |= set(tops)
            slugs = pick(want, "", same_language(g, langs, lang), 3, f.stem)
            if slugs:
                f.write_text(insert(t, section(slugs, g, bn, langs)), encoding="utf-8")
                n_prod += 1
    print(f"[guide-links] PASS — related-guide blocks on {n_blog} guides and {n_prod} product pages")
    return 0


def check_order_lines(names: dict[str, str]) -> int:
    for slug, pid in ORDER_GUIDES.items():
        f = SITE / "blog" / f"{slug}.html"
        if f.exists() and len(ORDER_BLOCK.findall(f.read_text(encoding="utf-8"))) != (pid in names):
            print(f"[guide-links] FAIL — order line on {slug} does not match whether {pid} is on sale")
            return 1
    return 0


def check() -> int:
    n = sum(1 for f in (SITE / "blog").glob("*.html") if BLOCK.search(f.read_text(encoding="utf-8")))
    m = sum(1 for d in (SITE / "p", SITE / "bn" / "p") for f in d.glob("*.html") if BLOCK.search(f.read_text(encoding="utf-8")))
    if n < 20 or m < 60:
        print(f"[guide-links] FAIL — blocks on {n} guides, {m} product pages")
        return 1
    print(f"[guide-links] PASS — blocks on {n} guides, {m} product pages")
    return 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        raise SystemExit(check() or check_order_lines(on_sale()))
    selling = on_sale()
    print(f"[guide-links] order line on {stage_order_lines(selling)} single-product guides")
    raise SystemExit(run() or check_order_lines(selling))
