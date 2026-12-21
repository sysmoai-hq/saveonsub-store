#!/usr/bin/env python3
"""Truth-harden the Netflix staged pages.

Spotify Premium and YouTube Premium were delisted on 2026-12-14 (CEO rule: no subscription
that can be paid for directly in Bangladesh; ops/BRAND-TAKEDOWN-2026-12-14-LOCAL-PAYABLE.json),
so their pages and the Netflix/Spotify/YouTube price guide are no longer built.
"""
from pathlib import Path
import json
import re

SITE = Path("_site")
FACTS = json.loads(Path("ops/ENTERTAINMENT-COHORT-FACTS-2026-09-09.json").read_text(encoding="utf-8"))
VERIFIED = FACTS["verified_on"]

if not SITE.is_dir():
    raise SystemExit("ENTERTAINMENT COHORT ERROR — _site missing")


def read(rel):
    p = SITE / rel
    if not p.exists():
        raise SystemExit(f"ENTERTAINMENT COHORT ERROR — missing {rel}")
    return p, p.read_text(encoding="utf-8")


def meta(t, key, value, prop=False):
    attr = "property" if prop else "name"
    pat = rf'(<meta\s+{attr}="{re.escape(key)}"\s+content=")[^"]*(">)'
    t, n = re.subn(pat, lambda m: m.group(1) + value + m.group(2), t, count=1, flags=re.I)
    if n != 1:
        raise SystemExit(f"ENTERTAINMENT COHORT ERROR — missing {attr}={key}")
    return t


def product_desc(t, value):
    return re.sub(
        r'("@type":\s*"Product".*?"description":\s*")[^"]*(")',
        lambda m: m.group(1) + value + m.group(2), t, count=1, flags=re.S,
    )


GLOBAL = {
    "By default, Netflix shows the BD library which is smaller than US. With a VPN (NordVPN or Surfshark, from ৳249), you can access the US catalog — it's a common combination. We sell both Netflix seats and VPNs; ask on WhatsApp for the setup guide.":
        "Netflix catalog availability varies by region. VPN compatibility and provider policies can change, so SaveOnSub does not guarantee access to any specific foreign catalog.",
    "Netflix private profile ৳349 + Spotify family slot ৳129 = ৳478/month for premium streaming and ad-free music. Or YouTube Premium family slot ৳149 which includes YouTube Music — skip Spotify if you mainly use YouTube. The full entertainment guide is on our blog.":
        "Compare current Netflix Bangladesh plans and each SaveOnSub access method before combining services. Household eligibility matters for family-based offers.",
    "Premium-tier slots stream 4K where your device supports it — mention 4K on WhatsApp when ordering.":
        "Resolution depends on the underlying Netflix plan, title, device, network and account settings. Confirm the exact underlying tier before payment if 4K matters.",
    "Premium-tier shared slots stream at 4K where your device supports it. Mention '4K' on WhatsApp when ordering and we'll allocate a Premium slot. Most BD viewers watch on mobile/laptop at 1080p which all plans support.":
        "Do not assume a shared Netflix profile includes 4K. Confirm the underlying Netflix tier before payment; resolution also depends on title, device, network and account settings.",
}

for path in SITE.rglob("*.html"):
    t = path.read_text(encoding="utf-8", errors="replace")
    old = t
    for a, b in GLOBAL.items():
        t = t.replace(a, b)
    if t != old:
        path.write_text(t, encoding="utf-8")


def panel(kind, bn):
    if kind == "netflix":
        f = FACTS["netflix"]
        rows = "".join(f"<tr><td>{n}</td><td>US${v['price_month']:.2f}/mo</td><td>{v['quality']}</td><td>{v['devices']}</td></tr>" for n, v in f["plans"].items())
        title = "Netflix বাংলাদেশ — official plan facts" if bn else "Netflix Bangladesh — verified official plans"
        note = "SaveOnSub private-profile/personal labels Netflix-এর official tier name নয়; underlying tier, household/account control ও warranty payment-এর আগে confirm করুন।" if bn else "SaveOnSub private-profile/personal labels are seller access labels, not official Netflix tier names. Confirm underlying tier, household/account control and warranty before payment."
        return f'<section class="notice mt2" data-entertainment-facts="{VERIFIED}" data-provider="netflix"><h2 style="font-size:20px;margin:0 0 8px">{title}</h2><div class="tbl"><table><tr><th>Plan</th><th>Netflix BD price</th><th>Quality</th><th>Devices</th></tr>{rows}</table></div><p style="font-size:13px;color:var(--muted);margin-top:8px">{note} <a href="{f["official_source"]}" target="_blank" rel="noopener nofollow">Netflix BD ↗</a></p></section>'


def patch(kind, rel, bn=False):
    p, t = read(rel)
    t = re.sub(r'\s*<span class="savepct">[^<]*</span>', '', t, flags=re.I)
    t = re.sub(r'<tr><td>Official list converted at site anchor rate</td>.*?</tr>', '', t, flags=re.S)
    t = re.sub(r'<tr><td>Official list, site anchor rate[^<]*</td>.*?</tr>', '', t, flags=re.S)

    if kind == "netflix":
        desc = "Netflix বাংলাদেশে SaveOnSub-এ ৳349 থেকে। Netflix BD official US$2.99–US$9.99/month range, underlying tier ও household/account risk কেনার আগে তুলনা করুন।" if bn else "Netflix in Bangladesh from ৳349 on SaveOnSub. Compare Netflix BD's current US$2.99–US$9.99/month range, underlying tier and household/account risk before buying."
        official = "Netflix BD: US$2.99–US$9.99/মাস" if bn else "Netflix BD: US$2.99–US$9.99/month"
        risk = "শেয়ার্ড · household/account ঝুঁকি" if bn else "SHARED · HOUSEHOLD / ACCOUNT RISK"

    t = meta(t, "description", desc)
    t = meta(t, "og:description", desc, prop=True)
    t = product_desc(t, desc)
    t, n = re.subn(r'<span class="official"[^>]*>.*?</span>', f'<span class="official" data-entertainment-official="{VERIFIED}">{official}</span>', t, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f"ENTERTAINMENT COHORT ERROR — official anchor missing in {rel}")

    t = re.sub(r'<span class="tos shared-(?:low|med)">(?:SHARED · LOW RISK|SHARED · CHECK ACCESS RISK|SHARED · WARRANTY COVERED)</span>', f'<span class="tos shared-high">{risk}</span>', t)
    t = re.sub(r'<span class="tos shared-(?:low|med)">(?:শেয়ার্ড ?· ?কম ঝুঁকি|শেয়ার্ড ?· ?ওয়ারেন্টিসহ)</span>', f'<span class="tos shared-high">{risk}</span>', t)

    anchor = '<h2 class="mt3" style="font-size:22px">আপনার প্ল্যান বেছে নিন</h2>' if bn else '<h2 class="mt3" style="font-size:22px">Choose your plan</h2>'
    if f'data-entertainment-facts="{VERIFIED}"' not in t:
        if anchor not in t:
            raise SystemExit(f"ENTERTAINMENT COHORT ERROR — plan anchor missing in {rel}")
        t = t.replace(anchor, panel(kind, bn) + "\n" + anchor, 1)
    p.write_text(t, encoding="utf-8")


patch("netflix", "p/netflix.html")
patch("netflix", "bn/p/netflix.html", True)

SCOPED = [SITE / x for x in [
    "p/netflix.html", "bn/p/netflix.html",
]]
for path in SCOPED:
    t = path.read_text(encoding="utf-8")
    if f'data-entertainment-facts="{VERIFIED}"' not in t or f'data-entertainment-official="{VERIFIED}"' not in t:
        raise SystemExit(f"ENTERTAINMENT COHORT ERROR — current markers missing in {path}")

for phrase in [
    "official reference ~৳879", "Official: ~৳879/mo", "Official: ~৳220/mo", "Official: ~৳242/mo",
    "SHARED · WARRANTY COVERED", "SHARED · LOW RISK", "enforcement is light but real",
    "No official path without a card", "Netflix has no official taka price", "regional pricing around ৳239/month",
]:
    for path in SCOPED:
        if phrase.lower() in path.read_text(encoding="utf-8", errors="replace").lower():
            raise SystemExit(f"ENTERTAINMENT COHORT ERROR — stale phrase survived: {phrase} in {path}")

print("Entertainment cohort hardening OK — Netflix facts and household rules refreshed.")
