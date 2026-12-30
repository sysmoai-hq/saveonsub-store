#!/usr/bin/env python3
"""Stage /prices and /bn/prices: every CEO-approved plan on one page (build step).

Runs after product_rich_results.py and before hold_content_price_guard.py.
Plans come only from the staged governed catalog (_site/assets/catalog.js),
so no price can appear here that is not in the pricebook. Each product is a
listing card (<div class="pcard">) whose prices precede its product link, the
shape hold_content_price_guard already accepts for listing cards: a price is
kept only when it is approved for the product the card links to.

Also adds the pages to sitemap.xml and links each priced product page to them.
`--check` re-verifies without writing.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

import product_rich_results as rr

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
BASE = rr.BASE
MARK = "prices-page-2026-11-06"


# Display-only Bangla for /bn/prices (catalog labels stay English everywhere else).
BN_CAT = {"AI Assistants": "AI অ্যাসিস্ট্যান্ট", "AI Image & Design": "AI ইমেজ ও ডিজাইন", "AI Video": "AI ভিডিও",
          "AI Voice & Music": "AI ভয়েস ও মিউজিক", "AI Code & Dev": "AI কোড ও ডেভ", "AI Writing": "AI লেখালেখি",
          "Workspace & Productivity": "ওয়ার্কস্পেস ও প্রোডাক্টিভিটি", "Entertainment": "বিনোদন",
          "Education & Career": "শিক্ষা ও ক্যারিয়ার", "VPN & Security": "VPN ও সিকিউরিটি", "Bundles": "বান্ডেল",
          "BD Lifestyle": "বাংলাদেশ লাইফস্টাইল", "Other": "অন্যান্য"}
BN_WORDS = [(r"\(your email\)", "(আপনার ইমেইল)"), (r"\(your Gmail\)", "(আপনার জিমেইল)"),
            (r"\(your login\)", "(আপনার লগইন)"), (r"\(own account\)", "(নিজের অ্যাকাউন্ট)"),
            (r"\bShared\b", "শেয়ার্ড"), (r"\bPersonal\b", "পার্সোনাল"), (r"\bPremium\b", "প্রিমিয়াম"),
            (r"\bStarter\b", "স্টার্টার"), (r"\bTeam [Ss]eat\b", "টিম সিট"), (r"\bseats?\b", "সিট"),
            (r"\busers\b", "জন"), (r"\bmax\b", "সর্বোচ্চ"), (r"\(budget\)", "(বাজেট)")]


def bn_label(label: str) -> str:
    for pat, rep in BN_WORDS:
        label = re.sub(pat, rep, label)
    return label


def card(pid: str, p: dict, bn: bool) -> str:
    rows = "".join(
        f'<div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;padding:6px 0;'
        f'border-top:1px solid var(--line,rgba(127,127,127,.2))"><span>{rr.esc(bn_label(pl.get("label", "Plan")) if bn else pl.get("label", "Plan"))}'
        f'<br><small style="color:var(--muted)">{rr.access_text(pl, bn)}</small></span>'
        f'<div class="price">{rr.price_text(pl, bn)}</div></div>'
        for pl in p["plans"])
    more = "বিস্তারিত ও অর্ডার" if bn else "Details and order"
    return (f'<div class="pcard"><h3 style="font-size:17px;margin:0 0 4px">{rr.esc(rr.clean_name(p["name"]))}</h3>'
            f'{rows}<div class="ctas"><a class="btn btn-ghost btn-sm" href="p/{pid}">{more}</a></div></div>')


WA = "8801305869242"
WA_TEXT = {False: "Hi! I want to order from the price list. Product and plan: ",
           True: "আসসালামু আলাইকুম। প্রাইস লিস্ট থেকে অর্ডার করতে চাই। প্রোডাক্ট ও প্ল্যান: "}

# The questions a buyer (or an AI assistant answering one) still has after reading a price.
# No amounts, no delivery time, no refund promise: those live on the pages linked here.
ORDER_STEPS = {
    False: [("Pick a plan", "Open the product from the list and check the plan name and access type."),
            ("Confirm on WhatsApp", "We confirm the plan, access method and delivery time in writing."),
            ("Pay in taka", "Send by bKash, Nagad or Rocket and share the transaction ID."),
            ("We verify, then activate", "Activation starts after we verify the incoming payment.")],
    True: [("প্ল্যান বাছুন", "তালিকা থেকে প্রোডাক্ট খুলে প্ল্যানের নাম ও অ্যাক্সেস টাইপ দেখুন।"),
           ("WhatsApp-এ নিশ্চিত করুন", "প্ল্যান, অ্যাক্সেস পদ্ধতি ও ডেলিভারির সময় আমরা লিখে জানাই।"),
           ("টাকায় পেমেন্ট", "বিকাশ, নগদ বা রকেটে পাঠিয়ে ট্রানজ্যাকশন আইডি দিন।"),
           ("আমরা যাচাই করে চালু করি", "পেমেন্ট এসেছে তা যাচাইয়ের পর অ্যাক্টিভেশন শুরু হয়।")]}
QUESTIONS = {
    False: [("Do I need an international card?",
             "No. You pay in taka by bKash, Nagad or Rocket. The price in this list is what you pay us, with no separate VAT or card fee."),
            ("Why can the taka price be higher than the provider's dollar price?",
             "Most providers charge an international card in dollars. Card payments to foreign digital services also carry 15% VAT in Bangladesh, plus bank and dollar-rate charges. Our price covers those and help with activation."),
            ("Whose account is the subscription on?",
             "A plan marked customer-specific is for one customer. A team plan is a seat in a team workspace. The exact access method is confirmed in writing before you pay."),
            ("Does it renew by itself?",
             "No. SaveOnSub does not charge you again automatically. Message us when you want to renew.")],
    True: [("আন্তর্জাতিক কার্ড লাগবে?",
            "না। বিকাশ, নগদ বা রকেটে টাকায় পেমেন্ট করবেন। তালিকার দামটাই আমাদের দেবেন, আলাদা ভ্যাট বা কার্ড ফি নেই।"),
           ("টাকার দাম প্রোভাইডারের ডলারের দামের চেয়ে বেশি হতে পারে কেন?",
            "বেশির ভাগ প্রোভাইডার আন্তর্জাতিক কার্ডে ডলারে টাকা নেয়। বাংলাদেশে বিদেশি ডিজিটাল সার্ভিসে কার্ড পেমেন্টে ১৫% ভ্যাট, ব্যাংকের চার্জ আর ডলার রেটের খরচও যোগ হয়। আমাদের দামে এগুলো আর চালু করার সহায়তা ধরা আছে।"),
           ("সাবস্ক্রিপশনটা কার অ্যাকাউন্টে হবে?",
            "কাস্টমার-নির্দিষ্ট লেখা প্ল্যান একজন কাস্টমারের জন্য। টিম প্ল্যান মানে টিম ওয়ার্কস্পেসের একটি সিট। অ্যাক্সেস পদ্ধতি পেমেন্টের আগে লিখে নিশ্চিত করা হয়।"),
           ("নিজে নিজে নবায়ন হয়ে টাকা কাটবে?",
            "না। SaveOnSub আপনার কাছ থেকে নিজে নিজে আবার টাকা নেয় না। নবায়ন করতে চাইলে আমাদের জানাবেন।")]}


def cat_id(cat: str) -> str:
    return "cat-" + re.sub(r"[^a-z0-9]+", "-", cat.lower()).strip("-")


def order_block(bn: bool) -> str:
    """How to order, the usual questions and the WhatsApp button, after the last price."""
    h_steps, h_q = ("এই তালিকা থেকে অর্ডার করবেন যেভাবে", "দাম নিয়ে সাধারণ প্রশ্ন") if bn else \
                   ("How to order from this list", "Common questions about these prices")
    steps = "".join(f"<li><b>{rr.esc(a)}:</b> {rr.esc(b)}</li>" for a, b in ORDER_STEPS[bn])
    qs = "".join(f'<h3 style="font-size:17px;margin:14px 0 4px">{rr.esc(q)}</h3><p>{rr.esc(a)}</p>' for q, a in QUESTIONS[bn])
    wa = f"https://wa.me/{WA}?text={quote(WA_TEXT[bn], safe='')}"
    if bn:
        links = '<a href="how-to-order">অর্ডারের নিয়ম</a> · <a href="refund">রিফান্ড নীতি</a> · <a href="warranty">সাপোর্ট শর্ত</a>'
        button = "WhatsApp-এ অর্ডার করুন"
    else:
        links = '<a href="how-to-order">How to order</a> · <a href="refund">Refund policy</a> · <a href="warranty">Support terms</a>'
        button = "Order on WhatsApp"
    return (f'<section id="how-to-order" class="mt3"><h2 style="font-size:20px">{h_steps}</h2><ol style="line-height:1.9;padding-left:20px">{steps}</ol>'
            f'<p><a class="btn btn-primary" href="{wa}" target="_blank" rel="noopener">{button}</a></p><p>{links}</p></section>'
            f'<section class="mt3"><h2 style="font-size:20px">{h_q}</h2>{qs}</section>')


def access_note(products: dict[str, dict], bn: bool) -> str:
    """The shared-account warning belongs on the list only while the list has a shared plan."""
    kinds = {pl.get("type") for p in products.values() for pl in p["plans"]}
    if "shared" in kinds:
        return ("শেয়ার্ড প্ল্যানে একাধিক ব্যবহারকারী একই অ্যাকাউন্ট ব্যবহার করেন; কাজ বা গোপন তথ্যের জন্য "
                "কাস্টমার-নির্দিষ্ট প্ল্যান নিন। " if bn else
                "On a shared plan several people use one account; choose a customer-specific plan for work or "
                "private data. ")
    return "প্রতিটি প্ল্যানের পাশে অ্যাক্সেস টাইপ লেখা আছে। " if bn else "Every plan shows its access type. "


def page(template: str, products: dict[str, dict], policy: dict, bn: bool) -> str:
    url = f"{BASE}{'/bn' if bn else ''}/prices"
    latest = max((rr.approved_on(pid, policy) for pid in products), default="")
    n = len(products)
    if bn:
        title = "AI সাবস্ক্রিপশনের দাম বাংলাদেশে — প্রাইস লিস্ট | SAVEONSUB"
        desc = (f"ChatGPT, Gemini, Claude, Canva, Netflix সহ {n}টি সাবস্ক্রিপশনের বর্তমান দাম টাকায়, "
                "অ্যাক্সেস টাইপসহ। বিকাশ, নগদ বা রকেটে পেমেন্ট।")
        h1 = "AI ও ডিজিটাল সাবস্ক্রিপশনের দাম — বাংলাদেশ"
        intro = (f"SaveOnSub-এর সব দাম এক তালিকায় (সর্বশেষ হালনাগাদ {latest})। "
                 f"{access_note(products, bn)}পেমেন্টের আগে WhatsApp-এ চূড়ান্ত দাম নিশ্চিত করা হয়।")
    else:
        title = "AI Subscription Prices in Bangladesh (BDT) | SAVEONSUB"
        desc = (f"Current BDT prices for {n} subscriptions incl. ChatGPT, Gemini, Claude, Canva and Netflix, "
                "with access type. Pay by bKash, Nagad or Rocket.")
        h1 = "AI and digital subscription prices in Bangladesh"
        intro = (f"Every SaveOnSub price in one list (last updated {latest}). "
                 f"{access_note(products, bn)}The final price is confirmed on WhatsApp before payment.")
    by_cat: dict[str, list[str]] = {}
    for pid, p in products.items():
        by_cat.setdefault(p.get("category", "Other"), []).append(card(pid, p, bn))
    sections = "".join(
        f'<h2 class="mt3" id="{cat_id(cat)}" style="font-size:20px">{rr.esc(BN_CAT.get(cat, cat) if bn else cat)}</h2>'
        f'<div class="grid mt2" style="grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px">'
        f'{"".join(cards)}</div>' for cat, cards in by_cat.items())
    jump = " · ".join([f'<a href="#{cat_id(cat)}">{rr.esc(BN_CAT.get(cat, cat) if bn else cat)}</a>' for cat in by_cat]
                      + [f'<a href="#how-to-order">{"অর্ডারের নিয়ম" if bn else "How to order"}</a>'])
    main = (f'<main id="main" data-sos="{MARK}"><div class="wrap" style="padding-top:28px"><h1>{h1}</h1><p>{intro}</p>'
            f'<nav aria-label="{"ক্যাটাগরি" if bn else "Categories"}" style="line-height:2.2">{jump}</nav>'
            f'{sections}{order_block(bn)}</div></main>')
    t = re.sub(r"<main\b.*?</main>", lambda _m: main, template, count=1, flags=re.S)
    t = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', "", t, flags=re.S)
    t = rr.set_title(t, title)
    for attr, name, val in (("name", "description", desc), ("property", "og:title", title),
                            ("property", "og:description", desc), ("property", "og:url", url)):
        t = rr.set_meta(t, attr, name, val)
    t = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', t)
    for lang, href in (("en-bd", "/prices"), ("bn-bd", "/bn/prices"), ("x-default", "/prices")):
        t = re.sub(rf'hreflang="{lang}" href="[^"]*"', f'hreflang="{lang}" href="{BASE}{href}"', t)
    items = [{"@type": "ListItem", "position": i + 1, "url": f"{BASE}{'/bn' if bn else ''}/p/{pid}",
              "name": rr.clean_name(p["name"])} for i, (pid, p) in enumerate(products.items())]
    ld = rr.jsonld({"@context": "https://schema.org", "@type": "ItemList", "@id": url + "#list",
                    "name": title, "numberOfItems": n, "itemListElement": items})
    return t.replace("</head>", ld + "</head>", 1)


def add_sitemap(site: Path, date: str) -> None:
    sm = site / "sitemap.xml"
    s = sm.read_text(encoding="utf-8")
    if f"<loc>{BASE}/prices</loc>" in s:
        return
    alt = "".join(f'<xhtml:link rel="alternate" hreflang="{lang}" href="{BASE}{href}"/>'
                  for lang, href in (("en-bd", "/prices"), ("bn-bd", "/bn/prices"), ("x-default", "/prices")))
    entry = "".join(f"  <url><loc>{BASE}{p}</loc><lastmod>{date}</lastmod><changefreq>weekly</changefreq>"
                    f"<priority>0.9</priority>{alt}</url>\n" for p in ("/prices", "/bn/prices"))
    sm.write_text(s.replace("</urlset>", entry + "</urlset>", 1), encoding="utf-8")


def link_from_products(site: Path, products: dict[str, dict]) -> None:
    for pid in products:
        for path, bn in ((site / "p" / f"{pid}.html", False), (site / "bn" / "p" / f"{pid}.html", True)):
            if not path.exists():
                continue
            t = path.read_text(encoding="utf-8")
            if 'href="../prices"' in t:
                continue
            label = "সব প্রোডাক্টের দাম একসাথে" if bn else "All prices in one list"
            link = f' <a href="../prices" style="font-size:13px">{label} →</a>'
            t = re.sub(r'(<section data-sos="%s" class="quick-answer".*?)(</p></section>)' % rr.MARK,
                       lambda m: m.group(1) + link + m.group(2), t, count=1, flags=re.S)
            path.write_text(t, encoding="utf-8")


def check(site: Path, products: dict[str, dict]) -> list[str]:
    errors = []
    for rel, bn in (("prices.html", False), ("bn/prices.html", True)):
        path = site / rel
        if not path.exists():
            errors.append(f"{rel}: missing")
            continue
        t = path.read_text(encoding="utf-8")
        cards = t.count('class="pcard"')
        if cards != len(products):
            errors.append(f"{rel}: {cards} cards != {len(products)} priced products")
        for m in re.finditer(r'<div class="pcard">(.*?)href="p/([a-z0-9-]+)"', t, re.S):
            allowed = {int(pl["bdt"]) for pl in products.get(m.group(2), {}).get("plans", [])}
            shown = {int(x.replace(",", "")) for x in re.findall(r"৳([\d,]+)", m.group(1))}
            if not shown or shown != allowed:
                errors.append(f"{rel}: {m.group(2)} shows {sorted(shown)} != approved {sorted(allowed)}")
        if t.count('id="how-to-order"') != 1:
            errors.append(f"{rel}: order steps missing")
        ids = set(re.findall(r'\bid="([^"]+)"', t))
        for target in re.findall(r'<a href="#([^"]+)"', t):
            if target not in ids:
                errors.append(f"{rel}: #{target} has no target")
        if f'<link rel="canonical" href="{BASE}{"/bn" if bn else ""}/prices">' not in t:
            errors.append(f"{rel}: canonical")
    sm = (site / "sitemap.xml").read_text(encoding="utf-8")
    for p in ("/prices", "/bn/prices"):
        if f"<loc>{BASE}{p}</loc>" not in sm:
            errors.append(f"sitemap.xml: {p} missing")
    return errors


def main(argv: list[str]) -> int:
    if not (SITE / "assets" / "catalog.js").exists():
        raise SystemExit("[prices-page] _site missing; run the build first")
    policy = json.loads(rr.POLICY.read_text(encoding="utf-8"))
    products = rr.priced(rr.load_catalog(SITE))
    if "--check" not in argv:
        for bn in (False, True):
            src = SITE / ("bn/about.html" if bn else "about.html")
            out = SITE / ("bn/prices.html" if bn else "prices.html")
            out.write_text(page(src.read_text(encoding="utf-8"), products, policy, bn), encoding="utf-8")
        add_sitemap(SITE, max((rr.approved_on(pid, policy) for pid in products), default=""))
        link_from_products(SITE, products)
        print("[prices-page] staged /prices and /bn/prices")
    errors = check(SITE, products)
    if errors:
        print("\n".join(errors[:60]), file=sys.stderr)
        raise SystemExit(f"[prices-page] FAIL — {len(errors)} issue(s)")
    print(f"[prices-page] PASS — {len(products)} product cards per locale, prices == pricebook, sitemap entries present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
