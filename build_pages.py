#!/usr/bin/env python3
"""SAVEONSUB build step 2: catalog.json -> p/<id>.html (49 product pages).
Honest schema: Product+Offer JSON-LD WITHOUT fake aggregateRating (no fabricated reviews).
Run locally: python3 build_pages.py"""
import json, os, html, re, datetime
from templates import nav_en, nav_bn, footer_en, footer_bn

cat = json.load(open('catalog.json'))
rate = cat['meta']['usd_anchor_rate']
tos_meta = cat['meta']['tos_risk_levels']
# apply_pricing_v2.py deliberately pops delivery_slas/warranty from meta —
# "SLA/warranty is always order-specific" is current commercial-truth policy,
# not a removed-by-accident field. Never reconstruct a fixed SLA promise here.
sla_meta = cat['meta'].get('delivery_slas', {})
os.makedirs('p', exist_ok=True)

TOS_LABEL = {"official": "OFFICIAL", "personal": "PERSONAL", "shared-low": "SHARED · LOW RISK", "shared-med": "SHARED · WARRANTY COVERED", "bundle": "BUNDLE", "team": "TEAM / WORKSPACE"}
TOS_CLASS = {"official": "official", "personal": "personal", "shared-low": "shared-low", "shared-med": "shared-med", "bundle": "shared-low", "team": "personal"}

def plan_tos(pl):
    # Pricing-V2-governed plans (apply_pricing_v2.py's public_plan()) carry
    # "type" (personal/team/bundle/service), not the legacy "tos" field.
    return pl.get('tos') or pl.get('type') or 'personal'

def rel_price_html(x):
    # A "People also buy" pick can itself be inquiry-only/HOLD (empty plans).
    # Never invent a price for it either.
    plans = x.get('plans') or []
    if not plans:
        return '<div class="price" style="font-size:13px;color:var(--muted)">Confirm price</div>'
    return f'<div class="price">৳{min(pl["bdt"] for pl in plans):,}</div>'

def esc(s): return html.escape(str(s), quote=True)
def jstr(s): return json.dumps(s, ensure_ascii=False)
# JS string literal safe to embed inside a DOUBLE-quoted HTML attribute.
# jstr() alone emits "..." which terminates the attribute early: the browser
# parsed onclick="cartAdd("id",...)" as onclick='cartAdd(' — a SyntaxError that
# nulled every Add-to-cart handler on all 144 product pages. The browser
# HTML-unescapes attribute values before compiling the handler, so &quot;
# arrives at the JS parser as a real double quote.
def jattr(s): return html.escape(json.dumps(s, ensure_ascii=False), quote=True)
def cslug(c): return re.sub(r'[^a-z0-9]+', '-', c.lower()).strip('-')

products = cat['products']
by_id = {p['id']: p for p in products}

def related(p):
    same = [x for x in products if x['category'] == p['category'] and x['id'] != p['id']][:3]
    if len(same) < 3:
        same += [x for x in products if x['category'] != p['category'] and x['category'] != 'Bundles' and x not in same and x['id'] != p['id']][:3-len(same)]
    return same[:3]

def sla_text(sla_key):
    # delivery_slas was deliberately removed from catalog meta by
    # apply_pricing_v2.py ("SLA/warranty is always order-specific" is current
    # policy) — never reconstruct a fixed timing promise when it's absent.
    return sla_meta.get(sla_key, 'timing confirmed before payment')

def inquiry_page(p):
    # This SKU has no approved plans right now (apply_pricing_v2.py fail-closes
    # unapproved AI products, bundles pending component re-verification, and
    # any SKU pulled off a fixed price for a documented commercial reason —
    # e.g. google-ai-pro, HOLD 2026-10-23). Never invent a price here. This
    # root page is a minimal, structurally valid placeholder: the staged
    # pipeline's commercial_truth_v2.py fully rewrites <main>, <title> and the
    # meta description for every governed product before anything deploys.
    name = p['name'].replace('🎁 ', '')
    title = f"{name} Price in Bangladesh — Confirm Current Price | SAVEONSUB"
    if len(title) > 60: title = f"{name[:30]} — Confirm Price | SAVEONSUB"
    desc = f"{name} in Bangladesh: current price, access type and availability are confirmed on WhatsApp before any payment."
    if len(desc) > 155: desc = desc[:152] + "…"
    speak_ld = {"@context": "https://schema.org", "@type": "WebPage",
        "url": f"https://saveonsub.com/p/{p['id']}.html",
        "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["h1", ".anchor"]}}
    wa = f"https://wa.me/8801305869242?text=" + esc(f"Hi, please confirm the current {name} price, exact tier and access method.")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="https://saveonsub.com/p/{p['id']}.html">
<link rel="alternate" hreflang="en-bd" href="https://saveonsub.com/p/{p['id']}.html">
<link rel="alternate" hreflang="bn-bd" href="https://saveonsub.com/bn/p/{p['id']}.html">
<link rel="alternate" hreflang="x-default" href="https://saveonsub.com/p/{p['id']}.html">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="product"><meta property="og:url" content="https://saveonsub.com/p/{p['id']}.html">
<meta name="theme-color" content="#102634">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link rel="manifest" href="../assets/site.webmanifest">
<link rel="stylesheet" href="../assets/style.css">
<script type="application/ld+json">{json.dumps(speak_ld, ensure_ascii=False)}</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{nav_en("../")}
<main id="main" data-inquiry-only="1"><div class="wrap" style="max-width:880px">
  <div class="crumbs"><a href="../index.html">Home</a> › <a href="../all.html">All Products</a> › {esc(name)}</div>
  <div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap"><span style="font-size:46px">{p['icon']}</span><h1 style="font-size:clamp(26px,4vw,38px)">{esc(name)} — Confirm Current Price</h1></div>
  <p class="sub mt2">The current price for {esc(name)} is confirmed on WhatsApp before any payment. Access type, availability and support terms are shown before you order.</p>
  <div class="ctas mt2"><a class="btn btn-primary btn-sm" href="{wa}" target="_blank" rel="noopener">Confirm current price on WhatsApp</a></div>
</div></main>
<button class="fab fab-wa" onclick="location.href='{wa}'" aria-label="WhatsApp">💬 WhatsApp</button>
{footer_en("../")}
<script src="../assets/catalog.js"></script>
<script src="../assets/app.js"></script>
</body>
</html>"""

def page(p):
    if not p.get('plans'):
        return inquiry_page(p)
    cheapest = min(p['plans'], key=lambda x: x['bdt'])
    official_bdt = round(p['official_usd'] * rate)
    save = max(0, round(100 - cheapest['bdt']/official_bdt*100)) if official_bdt > cheapest['bdt'] else 0
    # Strip emoji prefixes for titles (they waste SERP characters)
    name = p['name'].replace('🎁 ', '')
    import unicodedata as _uc
    name_clean = name
    while name_clean and (_uc.category(name_clean[0]) == 'So' or ord(name_clean[0]) > 255):
        name_clean = name_clean[1:].strip()
    if not name_clean: name_clean = name
    title = f"{name_clean} Price in Bangladesh — ৳{cheapest['bdt']:,} | SAVEONSUB"
    if len(title) > 60: title = f"{name_clean} BD Price — ৳{cheapest['bdt']:,} | SAVEONSUB"
    if len(title) > 60: title = f"{name_clean[:40]} — ৳{cheapest['bdt']:,} | SAVEONSUB"
    desc = f"{name_clean} in Bangladesh from ৳{cheapest['bdt']:,}/{cheapest['duration']} (official reference ~৳{official_bdt:,}). Local BDT payment, {sla_text(cheapest.get('sla'))} delivery for this plan; access and SaveOnSub warranty terms shown on-page."
    if len(desc) > 155: desc = desc[:152] + "…"

    offers = [{"@type": "Offer", "name": pl['label'], "price": pl['bdt'], "priceCurrency": "BDT",
               "availability": "https://schema.org/InStock", "url": f"https://saveonsub.com/p/{p['id']}.html"} for pl in p['plans']]
    product_ld = {"@context": "https://schema.org", "@type": "Product", "sku": f"BD-{p['id'].upper()}", "name": name,
                  "description": desc, "brand": {"@type": "Brand", "name": name.split()[0]},
                  "image": [f"https://saveonsub.com/assets/social/{p['id']}.png"],
                  "category": p['category'],
                  "offers": {"@type": "AggregateOffer", "lowPrice": cheapest['bdt'], "itemCondition": "https://schema.org/NewCondition",
                             "highPrice": max(pl['bdt'] for pl in p['plans']), "priceCurrency": "BDT",
                             "offerCount": len(p['plans']), "offers": offers}}
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": f['q'],
                              "acceptedAnswer": {"@type": "Answer", "text": f['a']}} for f in p['faq']]}
    _cs = cslug(p['category'])
    crumb_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://saveonsub.com/"},
        {"@type": "ListItem", "position": 2, "name": "All Products", "item": "https://saveonsub.com/all.html"},
        {"@type": "ListItem", "position": 3, "name": p['category'], "item": f"https://saveonsub.com/c/{_cs}.html"},
        {"@type": "ListItem", "position": 4, "name": name, "item": f"https://saveonsub.com/p/{p['id']}.html"}]}
    speak_ld = {"@context": "https://schema.org", "@type": "WebPage",
        "url": f"https://saveonsub.com/p/{p['id']}.html",
        "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["h1", ".anchor"]}}

    plans_html = ""
    for pl in p['plans']:
        tos = plan_tos(pl)
        plans_html += f"""
      <div class="pcard" style="flex-direction:row;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px">
        <div><b>{esc(pl['label'])}</b><br>
          <span class="tos {TOS_CLASS[tos]}">{TOS_LABEL[tos]}</span>
          <span style="font-size:12px;color:var(--muted)"> · {esc(pl['duration'])} · delivery {esc(sla_text(pl.get('sla')))}</span></div>
        <div style="display:flex;align-items:center;gap:14px">
          <span style="font-size:22px;font-weight:900;color:var(--green2)">৳{pl['bdt']:,}</span>
          <button class="btn btn-primary btn-sm" onclick="cartAdd({jattr(p['id'])},{jattr(pl['label'])},{pl['bdt']},{jattr(name)})">Add to cart</button>
        </div></div>"""

    tos_notes = "".join(f'<p style="margin-top:6px"><span class="tos {TOS_CLASS[t]}">{TOS_LABEL[t]}</span> <span style="color:var(--muted);font-size:13.5px">{esc(tos_meta.get(t,""))}</span></p>'
                        for t in dict.fromkeys(plan_tos(pl) for pl in p['plans']) if t in tos_meta)

    faq_html = "".join(f"<details{' open' if i==0 else ''}><summary>{esc(f['q'])}</summary><p>{esc(f['a'])}</p></details>" for i, f in enumerate(p['faq']))

    rel_html = "".join(f"""<a class="pcard" href="{x['id']}.html"><span class="icon">{x['icon']}</span><h3>{esc(x['name'].replace('🎁 ',''))}</h3><span class="cat">{esc(x['category'])}</span>{rel_price_html(x)}</a>""" for x in related(p))


    mk = p.get('market', {})
    ours_low = cheapest['bdt']
    if mk.get('surveyed'):
        position = "at or below" if ours_low <= mk['low'] else "within/above"
        market_html = f"""<h2 class="mt3" style="font-size:22px">BD Market Snapshot — {esc(name)}</h2>
  <div class="tbl mt2"><table>
  <tr><th>Reference</th><th>Price</th><th>Notes</th></tr>
  <tr><td>Official list converted at site anchor rate</td><td>~৳{official_bdt:,}/mo</td><td>Verify the current provider price at the official link above</td></tr>
  <tr><td>BD market snapshot</td><td>৳{mk['low']:,} – ৳{mk['high']:,}</td><td>Historical survey; seller access/warranty terms can differ</td></tr>
  <tr style="background:rgba(20,212,184,.07)"><td><b>SAVEONSUB</b></td><td><b>from ৳{ours_low:,}</b></td><td><b>Access type, timing and coverage confirmed in writing before payment</b></td></tr>
  </table></div>
  <p style="font-size:13px;color:var(--muted);margin-top:8px">Last cited snapshot: {esc(mk['who'])} <i>(source: {esc(mk['src'])})</i>. At that snapshot, the current SaveOnSub from-price is {position} the cited range; verify current competitor pricing yourself before buying.</p>"""
    else:
        market_html = f"""<div class="notice mt3" style="font-size:13.5px">📊 <b>Market survey pending for {esc(name)}</b> — we publish competitor ranges only when we've actually verified them. No invented numbers, ever. Seen a better BD price? <a href="https://wa.me/8801305869242?text=Better%20price%20found%20for%20{esc(name)}:%20" style="color:var(--green2)">Tell us</a> — we'll verify and show it here.</div>"""

    contains_html = ""
    if 'contains' in p:
        items = " + ".join(by_id[c]['name'] for c in p['contains'] if c in by_id)
        contains_html = f'<div class="notice green mt2">🎁 <b>Inside this bundle:</b> {esc(items)} — save ৳{p.get("save_bdt",0)} vs buying separately.</div>'

    wa = f"https://wa.me/8801305869242?text=" + esc(f"Hi! I want to order {name} ({cheapest['label']}, ৳{cheapest['bdt']})")

    # ---- SEO: keyword engine ----
    seo = p.get('seo', {})
    kw_all = seo.get('all', p.get('keywords', []))
    meta_keywords = ", ".join(kw_all[:18])
    # crawlable "commonly searched as" block (En + Bangla + translit) — real user queries
    searched_en = seo.get('short_tail', [])[:6] + seo.get('long_tail', [])[:4]
    searched_bn = seo.get('bangla', []) + seo.get('transliteration', [])
    searched_html = ""
    if searched_en or searched_bn:
        chips_en = " · ".join(esc(k) for k in searched_en)
        chips_bn = " · ".join(esc(k) for k in searched_bn)
        searched_html = f"""<h2 class="mt3" style="font-size:20px">Commonly searched as</h2>
  <p style="font-size:13px;color:var(--muted);line-height:1.9">{chips_en}</p>
  {f'<p style="font-size:13px;color:var(--muted);line-height:1.9">{chips_bn}</p>' if chips_bn else ''}
  <p style="font-size:12.5px;color:var(--muted)">However you search it, {esc(name)} in Bangladesh is here from ৳{cheapest['bdt']:,} with bKash/Nagad; timing and coverage confirmed in writing before payment.</p>"""
    # guide cross-links (internal linking)
    GUIDE_LINKS = {
      "AI Video": ("ai-video-tools-price-comparison-bd-2026", "AI video tool price comparison BD"),
      "Entertainment": ("netflix-spotify-youtube-premium-price-bd", "Netflix/Spotify/YouTube BD prices"),
      "Education & Career": ("coursera-vs-youtube-learning-bd", "Coursera vs free YouTube"),
      "AI Code & Dev": ("free-ai-tools-that-beat-paid-bangladesh", "Free AI tools that beat paying"),
      "AI Image & Design": ("midjourney-vs-leonardo-bangladesh", "Midjourney vs Leonardo BD"),
    }
    gl = GUIDE_LINKS.get(p['category'], ("how-we-source-subscriptions-transparency", "How we source subscriptions (is it legal?)"))
    guide_html = f'<div class="notice mt2" style="font-size:13.5px">📖 Related guide: <a href="../blog/{gl[0]}.html" style="color:var(--green2);font-weight:700">{esc(gl[1])} →</a> · <a href="../blog/how-to-pay-for-ai-tools-with-bkash.html" style="color:var(--green2)">How to pay with bKash</a></div>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="keywords" content="{esc(meta_keywords)}">
<link rel="canonical" href="https://saveonsub.com/p/{p['id']}.html">
<link rel="alternate" hreflang="en-bd" href="https://saveonsub.com/p/{p['id']}.html">
<link rel="alternate" hreflang="bn-bd" href="https://saveonsub.com/bn/p/{p['id']}.html">
<link rel="alternate" hreflang="x-default" href="https://saveonsub.com/p/{p['id']}.html">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="product"><meta property="og:url" content="https://saveonsub.com/p/{p['id']}.html">
<meta property="og:locale" content="en_BD"><meta property="og:locale:alternate" content="bn_BD">
<meta name="geo.region" content="BD"><meta name="geo.placename" content="Dhaka">
<meta name="theme-color" content="#102634">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="../assets/apple-touch-icon.png">
<link rel="manifest" href="../assets/site.webmanifest">
<meta property="og:image" content="https://saveonsub.com/assets/social/{p['id']}.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:image" content="https://saveonsub.com/assets/social/{p['id']}.png">
<link rel="stylesheet" href="../assets/style.css">
<script type="application/ld+json">{json.dumps(product_ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(crumb_ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(speak_ld, ensure_ascii=False)}</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{nav_en("../")}
<main id="main"><div class="wrap" style="max-width:880px">
  <div class="crumbs"><a href="../index.html">Home</a> › <a href="../all.html">All Products</a> › <a href="../c/{_cs}.html">{esc(p['category'])}</a> › {esc(name)}</div>
  <div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap">
    <span style="font-size:46px">{p['icon']}</span>
    <div><h1 style="font-size:clamp(26px,4vw,38px)">{esc(name)}</h1>
    <span class="cat" style="font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.6px;font-weight:800"><a href="../c/{_cs}.html" style="color:inherit">{esc(p['category'])}</a></span></div>
  </div>
  <div class="anchor mt2">
    <span class="official">Official: ~৳{official_bdt:,}/mo (${p['official_usd']})</span>
    <span class="ours">From ৳{cheapest['bdt']:,}</span>
    <a href="{esc(p['official_url'])}" target="_blank" rel="noopener nofollow" style="font-size:12.5px;color:var(--muted);text-decoration:underline">verify official ↗</a>
  </div>
  <h2 class="mt3" style="font-size:22px">Choose your plan</h2>
  <div class="grid mt2" style="grid-template-columns:1fr;gap:10px">{plans_html}</div>
  {contains_html}
  {guide_html}
  {market_html}
  <div class="notice mt2"><b>🏷️ What these labels mean (we're honest):</b>{tos_notes}</div>
  <div class="notice green mt2">🛡️ <b>Coverage:</b> Timing and coverage are confirmed in writing before payment.</div>
  <div class="notice mt2" style="font-size:12.5px;color:var(--muted);line-height:1.6"><b>Important Notice:</b> SAVEONSUB is not an official distributor, reseller, or partner of any subscription platform. We provide setup and activation support to help Bangladesh-based users access plans using local payment methods (bKash, Nagad, bank transfer). Account ownership and credential handling depend on the access method, which is disclosed before payment. If we cannot complete activation within the agreed window, you receive a full refund per our refund policy.</div>
  <h2 class="mt3" style="font-size:22px">Questions about {esc(name)}</h2>
  <div class="mt2">{faq_html}</div>
  {searched_html}
  <div class="heroctas mt3">
    <a class="btn btn-wa" href="{wa}">💬 Order {esc(name)} on WhatsApp</a>
    <a class="btn btn-ghost" href="../checkout.html">Go to checkout →</a>
  </div>
  <h2 class="mt3" style="font-size:22px">People also buy</h2>
  <div class="grid g3 mt2">{rel_html}</div>
</div></main>
<button class="fab fab-wa" onclick="location.href='{wa}'" aria-label="WhatsApp">💬 WhatsApp</button>
<a class="fab fab-quiz" href="../quiz.html" aria-label="Find my AI quiz">🧭 Find My AI</a>
{footer_en("../")}
<script src="../assets/catalog.js"></script>
<script src="../assets/app.js"></script>
</body>
</html>"""

count = 0
for p in products:
    # Render first: open(..., 'w') truncates, so a page() exception used to
    # leave a zero-byte committed page behind (p/chatgpt-plus.html).
    html_out = page(p)
    open(f"p/{p['id']}.html", 'w', encoding='utf-8').write(html_out)
    count += 1
print(f"OK: generated {count} product pages in p/")

# ===================== BANGLA PRODUCT PAGES (bn/p/<id>.html) =====================
TOS_LABEL_BN = {"official": "অফিসিয়াল", "personal": "পার্সোনাল অ্যাকাউন্ট",
                "shared-low": "শেয়ার্ড · কম ঝুঁকি", "shared-med": "শেয়ার্ড · শর্ত লিখিতভাবে নিশ্চিত", "bundle": "বান্ডেল", "team": "টিম / ওয়ার্কস্পেস"}
SLA_BN = {"instant": "পেমেন্টের আগে নিশ্চিত", "fast": "পেমেন্টের আগে নিশ্চিত", "same-day": "পেমেন্টের আগে নিশ্চিত", "1-2-days": "পেমেন্টের আগে নিশ্চিত"}
def sla_bn(s): return SLA_BN.get(s) or esc(sla_meta.get(s, 'পেমেন্টের আগে নিশ্চিত করা হয়'))
# Universal, hand-written Bangla FAQ — applies honestly to every product
def bn_faq(name, frm):
    return [
      ("এটা কি আসল এবং নিরাপদ?",
       "অ্যাক্সেস পদ্ধতি, shared/personal ঝুঁকি এবং প্রযোজ্য warranty অর্ডারের আগে দেখুন। shared access-এ sensitive data ব্যবহার করবেন না। Pay-after-testing শুধু যে product/order-এ স্পষ্টভাবে offer করা হয় সেখানে প্রযোজ্য।"),
      ("কত দ্রুত ডেলিভারি পাব?",
       "ডেলিভারির সময় প্রোডাক্ট ও অর্ডার অনুযায়ী ভিন্ন হয়; পেমেন্টের আগে নির্দিষ্ট সময় নিশ্চিত করা হয়। প্রতিটি প্ল্যানে exact timing দেখানো থাকে।"),
      ("কীভাবে পেমেন্ট করব?",
       "বিকাশ, নগদ বা রকেটে সেন্ড মানি — কোনো কার্ড বা ব্যাংক অ্যাকাউন্ট লাগবে না। চেকআউটে পুরো নির্দেশনা কপি বাটনসহ দেওয়া থাকে।"),
      ("শেয়ার্ড প্ল্যানে আমার তথ্য কি অন্যরা দেখবে?",
       "নিশ্চিতভাবে বলা যায় না — privacy exact access method-এর ওপর নির্ভর করে। shared credentials-এ অন্য access holder activity বা data দেখতে পারে। sensitive information-এর জন্য personal/customer-specific plan নিন।"),
      ("যদি কাজ না করে?",
       "কভারেজ অফার-ভিত্তিক — replacement timing, refund eligibility এবং exclusions প্রোডাক্ট ও access method অনুযায়ী ভিন্ন হতে পারে। পেমেন্টের আগে selected product/order-এ দেখানো written terms-ই প্রযোজ্য।"),
      (f"{name} বাংলাদেশে দাম কত?",
       f"{name} আমাদের এখানে ৳{frm:,} থেকে শুরু — বিকাশ/নগদে। সময় ও কভারেজ পেমেন্টের আগে লিখিতভাবে নিশ্চিত করা হয়, আর প্রতিটি প্ল্যানের ঝুঁকি আগে থেকে জানিয়ে দিই।"),
    ]

def bn_inquiry_page(p):
    name = p['name'].replace('🎁 ', '')
    title = f"{name} বাংলাদেশে — বর্তমান মূল্য নিশ্চিত করুন | SAVEONSUB"
    if len(title) > 70: title = f"{name} — মূল্য নিশ্চিত করুন | SAVEONSUB"
    if len(title) > 70: title = f"{name[:36].rstrip()} | SAVEONSUB"
    desc = f"{name} বাংলাদেশে: বর্তমান মূল্য, access type এবং availability পেমেন্টের আগে WhatsApp-এ নিশ্চিত করা হয়।"
    speak_ld = {"@context": "https://schema.org", "@type": "WebPage",
        "url": f"https://saveonsub.com/bn/p/{p['id']}.html",
        "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["h1", ".anchor"]}}
    wa = f"https://wa.me/8801305869242?text=" + esc(f"হাই, {name}-এর বর্তমান মূল্য, exact tier ও access method নিশ্চিত করুন।")
    return f"""<!DOCTYPE html>
<html lang="bn">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="https://saveonsub.com/bn/p/{p['id']}.html">
<link rel="alternate" hreflang="en-bd" href="https://saveonsub.com/p/{p['id']}.html">
<link rel="alternate" hreflang="bn-bd" href="https://saveonsub.com/bn/p/{p['id']}.html">
<link rel="alternate" hreflang="x-default" href="https://saveonsub.com/p/{p['id']}.html">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="product"><meta property="og:url" content="https://saveonsub.com/bn/p/{p['id']}.html">
<meta name="theme-color" content="#102634">
<link rel="icon" href="../../assets/favicon.svg" type="image/svg+xml">
<link rel="manifest" href="../../assets/site.webmanifest">
<link rel="stylesheet" href="../../assets/style.css">
<script type="application/ld+json">{json.dumps(speak_ld, ensure_ascii=False)}</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{nav_bn("../../")}
<main id="main" data-inquiry-only="1"><div class="wrap" style="max-width:880px">
  <div class="crumbs"><a href="../../bn.html">হোম</a> › <a href="../../bn/all.html">সব প্রোডাক্ট</a> › <a href="../c/{cslug(p['category'])}.html">{esc(p['category'])}</a> › {esc(name)}</div>
  <div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap"><span style="font-size:46px">{p['icon']}</span><h1 style="font-size:clamp(26px,4vw,38px)">{esc(name)} — বর্তমান মূল্য নিশ্চিত করুন</h1></div>
  <p class="sub mt2">{esc(name)}-এর বর্তমান মূল্য পেমেন্টের আগে WhatsApp-এ নিশ্চিত করা হয়। Access type, availability এবং support terms অর্ডারের আগে দেখানো হয়।</p>
  <div class="ctas mt2"><a class="btn btn-primary btn-sm" href="{wa}" target="_blank" rel="noopener">WhatsApp-এ মূল্য নিশ্চিত করুন</a></div>
</div></main>
<button class="fab fab-wa" onclick="location.href='{wa}'" aria-label="WhatsApp">💬 WhatsApp</button>
{footer_bn("../../")}
<script src="../../assets/catalog.js"></script>
<script src="../../assets/app.js"></script>
</body>
</html>"""

def bn_page(p):
    if not p.get('plans'):
        return bn_inquiry_page(p)
    cheapest = min(p['plans'], key=lambda x: x['bdt'])
    official_bdt = round(p['official_usd'] * rate)
    name = p['name'].replace('🎁 ', '')
    # Strip leading emoji for titles  
    import unicodedata as _uc2
    name_clean_bn = name
    while name_clean_bn and (_uc2.category(name_clean_bn[0]) == 'So' or ord(name_clean_bn[0]) > 255):
        name_clean_bn = name_clean_bn[1:].strip()
    if not name_clean_bn: name_clean_bn = name
    frm = cheapest['bdt']
    title = f"{name_clean_bn} দাম বাংলাদেশে — ৳{frm:,} থেকে | SAVEONSUB"
    if len(title) > 60: title = f"{name_clean_bn[:40]} — ৳{frm:,} থেকে | SAVEONSUB"
    if len(title) > 60: title = f"{name_clean_bn[:30]} | SAVEONSUB"
    desc = f"{name_clean_bn} বাংলাদেশে ৳{frm:,} থেকে — local BDT payment, {sla_bn(cheapest.get('sla'))} delivery। access type এবং প্রযোজ্য SaveOnSub warranty এই page-এ দেখানো আছে।"
    if len(desc) > 155: desc = desc[:152] + "…"

    offers = [{"@type": "Offer", "name": pl['label'], "price": pl['bdt'], "priceCurrency": "BDT",
               "availability": "https://schema.org/InStock", "url": f"https://saveonsub.com/bn/p/{p['id']}.html"} for pl in p['plans']]
    product_ld = {"@context": "https://schema.org", "@type": "Product", "sku": f"BD-{p['id'].upper()}", "name": name,
                  "description": desc, "brand": {"@type": "Brand", "name": name.split()[0]},
                  "image": [f"https://saveonsub.com/assets/social/{p['id']}.png"],
                  "category": p['category'],
                  "offers": {"@type": "AggregateOffer", "lowPrice": frm, "itemCondition": "https://schema.org/NewCondition",
                             "highPrice": max(pl['bdt'] for pl in p['plans']), "priceCurrency": "BDT",
                             "offerCount": len(p['plans']), "offers": offers}}
    faqs = bn_faq(name, frm)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q,
                              "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}
    _cs = cslug(p['category'])
    crumb_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "হোম", "item": "https://saveonsub.com/bn.html"},
        {"@type": "ListItem", "position": 2, "name": "সব প্রোডাক্ট", "item": "https://saveonsub.com/all.html"},
        {"@type": "ListItem", "position": 3, "name": p['category'], "item": f"https://saveonsub.com/bn/c/{_cs}.html"},
        {"@type": "ListItem", "position": 4, "name": name, "item": f"https://saveonsub.com/bn/p/{p['id']}.html"}]}
    speak_ld = {"@context": "https://schema.org", "@type": "WebPage",
        "url": f"https://saveonsub.com/bn/p/{p['id']}.html", "inLanguage": "bn",
        "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["h1", ".anchor"]}}

    plans_html = ""
    for pl in p['plans']:
        tos = plan_tos(pl)
        plans_html += f"""
      <div class="pcard" style="flex-direction:row;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px">
        <div><b>{esc(pl['label'])}</b><br>
          <span class="tos {TOS_CLASS[tos]}">{TOS_LABEL_BN[tos]}</span>
          <span style="font-size:12px;color:var(--muted)"> · {esc(pl['duration'])} · ডেলিভারি {sla_bn(pl.get('sla'))}</span></div>
        <div style="display:flex;align-items:center;gap:14px">
          <span style="font-size:22px;font-weight:900;color:var(--green2)">৳{pl['bdt']:,}</span>
          <button class="btn btn-primary btn-sm" onclick="cartAdd({jattr(p['id'])},{jattr(pl['label'])},{pl['bdt']},{jattr(name)})">কার্টে যোগ করুন</button>
        </div></div>"""

    faq_html = "".join(f"<details{' open' if i==0 else ''}><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for i, (q, a) in enumerate(faqs))
    rel_html = "".join(f"""<a class="pcard" href="{x['id']}.html"><span class="icon">{x['icon']}</span><h3>{esc(x['name'].replace('🎁 ',''))}</h3><span class="cat">{esc(x['category'])}</span>{rel_price_html(x)}</a>""" for x in related(p))

    mk = p.get('market', {})
    if mk.get('surveyed'):
        position = "cited range-এর সমান বা নিচে" if frm <= mk['low'] else "cited range-এর মধ্যে/উপরে"
        market_html = f"""<h2 class="mt3" style="font-size:22px">বাজারের বাস্তবতা — {esc(name)}</h2>
  <div class="tbl mt2"><table>
  <tr><th>কোথায়</th><th>দাম</th><th>ওয়ারেন্টি?</th></tr>
  <tr><td>Official list, site anchor rate-এ converted</td><td>~৳{official_bdt:,}/মাস</td><td>বর্তমান provider price official link-এ verify করুন</td></tr>
  <tr><td>বাংলাদেশ market snapshot</td><td>৳{mk['low']:,} – ৳{mk['high']:,}</td><td>Historical survey; seller access/warranty terms ভিন্ন হতে পারে</td></tr>
  <tr style="background:rgba(20,212,184,.07)"><td><b>SAVEONSUB</b></td><td><b>৳{frm:,} থেকে</b></td><td><b>সময় ও কভারেজ পেমেন্টের আগে লিখিতভাবে নিশ্চিত</b></td></tr>
  </table></div>
  <p style="font-size:13px;color:var(--muted);margin-top:8px"><i>(সোর্স: {esc(mk['src'])})</i>. বর্তমান SaveOnSub from-price {position}; কেনার আগে competitor-এর current price নিজে verify করুন।</p>"""
    else:
        market_html = f"""<div class="notice mt3" style="font-size:13.5px">📊 <b>{esc(name)} — বাজার সার্ভে চলছে।</b> যাচাই না করা কোনো সংখ্যা আমরা লিখি না। ভালো দাম দেখেছেন? <a href="https://wa.me/8801305869242" style="color:var(--green2)">জানান</a> — যাচাই করে এখানে দেখাব।</div>"""

    seo = p.get('seo', {})
    searched_bn = seo.get('bangla', []) + seo.get('transliteration', [])
    searched_html = ""
    if searched_bn:
        chips_bn = " · ".join(esc(k) for k in searched_bn)
        searched_html = f"""<h2 class="mt3" style="font-size:20px">যেভাবে মানুষ খোঁজে</h2>
  <p style="font-size:13px;color:var(--muted);line-height:1.9">{chips_bn}</p>
  <p style="font-size:12.5px;color:var(--muted)">যেভাবেই খুঁজুন, {esc(name)} বাংলাদেশে এখানে ৳{frm:,} থেকে — বিকাশ/নগদে; সময় ও কভারেজ পেমেন্টের আগে লিখিতভাবে নিশ্চিত।</p>"""

    wa = "https://wa.me/8801305869242?text=" + esc(f"আসসালামু আলাইকুম! আমি {name} ({cheapest['label']}, ৳{cheapest['bdt']}) নিতে চাই")
    return f"""<!DOCTYPE html>
<html lang="bn">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="https://saveonsub.com/bn/p/{p['id']}.html">
<link rel="alternate" hreflang="bn-bd" href="https://saveonsub.com/bn/p/{p['id']}.html">
<link rel="alternate" hreflang="en-bd" href="https://saveonsub.com/p/{p['id']}.html">
<link rel="alternate" hreflang="x-default" href="https://saveonsub.com/p/{p['id']}.html">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="product"><meta property="og:url" content="https://saveonsub.com/bn/p/{p['id']}.html">
<meta property="og:locale" content="bn_BD"><meta property="og:locale:alternate" content="en_BD">
<meta name="geo.region" content="BD"><meta name="geo.placename" content="Dhaka">
<meta name="theme-color" content="#102634">
<link rel="icon" href="../../assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="../../assets/apple-touch-icon.png">
<link rel="manifest" href="../../assets/site.webmanifest">
<meta property="og:image" content="https://saveonsub.com/assets/social/{p['id']}.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:image" content="https://saveonsub.com/assets/social/{p['id']}.png">
<link rel="stylesheet" href="../../assets/style.css">
<script type="application/ld+json">{json.dumps(product_ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(crumb_ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(speak_ld, ensure_ascii=False)}</script>
</head>
<body>
<a class="skip" href="#main">মূল কন্টেন্টে যান</a>
{nav_bn("../../")}
<main id="main"><div class="wrap" style="max-width:880px">
  <div class="crumbs"><a href="../../bn.html">হোম</a> › <a href="../../all.html">সব প্রোডাক্ট</a> › <a href="../c/{_cs}.html">{esc(p['category'])}</a> › {esc(name)}</div>
  <div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap">
    <span style="font-size:46px">{p['icon']}</span>
    <div><h1 style="font-size:clamp(26px,4vw,38px)">{esc(name)} — দাম বাংলাদেশে</h1>
    <span class="cat" style="font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.6px;font-weight:800"><a href="../c/{_cs}.html" style="color:inherit">{esc(p['category'])}</a></span></div>
  </div>
  <div class="anchor mt2">
    <span class="official">অফিসিয়াল: ~৳{official_bdt:,}/মাস</span>
    <span class="ours">৳{frm:,} থেকে</span>
    <a href="{esc(p['official_url'])}" target="_blank" rel="noopener nofollow" style="font-size:12.5px;color:var(--muted);text-decoration:underline">অফিসিয়াল যাচাই ↗</a>
  </div>
  <h2 class="mt3" style="font-size:22px">আপনার প্ল্যান বেছে নিন</h2>
  <div class="grid mt2" style="grid-template-columns:1fr;gap:10px">{plans_html}</div>
  {market_html}
  <div class="notice green mt2">🛡️ <b>কভারেজ:</b> সময় ও কভারেজ পেমেন্টের আগে লিখিতভাবে নিশ্চিত করা হয়।</div>
  <div class="notice mt2" style="font-size:12.5px;color:var(--muted);line-height:1.6"><b>গুরুত্বপূর্ণ বিজ্ঞপ্তি:</b> SAVEONSUB কোনো সাবস্ক্রিপশন প্ল্যাটফর্মের অফিসিয়াল ডিস্ট্রিবিউটর, রিসেলার বা অংশীদার নয়। আমরা বাংলাদেশ-ভিত্তিক ব্যবহারকারীদের স্থানীয় পেমেন্ট পদ্ধতি (বিকাশ, নগদ, ব্যাংক ট্রান্সফার) ব্যবহার করে সাবস্ক্রিপশন প্ল্যান অ্যাক্সেস করতে সেটআপ ও অ্যাক্টিভেশন সহায়তা প্রদান করি। অ্যাকাউন্ট ১০০% আপনার মালিকানাধীন; আমরা আপনার ক্রেডেনশিয়াল অ্যাক্সেস রাখি না। নির্ধারিত সময়ের মধ্যে অ্যাক্টিভেশন সম্পন্ন করতে না পারলে আমাদের রিফান্ড নীতি অনুযায়ী সম্পূর্ণ রিফান্ড পাবেন।</div>
  <h2 class="mt3" style="font-size:22px">{esc(name)} নিয়ে সাধারণ প্রশ্ন</h2>
  <div class="mt2">{faq_html}</div>
  {searched_html}
  <div class="heroctas mt3">
    <a class="btn btn-wa" href="{wa}">💬 হোয়াটসঅ্যাপে {esc(name)} অর্ডার করুন</a>
    <a class="btn btn-ghost" href="../../checkout.html">চেকআউটে যান →</a>
  </div>
  <h2 class="mt3" style="font-size:22px">মানুষ আরও যা কেনে</h2>
  <div class="grid g3 mt2">{rel_html}</div>
</div></main>
<button class="fab fab-wa" onclick="location.href='{wa}'" aria-label="হোয়াটসঅ্যাপ">💬 হোয়াটসঅ্যাপ</button>
{footer_bn("../../")}
<script src="../../assets/catalog.js"></script>
<script src="../../assets/app.js"></script>
</body>
</html>"""

os.makedirs('bn/p', exist_ok=True)
bcount = 0
for p in products:
    bn_out = bn_page(p)  # render before open(): 'w' truncates on a crash
    open(f"bn/p/{p['id']}.html", 'w', encoding='utf-8').write(bn_out)
    bcount += 1
print(f"OK: generated {bcount} Bangla product pages in bn/p/")
