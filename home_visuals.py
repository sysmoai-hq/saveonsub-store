#!/usr/bin/env python3
"""Home visuals for the staged site (build step, after store_ux_polish.py). Cohort 1: EN and BN home only.

The home pages already carry the aurora, the neural hero, the product rail and the facts band. This step
adds drawn graphics and motion around them, harmonised with that look (same pill/h2/wrap structure, same
teal palette), and reuses the existing scroll-reveal in ``assets/app.js``:

1. "Read the label" (new section before the categories): an animated plan label whose stub cycles through
   the access types, next to a legend of those types. The names come from the governed helper
   ``commercial_truth_v2.access_label``; the sentence under each name only restates that the method is
   confirmed in writing before payment (live text on this page and on every product page).
   Shared accounts are never shown: none is sold.
2. "How it works": one drawn pictogram above each of the four existing steps (the step text is untouched).
3. "From scattered to clear" (new section before "Why order"): six code-made illustrations of a fictional
   person, each with its caption, and one small note that the person is fictional and this is not a review.

Nothing here adds or changes a price, offer, link, URL, title, description, canonical, hreflang, heading of
the page, structured data or claim. Motion stops under ``prefers-reduced-motion`` (CSS) and without JavaScript
everything is simply visible. Graphics have fixed sizes, so there is no layout shift. ``--check`` only verifies.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

from commercial_truth_v2 import access_label

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
MARK = "home-visuals-2026-12-02"
HOMES = {"index.html": False, "bn.html": True}
SCENES = [f"assets/home-story/scene-{n}.svg" for n in range(1, 7)]

TEXT = {
    False: {
        "eyebrow": "READ THE LABEL",
        "title": "Every plan says how access works",
        "intro": "The stub on each plan label names the access type. The exact activation method is confirmed in writing before you pay.",
        "confirm": "Confirmed in writing before payment.",
        "ask_title": "Price on request",
        "ask_text": "A dashed label means no fixed price is published. Ask first.",
        "s_eyebrow": "A SHORT STORY",
        "s_title": "From scattered to clear",
        "s_label": "Illustrated story, six pictures",
        "note": "The person in these pictures is fictional, not a customer, and this is not a review.",
        "scenes": ["Scattered. Too many tabs, too many plans.",
                   "Unsure. A friend warned her about hidden catches.",
                   "Clarity. A label says how access works.",
                   "Ask. A real person confirms it in writing.",
                   "Pay and receive. A simple local payment, then the next step.",
                   "Calm. One plan that fits, and time for the work."],
    },
    True: {
        "eyebrow": "লেবেল পড়ুন",
        "title": "প্রতিটি প্ল্যানে লেখা থাকে অ্যাক্সেস কীভাবে কাজ করে",
        "intro": "প্রতিটি প্ল্যান লেবেলের বাঁ পাশের অংশে অ্যাক্সেস টাইপ লেখা থাকে। পেমেন্টের আগে সঠিক অ্যাক্টিভেশন পদ্ধতি লিখিতভাবে নিশ্চিত করা হয়।",
        "confirm": "পেমেন্টের আগে লিখিতভাবে নিশ্চিত করা হয়।",
        "ask_title": "দাম জিজ্ঞেস করুন",
        "ask_text": "ড্যাশ-দেওয়া লেবেল মানে নির্দিষ্ট দাম প্রকাশ করা হয়নি। আগে জিজ্ঞেস করুন।",
        "s_eyebrow": "ছোট একটি গল্প",
        "s_title": "এলোমেলো থেকে পরিষ্কার",
        "s_label": "ছবির গল্প, ছয়টি ছবি",
        "note": "ছবির এই চরিত্রটি কাল্পনিক; তিনি কোনো গ্রাহক নন, আর এটি কোনো রিভিউ নয়।",
        "scenes": ["এলোমেলো। অনেক ট্যাব, অনেক প্ল্যান।",
                   "দ্বিধা। এক বন্ধু লুকানো শর্তের কথা বলে সাবধান করেছিল।",
                   "পরিষ্কার। লেবেলে লেখা, অ্যাক্সেস কীভাবে কাজ করে।",
                   "জিজ্ঞাসা। একজন মানুষ লিখিতভাবে নিশ্চিত করেন।",
                   "পেমেন্ট ও প্রাপ্তি। সহজ স্থানীয় পেমেন্ট, তারপর পরের ধাপ।",
                   "স্বস্তি। মানানসই একটি প্ল্যান, আর কাজের জন্য সময়।"],
    },
}

# Four drawn pictograms, one per existing step. `pathLength="1"` lets CSS draw each stroke in.
_SVG = ('<svg class="hv-ico" viewBox="0 0 48 48" width="44" height="44" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{}</svg>')
STEP_ICONS = [
    # 1 pick the product: a grid of plans, one chosen, with a pointer
    _SVG.format('<rect class="dr" pathLength="1" x="5" y="5" width="16" height="16" rx="3"/>'
                '<rect class="dr" pathLength="1" x="27" y="5" width="16" height="16" rx="3"/>'
                '<rect class="dr" pathLength="1" x="5" y="27" width="16" height="16" rx="3"/>'
                '<rect class="dr hv-chosen" pathLength="1" x="27" y="27" width="16" height="16" rx="3"/>'
                '<path class="dr" pathLength="1" d="m33 31 0 8 2.6-2.2 2 3.4 2-1.1-2-3.4 3.4-.4z"/>'),
    # 2 confirm access: a plan label with its stub
    _SVG.format('<rect class="dr" pathLength="1" x="4" y="10" width="40" height="28" rx="4"/>'
                '<path class="dr" pathLength="1" d="M17 10v28"/>'
                '<path class="dr hv-stub" pathLength="1" d="M8.5 18h4M8.5 24h4M8.5 30h4"/>'
                '<path class="dr" pathLength="1" d="M23 19h15M23 25h11M23 31h7"/>'),
    # 3 confirm the price: a price tag with a check (no figures drawn)
    _SVG.format('<path class="dr" pathLength="1" d="M5 24.5V8a3 3 0 0 1 3-3h16.5a3 3 0 0 1 2.1.9l16 16a3 3 0 0 1 0 4.2L28.2 42.6a3 3 0 0 1-4.2 0L5.9 26.6A3 3 0 0 1 5 24.5z"/>'
                '<circle class="dr" pathLength="1" cx="14" cy="14" r="2.4"/>'
                '<path class="dr hv-check" pathLength="1" d="m20 27 4.5 4.5 9.5-10"/>'),
    # 4 pay after confirmation: a phone with a confirmed payment
    _SVG.format('<rect class="dr" pathLength="1" x="13" y="3.5" width="22" height="41" rx="5"/>'
                '<path class="dr" pathLength="1" d="M21 8h6"/>'
                '<circle class="dr" pathLength="1" cx="24" cy="26" r="7.5"/>'
                '<path class="dr hv-check" pathLength="1" d="m20.5 26 2.4 2.4 4.7-5"/>'),
]

# The animated demo label: the stub crossfades through the access types (CSS only, 12 s loop).
DEMO = (
    '<svg class="hv-demo" viewBox="0 0 360 170" role="presentation" aria-hidden="true" focusable="false">'
    '<rect x="2" y="2" width="356" height="166" rx="14" class="hv-card"/>'
    '<g class="hv-stubs">'
    '<path class="hv-s hv-s1" d="M2 16a14 14 0 0 1 14-14h58v166H16A14 14 0 0 1 2 154z"/>'
    '<g class="hv-s hv-s2"><path d="M2 16a14 14 0 0 1 14-14h58v166H16A14 14 0 0 1 2 154z" class="hv-band-base"/>'
    '<path d="M2 26h72M2 44h72M2 62h72M2 80h72M2 98h72M2 116h72M2 134h72M2 152h72" class="hv-bands"/></g>'
    '<path class="hv-s hv-s3" d="M2 16a14 14 0 0 1 14-14h58v166H16A14 14 0 0 1 2 154z"/>'
    '<path class="hv-s hv-s4" d="M2 16a14 14 0 0 1 14-14h58v166H16A14 14 0 0 1 2 154z"/>'
    '</g>'
    '<circle cx="38" cy="26" r="6" class="hv-hole"/>'
    '<path d="M74 2v166" class="hv-perf"/>'
    '<rect x="98" y="30" width="150" height="14" rx="7" class="hv-bar hv-bar1"/>'
    '<rect x="98" y="58" width="210" height="9" rx="4.5" class="hv-bar"/>'
    '<rect x="98" y="76" width="176" height="9" rx="4.5" class="hv-bar"/>'
    '<rect x="98" y="118" width="92" height="26" rx="6" class="hv-bar hv-slot"/>'
    '<rect x="206" y="118" width="102" height="26" rx="13" class="hv-cta"/>'
    '</svg>'
)


def stub_class(access: str) -> str:
    low = access.lower()
    if "team" in low or "টিম" in access:
        return "st-team"
    if low.startswith("official") or access.startswith("অফিসিয়াল"):
        return "st-official"
    return "st-personal"


def legend_section(bn: bool) -> str:
    t = TEXT[bn]
    items = []
    for i, kind in enumerate(("personal", "team", "official")):
        name = access_label({"type": kind}, bn)
        items.append(f'<li style="--i:{i}"><span class="hv-mini {stub_class(name)}" aria-hidden="true"></span>'
                     f'<div><b>{html.escape(name)}</b><span>{html.escape(t["confirm"])}</span></div></li>')
    items.append(f'<li style="--i:3"><span class="hv-mini st-ask" aria-hidden="true"></span>'
                 f'<div><b>{html.escape(t["ask_title"])}</b><span>{html.escape(t["ask_text"])}</span></div></li>')
    return (f'<section class="hv-band hv-legend-sec" data-sos="{MARK}"><div class="wrap">'
            f'<span class="pill">{html.escape(t["eyebrow"])}</span><h2>{html.escape(t["title"])}</h2>'
            f'<p class="hv-lead">{html.escape(t["intro"])}</p>'
            f'<div class="hv-legend-grid mt3"><div class="hv-demo-wrap">{DEMO}</div>'
            f'<ul class="hv-legend">{"".join(items)}</ul></div></div></section>\n')


def story_section(bn: bool) -> str:
    t = TEXT[bn]
    # the pictures are decorative (alt=""): each caption is the figure's accessible text
    lis = "".join(
        f'<li class="hv-card-li"><figure class="hv-fg"><div class="hv-fig">'
        f'<img src="/{src}" width="320" height="240" loading="lazy" decoding="async" alt=""></div>'
        f'<figcaption>{html.escape(caption)}</figcaption></figure></li>'
        for src, caption in zip(SCENES, t["scenes"]))
    return (f'<section class="hv-band hv-story-sec" data-sos="{MARK}"><div class="wrap">'
            f'<span class="pill">{html.escape(t["s_eyebrow"])}</span><h2>{html.escape(t["s_title"])}</h2>'
            f'<ol class="hv-story mt3" tabindex="0" aria-label="{html.escape(t["s_label"])}" aria-describedby="hv-story-note">{lis}</ol>'
            f'<p class="hv-note" id="hv-story-note">{html.escape(t["note"])}</p></div></section>\n')


def section_start(text: str, needle: str) -> int:
    """Start offset of the <section> that contains the first `needle`; -1 when missing."""
    at = text.find(needle)
    return text.rfind("<section", 0, at) if at >= 0 else -1


def add_icons(text: str) -> str | None:
    """Put one pictogram at the top of each of the four steps. None when the step markup is not as expected."""
    start = text.find('<div class="steps')
    if start < 0:
        return None
    end = text.find("</section>", start)
    block = text[start:end]
    if block.count('<div class="step">') != 4:
        return None
    parts = block.split('<div class="step">')
    out = parts[0]
    for icon, rest in zip(STEP_ICONS, parts[1:]):
        out += f'<div class="step" data-hv>{icon}' + rest
    return text[:start] + out + text[end:]


def apply(text: str, rel: str) -> str:
    """Return the page with the visuals added; the unchanged page when already applied; raise on a missing anchor."""
    if MARK in text:
        return text
    bn = HOMES[rel]
    cat = section_start(text, 'class="cattile"')
    why = section_start(text, 'class="whyg')
    if cat < 0 or why < 0 or why < cat:
        raise ValueError(f"{rel}: category or why-section anchor not found")
    iconed = add_icons(text)
    if iconed is None:
        raise ValueError(f"{rel}: expected exactly four .step blocks")
    text = iconed
    # recompute after the icon insertion (offsets moved); the why-section comes later, so insert it first
    why = section_start(text, 'class="whyg')
    text = text[:why] + story_section(bn) + text[why:]
    cat = section_start(text, 'class="cattile"')
    return text[:cat] + legend_section(bn) + text[cat:]


def verify(text: str, rel: str) -> list[str]:
    errs = []
    if text.count(f'data-sos="{MARK}"') != 2:
        errs.append(f"{rel}: expected the legend and the story section once each")
    if text.count("data-hv>") != 4 or text.count('class="hv-ico"') != 4:
        errs.append(f"{rel}: expected four step pictograms")
    if text.count("<figure") != 6 or text.count("<figcaption>") != 6 or "{{" in text:
        errs.append(f"{rel}: expected six captioned story figures, or a placeholder reached the page")
    if 'class="hv-tag"' in text or 'id="hv-story-note"' not in text:
        errs.append(f"{rel}: the picture tag must be gone and the fictional-person note present")
    if re.search(r"(?i)shared|শেয়ার্ড", text[text.find('class="hv-legend"'):text.find('class="hv-legend"') + 900]):
        errs.append(f"{rel}: a shared access type must never appear in the legend")
    return errs


def main(argv: list[str]) -> int:
    check = "--check" in argv
    if not SITE.is_dir():
        print("[home-visuals] FAIL — _site missing; run build_site.py")
        return 1
    errors, changed = [], 0
    for rel in HOMES:
        path = SITE / rel
        if not path.is_file():
            errors.append(f"{rel}: not staged")
            continue
        text = path.read_text(encoding="utf-8")
        if not check:
            try:
                new = apply(text, rel)
            except ValueError as exc:
                errors.append(str(exc))
                continue
            if new != text:
                path.write_text(new, encoding="utf-8")
                changed += 1
            text = new
        errors += verify(text, rel)
    for src in SCENES:
        if not (SITE / src).is_file():
            errors.append(f"{src}: illustration not staged")
    if errors:
        for item in errors[:20]:
            print(f"[home-visuals] FAIL — {item}")
        return 1
    print(f"[home-visuals] PASS — {'checked' if check else f'{changed} home page(s) updated'}; legend, step pictograms and story added (no price, link or claim touched)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
