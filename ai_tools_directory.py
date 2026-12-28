#!/usr/bin/env python3
"""AI Tools Directory at /ai-tools, rendered from UTSHO (build step).

Source: ops/utsho/ (written by UTSHO's scripts/export_sos_site.py; never served raw).
  directory/index.json, directory/tools/<category>.json  public tool facts (English and Bangla)
  sos-prices.json                                        founder-approved SaveOnSub prices

Pages (all in the staged _site only):
  /ai-tools                hub: search, needs, categories, tasks, SaveOnSub's promises    (indexed)
  /ai-tools/c/<category>   tools in one category                                          (indexed)
  /ai-tools/need/<need>    tools for one customer need                                    (indexed)
  /ai-tools/tasks          real-life tasks and the tools that do them                     (indexed)
  /ai-tools/prices         every UTSHO-approved SaveOnSub price, with how to order        (indexed)
  /ai-tools/tool?t=<slug>  one tool: uses, limits, provider price (noindex: the same facts
                           are published elsewhere, so per-tool pages stay out of search)

Rules kept here:
- A SaveOnSub price appears only as <span class="uts-price" data-utsho-ref="..."> holding exactly
  the UTSHO-approved amount; hold_content_price_guard.py checks every one of them.
- A provider price is shown only for a tool UTSHO marks verified or cross-checked, with its date.
- A text line that a repository claims guard would reject is dropped, never rewritten.
- No other business unit's name, link or data. `--check` re-verifies the staged artifact.
- Store pages link the directory category that covers the same job (late build step
  `--crosslinks`): each /p/<product> page by the category of the tools its approved price rows
  name, each /c/<category> page by the categories most of its listed products fall in.
  A page with no match gets no link.
"""
from __future__ import annotations

import html
import json
import re
import sys
import urllib.parse
from pathlib import Path

from exec003_claims_guard import RULES as CLAIM_RULES
from site_config import SUPPORT_PHONE_DIGITS
from truth_guard import FORBIDDEN as TRUTH_FORBIDDEN

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
SRC = ROOT / "ops" / "utsho"
BASE = "https://saveonsub.com"
SLUG = "ai-tools"
HUB_URL = f"{BASE}/{SLUG}"
MARK = 'data-ai-tools="utsho"'
SHELL_FROM = "all.html"
OTHER_UNITS = re.compile(r"aipremium|ai premium (shop|tools)|softsuper|aiteampremium|ai team premium|sysmoai|\baips\b", re.I)
PERIOD = {"month": ("/ month", "/ মাস"), "year": ("/ year", "/ বছর"), "one-time": ("one-time", "এককালীন")}
BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
CROSS = "data-ai-tools-crosslink"
CROSS_MAX = 3
# The line goes inside the page container, as the last thing before it closes.
CROSS_TAIL = re.compile(r"\s*</div></main>")
PRODUCT_HREF = re.compile(r'href="\.\./p/([a-z0-9-]+)"')


def esc(v) -> str:
    return html.escape(str(v or ""), quote=True)


def safe(text: str) -> bool:
    """False when a repository claims guard would reject the line."""
    if not text or OTHER_UNITS.search(text):
        return False
    if any(rule.search(text) for rule in CLAIM_RULES.values()):
        return False
    return not any(phrase in text for phrase in TRUTH_FORBIDDEN)


def lines(items) -> list[str]:
    return [t for t in items or [] if safe(t)]


def money(bdt: int) -> str:
    return f"৳{bdt:,}"


def period(p: str, bn: bool = False) -> str:
    if p in PERIOD:
        return PERIOD[p][bn]
    months = re.fullmatch(r"(\d+) months", p)
    if months:
        return f"for {months.group(1)} months" if not bn else f"{months.group(1).translate(BN_DIGITS)} মাসের জন্য"
    return ""


def wa(text: str) -> str:
    return f"https://wa.me/{SUPPORT_PHONE_DIGITS}?text={urllib.parse.quote(text)}"


# ------------------------------------------------------------------ data

def load() -> dict:
    index = json.loads((SRC / "directory" / "index.json").read_text(encoding="utf-8"))
    if index.get("business_id") != "sos":
        raise SystemExit("[ai-tools] UTSHO directory export is not SaveOnSub's")
    prices = json.loads((SRC / "sos-prices.json").read_text(encoding="utf-8"))
    # Brand takedown (CEO 2026-12-14): no SaveOnSub price or order button for Grammarly/Canva;
    # the directory keeps only the plain tool facts.
    from brand_takedown import taken_down_row
    gone = {r["ref"] for r in prices["prices"] if taken_down_row(r)}
    prices["prices"] = [r for r in prices["prices"] if r["ref"] not in gone]
    for t in index["tools"]:
        t["sos"] = [ref for ref in t.get("sos") or [] if ref not in gone]
    full = {}
    for c in index["categories"]:
        for t in json.loads((SRC / "directory" / "tools" / f"{c['key']}.json").read_text(encoding="utf-8"))["tools"]:
            t["sos"] = [ref for ref in t.get("sos") or [] if ref not in gone]
            full[t["slug"]] = t
    rows ={r["ref"]: r for r in prices["prices"]}
    for t in index["tools"]:
        t["what"] = {k: v if safe(v) else "" for k, v in t["what"].items()}
    for t in full.values():
        t["what"] = {k: v if safe(v) else "" for k, v in t["what"].items()}
        t["uses"] = {k: lines(v) for k, v in t["uses"].items()}
        t["limits"] = {k: lines(v) for k, v in t["limits"].items()}
        for plan in t["plans"]:
            if not safe(plan.get("limits", "")):
                plan["limits"] = ""
    return {"index": index, "full": full, "rows": rows, "prices": prices}


def store_link(row: dict) -> str:
    return f"/p/{row['store'][0]['product']}" if row.get("store") else ""


def price_span(row: dict, bn: bool = False) -> str:
    return (f'<span class="uts-price" data-utsho-ref="{esc(row["ref"])}">{money(row["bdt"])}</span>'
            f' <span class="uts-per">{esc(period(row["period"], bn))}</span>')


def order_buttons(row: dict) -> str:
    out = []
    link = store_link(row)
    if link:
        out.append(f'<a class="btn btn-primary btn-sm" href="{link}">Order on SaveOnSub</a>')
    msg = f"Hi! I want to order {row['product']} from SaveOnSub."
    out.append(f'<a class="btn btn-ghost btn-sm" href="{esc(wa(msg))}" rel="noopener" target="_blank">'
               f'{"Ask on WhatsApp" if link else "Order on WhatsApp"}</a>')
    return "".join(out)


# ------------------------------------------------------------------ page parts

CSS = """<style>
.uts-hero{padding:8px 0 4px}.uts-hero h1{font-size:clamp(26px,4.2vw,40px);line-height:1.15}
.uts-bn{font-family:"Noto Sans Bengali",system-ui,sans-serif}
.uts-lead{color:var(--muted);max-width:760px;margin-top:10px}
.uts-promises{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:20px 0}
.uts-promise{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px;font-size:14px}
.uts-promise b{display:block;color:var(--ink);margin-bottom:4px}
.uts-search{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0 6px}
.uts-search input{flex:1;min-width:220px;padding:12px 14px;border-radius:var(--radius-sm);border:1px solid var(--line);background:var(--bg2);color:var(--ink);font-size:15px}
.uts-results{display:grid;gap:10px;margin:8px 0 10px}
.uts-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:14px;margin-top:14px}
.uts-tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px;margin-top:12px}
.uts-tile{display:flex;justify-content:space-between;gap:8px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:var(--radius-sm);padding:11px 13px;color:var(--ink);text-decoration:none;font-size:14px;min-height:44px}
.uts-tile:hover,.uts-card:hover{border-color:var(--green)}
.uts-tile small{color:var(--muted);font-size:12px;white-space:nowrap}
.uts-card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:16px;display:flex;flex-direction:column;gap:8px}
.uts-card h3{font-size:17px;margin:0}.uts-card h3 a{color:var(--ink);text-decoration:none}
.uts-card p{margin:0;font-size:14px;color:var(--muted)}
.uts-badges{display:flex;gap:6px;flex-wrap:wrap}
.uts-badge{font-size:11.5px;font-weight:700;border-radius:999px;padding:3px 9px;border:1px solid var(--line);color:var(--muted)}
.uts-badge.ok{color:var(--green);border-color:rgba(52,195,178,.45)}.uts-badge.closed{color:var(--coral)}
.uts-sos{font-size:14px;color:var(--ink)!important}.uts-price{font-weight:800;color:var(--green)}
.uts-per{color:var(--muted);font-size:13px}
.uts-actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:auto;padding-top:4px}
.uts-actions .btn{min-height:40px;display:inline-flex;align-items:center}
.uts-sec{margin-top:34px}.uts-sec h2{font-size:22px}
.uts-note{font-size:13px;color:var(--muted);margin-top:22px;border-top:1px solid var(--line);padding-top:14px}
.uts-table{width:100%;border-collapse:collapse;font-size:14px;margin-top:10px}
.uts-table th,.uts-table td{text-align:left;padding:10px 8px;border-bottom:1px solid var(--line);vertical-align:top}
.uts-table th{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.04em}
.uts-table td .btn{margin:2px 4px 2px 0}
.uts-detail h2{font-size:19px;margin-top:22px}.uts-detail ul{padding-left:20px;color:var(--muted)}.uts-detail li{margin:4px 0}
.uts-cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px}
@media(max-width:640px){.uts-table thead{display:none}.uts-table tr{display:block;border-bottom:1px solid var(--line);padding:8px 0}
.uts-table td{display:block;border:0;padding:4px 0}}
</style>"""


def badges(t: dict) -> str:
    out = []
    if t["status"] == "closed":
        out.append('<span class="uts-badge closed">Closed — not recommended</span>')
    elif t["status"] == "checked":
        out.append('<span class="uts-badge ok">Provider price checked</span>')
    else:
        out.append('<span class="uts-badge">Provider price not yet verified</span>')
    if t.get("free") and t["status"] == "checked":
        out.append('<span class="uts-badge">Free plan</span>')
    return f'<div class="uts-badges">{"".join(out)}</div>'


def tool_url(slug: str) -> str:
    return f"/{SLUG}/tool?t={urllib.parse.quote(slug)}"


def card(t: dict, rows: dict) -> str:
    own = [rows[r] for r in t.get("sos") or [] if r in rows]
    what = ""
    if t["what"].get("en"):
        what += f'<p>{esc(t["what"]["en"])}</p>'
    if t["what"].get("bn"):
        what += f'<p class="uts-bn" lang="bn">{esc(t["what"]["bn"])}</p>'
    sos = ""
    actions = f'<a class="btn btn-ghost btn-sm" href="{tool_url(t["slug"])}">Uses, limits &amp; price</a>'
    if own and t["status"] != "closed":
        first = min(own, key=lambda r: (r["period"] != "month", r["bdt"]))
        more = f' · {len(own)} plans' if len(own) > 1 else ""
        sos = (f'<p class="uts-sos">SaveOnSub: {esc(first["product"])} {price_span(first)}{more}</p>')
        link = store_link(first)
        if link:
            actions = f'<a class="btn btn-primary btn-sm" href="{link}">Order</a>' + actions
        else:
            msg = f"Hi! I want to order {first['product']} from SaveOnSub."
            actions = (f'<a class="btn btn-primary btn-sm" href="{esc(wa(msg))}" rel="noopener" target="_blank">'
                       f'Order on WhatsApp</a>') + actions
    return (f'<article class="uts-card" data-name="{esc(t["name"].lower())}">'
            f'<h3><a href="{tool_url(t["slug"])}">{esc(t["name"])}</a></h3>{badges(t)}{what}{sos}'
            f'<div class="uts-actions">{actions}</div></article>')


def brand_footer(brand: dict) -> str:
    cta = wa("Hi SaveOnSub! I need help choosing an AI tool.")
    return (f'<div class="uts-sec notice green"><p><b>{esc(brand["cta_en"])}</b> · '
            f'<span class="uts-bn" lang="bn">{esc(brand["cta_bn"])}</span></p>'
            f'<p class="mt2"><a class="btn btn-primary btn-sm" href="{esc(cta)}" rel="noopener" target="_blank">'
            f'WhatsApp +880 1305 869242</a></p></div>'
            f'<p class="uts-note">{esc(brand["disclaimer_en"])} <span class="uts-bn" lang="bn">{esc(brand["disclaimer_bn"])}</span> '
            'Tool facts come from SaveOnSub\'s master catalog and change often; confirm the plan, limits and '
            'provider rules before you pay. Listing a tool is not a claim of partnership with its provider. '
            f'<a href="/refund">Refund policy</a>.</p>')


def crumbs(*parts: tuple[str, str | None]) -> str:
    items = ['<a href="/">Home</a>']
    for label, href in parts:
        items.append(f'<a href="{href}">{esc(label)}</a>' if href else esc(label))
    return f'<div class="crumbs">{" › ".join(items)}</div>'


# ------------------------------------------------------------------ pages

def hub(d: dict) -> tuple[str, str, str]:
    ix, rows = d["index"], d["rows"]
    brand = ix["brand"]
    featured = {k: i for i, k in enumerate(brand.get("featured_needs") or [])}
    needs = sorted(ix["needs"], key=lambda n: (featured.get(n["key"], 99), n["en"]))
    priced = sum(1 for t in ix["tools"] if t.get("sos"))
    promises = "".join(f'<div class="uts-promise"><b>{esc(en)}</b><span class="uts-bn" lang="bn">{esc(bn)}</span></div>'
                       for en, bn in brand["promises"])
    need_tiles = "".join(f'<a class="uts-tile" href="/{SLUG}/need/{esc(n["key"])}"><span>{esc(n["en"])}<br>'
                         f'<span class="uts-bn" lang="bn" style="color:var(--muted);font-size:12.5px">{esc(n["bn"])}</span></span>'
                         f'<small>{n["count"]}</small></a>' for n in needs)
    cat_tiles = "".join(f'<a class="uts-tile" href="/{SLUG}/c/{esc(c["key"])}"><span>{esc(c["en"])}<br>'
                        f'<span class="uts-bn" lang="bn" style="color:var(--muted);font-size:12.5px">{esc(c["bn"])}</span></span>'
                        f'<small>{c["count"]}</small></a>' for c in sorted(ix["categories"], key=lambda c: -c["count"]))
    top = [t for t in ix["tools"] if t.get("sos") and t["status"] != "closed"][:12]
    main = (
        f'<main id="main" {MARK}><div class="wrap">{crumbs(("AI Tools Directory", None))}'
        f'<section class="uts-hero"><h1>{esc(brand["hero_en"])}</h1>'
        f'<p class="uts-bn" lang="bn" style="font-size:18px;margin-top:6px">{esc(brand["hero_bn"])}</p>'
        f'<p class="uts-lead">{esc(brand["intro_en"])}</p>'
        f'<p class="uts-lead uts-bn" lang="bn">{esc(brand["intro_bn"])}</p></section>'
        f'<div class="uts-promises">{promises}</div>'
        f'<p class="sub">{ix["toolCount"]} AI tools in one place, grouped by the job they do. '
        f'{priced} of them have a SaveOnSub price you can order in taka. Updated {esc(ix["updated"])}.</p>'
        '<div class="uts-search"><input id="uts-q" type="search" placeholder="Search a tool or a job, e.g. logo, Bangla voice, ChatGPT" '
        'aria-label="Search AI tools" autocomplete="off"></div><div id="uts-results" class="uts-results" aria-live="polite"></div>'
        f'<section class="uts-sec"><h2>Find a tool by what you need</h2><div class="uts-tiles">{need_tiles}</div></section>'
        f'<section class="uts-sec"><h2>Popular tools you can order from SaveOnSub</h2>'
        f'<div class="uts-grid">{"".join(card(t, rows) for t in top)}</div>'
        f'<p class="mt2"><a href="/{SLUG}/prices">See every SaveOnSub price ({len(rows)}) →</a></p></section>'
        f'<section class="uts-sec"><h2>Browse by category</h2><div class="uts-tiles">{cat_tiles}</div></section>'
        f'<section class="uts-sec"><h2>Real-life tasks</h2><p class="sub">{len(ix["tasks"])} everyday jobs, from a shop\'s '
        f'Facebook post to a thesis, with the tools that do them. <a href="/{SLUG}/tasks">See the tasks →</a></p></section>'
        f'{brand_footer(brand)}</div></main>'
        '<script>(function(){var q=document.getElementById("uts-q"),o=document.getElementById("uts-results"),ix=null,t;'
        'function e(s){return String(s||"").replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;"}[c];});}'
        'function run(){var v=(q.value||"").trim().toLowerCase();if(!v){o.innerHTML="";return;}'
        'var w=v.split(/\\s+/),hits=ix.tools.filter(function(x){return w.every(function(k){return x.k.indexOf(k)>-1;});}).slice(0,12);'
        'o.innerHTML=hits.length?hits.map(function(x){return \'<a class="uts-tile" href="/ai-tools/tool?t=\'+encodeURIComponent(x.s)+\'"><span><b>\'+e(x.n)+\'</b><br><span style="color:var(--muted);font-size:13px">\'+e(x.w)+\'</span></span><small>\'+e(x.c)+\'</small></a>\';}).join(""):'
        '\'<p class="sub">No tool matched. Ask us on WhatsApp and a person will help.</p>\';}'
        'q.addEventListener("input",function(){clearTimeout(t);t=setTimeout(function(){if(ix)return run();'
        'fetch("/ai-tools/data/search.json").then(function(r){return r.json();}).then(function(j){ix=j;run();});},120);});})();</script>'
    )
    title = "AI Tools Directory: compare by job, limits and price | SAVEONSUB"
    desc = (f"Compare {ix['toolCount']} AI tools by the job you need done. See what each does, its limits, the provider's "
            "checked price and SaveOnSub's taka price before you pay.")
    return title, desc, main


def listing(d: dict, title_en: str, title_bn: str, intro: str, tools: list[dict], here: str) -> str:
    rows = d["rows"]
    open_tools = [t for t in tools if t["status"] != "closed"]
    closed = [t for t in tools if t["status"] == "closed"]
    body = f'<div class="uts-grid">{"".join(card(t, rows) for t in open_tools)}</div>'
    if closed:
        body += (f'<section class="uts-sec"><h2>Closed or replaced</h2><p class="sub">Kept so you can recognise the name; '
                 f'SaveOnSub does not recommend these.</p><div class="uts-grid">{"".join(card(t, rows) for t in closed)}</div></section>')
    return (f'<main id="main" {MARK}><div class="wrap">{crumbs(("AI Tools Directory", "/" + SLUG), (here, None))}'
            f'<h1 style="font-size:clamp(24px,3.6vw,34px)">{esc(title_en)}</h1>'
            f'<p class="uts-bn" lang="bn" style="font-size:17px;margin-top:4px">{esc(title_bn)}</p>'
            f'<p class="uts-lead">{esc(intro)}</p>{body}{brand_footer(d["index"]["brand"])}</div></main>')


def category_page(d: dict, c: dict) -> tuple[str, str, str]:
    tools = [t for t in d["index"]["tools"] if t["category"] == c["key"]]
    priced = sum(1 for t in tools if t.get("sos"))
    intro = (f"{len(tools)} {c['en'].lower()} tools, most asked-for first. Each card says what the tool does in English "
             f"and Bangla; {priced} can be ordered from SaveOnSub in taka. Open a tool to read its uses, its limits and "
             "the provider's own price with the date it was checked, then decide before you pay.")
    title = f"{c['en']} AI tools: uses, limits and prices | SAVEONSUB"
    desc = f"{len(tools)} {c['en']} tools compared for buyers in Bangladesh: what each does, its limits and the taka price."
    return title, desc, listing(d, f"{c['en']} tools", c["bn"], intro, tools, c["en"])


def need_page(d: dict, n: dict) -> tuple[str, str, str]:
    tools = [t for t in d["index"]["tools"] if n["key"] in t["needs"]]
    # A need label is a verb phrase ("Write & debug code") or a noun phrase ("VPN, privacy & safety"),
    # and may start with an acronym. Keep it whole and unchanged: do not splice it into a sentence.
    intro = (f"AI tools for this need: {n['en']}. Start with the first few: they are the ones "
             "people ask about most. Compare what each does and its limits, and ask a person on WhatsApp if you are "
             "not sure which one fits your work or budget.")
    title = f"{n['en']}: AI tools compared | SAVEONSUB"[:90]
    desc = f"{len(tools)} AI tools for '{n['en']}', with uses, limits and taka prices, compared for buyers in Bangladesh."
    return title, desc, listing(d, n["en"], n["bn"], intro, tools, n["en"])


def tasks_page(d: dict) -> tuple[str, str, str]:
    ix = d["index"]
    names = {t["slug"]: t["name"] for t in ix["tools"]}
    sectors = {s["key"]: s for s in ix["sectors"]}
    blocks = []
    for key in dict.fromkeys(t["sector"] for t in ix["tasks"]):
        s = sectors.get(key, {"en": key, "bn": ""})
        items = []
        for task in [t for t in ix["tasks"] if t["sector"] == key]:
            if not (safe(task["en"]) and safe(task["how"]["en"])):
                continue
            links = " · ".join(f'<a href="{tool_url(slug)}">{esc(names[slug])}</a>' for slug in task["tools"] if slug in names)
            bn = (f'<p class="uts-bn" lang="bn"><b>{esc(task["bn"])}</b> {esc(task["how"]["bn"])}</p>'
                  if safe(task["bn"]) and safe(task["how"]["bn"]) else "")
            items.append(f'<article class="uts-card"><h3>{esc(task["en"])}</h3><p>{esc(task["how"]["en"])}</p>{bn}'
                         f'<p class="uts-sos">Tools: {links}</p></article>')
        if items:
            blocks.append(f'<section class="uts-sec"><h2>{esc(s["en"])} <span class="uts-bn" lang="bn" '
                          f'style="color:var(--muted);font-size:16px">{esc(s["bn"])}</span></h2>'
                          f'<div class="uts-grid">{"".join(items)}</div></section>')
    main = (f'<main id="main" {MARK}><div class="wrap">{crumbs(("AI Tools Directory", "/" + SLUG), ("Real-life tasks", None))}'
            '<h1 style="font-size:clamp(24px,3.6vw,34px)">Real-life tasks, and the AI tools that do them</h1>'
            '<p class="uts-bn" lang="bn" style="font-size:17px;margin-top:4px">বাস্তব কাজ, আর যে AI টুল সেগুলো করে</p>'
            '<p class="uts-lead">Start from the job, not the tool. Each task says how to do it and which tools help; '
            'open a tool to check its limits before you subscribe.</p>'
            f'{"".join(blocks)}{brand_footer(ix["brand"])}</div></main>')
    return ("Real-life tasks you can do with AI tools | SAVEONSUB",
            "Everyday jobs for shops, students, freelancers and families, with the AI tools that do them and how.", main)


def prices_page(d: dict) -> tuple[str, str, str]:
    ix, rows = d["index"], d["prices"]["prices"]
    names = {t["slug"]: t for t in ix["tools"]}
    cats = {c["key"]: c for c in ix["categories"]}
    groups: dict[str, list[dict]] = {}
    for row in rows:
        lead = next((names[s] for s in row["tools"] if s in names), None)
        groups.setdefault(lead["category"] if lead else "other", []).append(row)
    sections = []
    order = sorted(groups, key=lambda k: (k == "other", cats.get(k, {}).get("en", "Other")))
    for key in order:
        label = cats[key]["en"] if key in cats else "Other subscriptions"
        label_bn = cats[key]["bn"] if key in cats else "অন্যান্য সাবস্ক্রিপশন"
        trs = []
        for row in sorted(groups[key], key=lambda r: (r["product"].lower(), r["bdt"])):
            tool = next((names[s] for s in row["tools"] if s in names), None)
            name = (f'<a href="{tool_url(tool["slug"])}">{esc(row["product"])}</a>' if tool else esc(row["product"]))
            terms = row.get("terms") or {}
            note = (f'<br><span class="uts-per">{esc(terms.get("en", ""))}</span>'
                    f'<br><span class="uts-per uts-bn" lang="bn">{esc(terms.get("bn", ""))}</span>') if terms else ""
            trs.append(f'<tr><td><b>{name}</b>{note}</td><td>{price_span(row)}</td>'
                       f'<td>{"Cart and WhatsApp" if row.get("store") else "WhatsApp"}</td><td>{order_buttons(row)}</td></tr>')
        sections.append(f'<section class="uts-sec"><h2>{esc(label)} <span class="uts-bn" lang="bn" '
                        f'style="color:var(--muted);font-size:16px">{esc(label_bn)}</span></h2>'
                        '<table class="uts-table"><thead><tr><th>Plan</th><th>SaveOnSub price</th><th>Order by</th>'
                        f'<th></th></tr></thead><tbody>{"".join(trs)}</tbody></table></section>')
    dates = sorted({r["approvedOn"] for r in rows})
    main = (f'<main id="main" {MARK}><div class="wrap">{crumbs(("AI Tools Directory", "/" + SLUG), ("All prices", None))}'
            '<h1 style="font-size:clamp(24px,3.6vw,34px)">Every SaveOnSub price, in taka</h1>'
            '<p class="uts-bn" lang="bn" style="font-size:17px;margin-top:4px">SaveOnSub-এর সব দাম, টাকায়</p>'
            f'<p class="uts-lead">{len(rows)} plans with a fixed SaveOnSub price, approved by the owner '
            f'(last change {esc(dates[-1])}). Pay in taka with bKash, Nagad or Rocket. Before you pay, we confirm on WhatsApp '
            'the exact plan, whose account it runs on, its limits and the provider\'s rules. Plans marked "Cart and WhatsApp" '
            'can also be added to the cart on their product page.</p>'
            f'{"".join(sections)}{brand_footer(ix["brand"])}</div></main>')
    return ("SaveOnSub prices for AI tools and subscriptions in taka | SAVEONSUB",
            f"{len(rows)} AI and subscription plans with a fixed taka price, payable by bKash, Nagad or Rocket.", main)


def tool_page(d: dict) -> tuple[str, str, str]:
    main = (f'<main id="main" {MARK}><div class="wrap uts-detail">'
            f'{crumbs(("AI Tools Directory", "/" + SLUG), ("Tool", None))}'
            '<div id="uts-tool"><h1>AI tool details</h1><p class="sub">Loading the tool…</p></div>'
            '<noscript><p class="sub">This page needs JavaScript. Browse the <a href="/ai-tools">AI Tools Directory</a> '
            'or ask us on WhatsApp.</p></noscript>'
            f'{brand_footer(d["index"]["brand"])}</div></main>'
            f'<script src="/{SLUG}/data/tool.js" defer></script>')
    return ("AI tool details | SAVEONSUB", "What an AI tool does, its uses and limits, and its price in taka.", main)


TOOL_JS = r"""(function(){
var box=document.getElementById("uts-tool");if(!box)return;
var slug=new URLSearchParams(location.search).get("t")||"";
function e(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;"}[c];});}
function li(a,bn){return a&&a.length?"<ul"+(bn?' class="uts-bn" lang="bn"':"")+">"+a.map(function(x){return"<li>"+e(x)+"</li>";}).join("")+"</ul>":"";}
function fmt(n){return n.toLocaleString("en-US");}
var PER={month:"/ month",year:"/ year","one-time":"one-time"};
function per(p){return PER[p]||(/^\d+ months$/.test(p)?"for "+p:"");}
function notFound(){box.innerHTML='<h1>Tool not found</h1><p class="sub">Search the <a href="/ai-tools">AI Tools Directory</a> or ask us on WhatsApp.</p>';}
fetch("/ai-tools/data/search.json").then(function(r){return r.json();}).then(function(ix){
 var hit=ix.tools.filter(function(x){return x.s===slug;})[0];if(!hit)return notFound();
 return Promise.all([fetch("/ai-tools/data/c/"+encodeURIComponent(hit.cat)+".json").then(function(r){return r.json();}),
  fetch("/ai-tools/data/prices.json").then(function(r){return r.json();})]).then(function(res){
  var t=res[0].tools.filter(function(x){return x.slug===slug;})[0];if(!t)return notFound();
  var rows=res[1].prices.filter(function(r){return r.tools.indexOf(slug)>-1;});
  document.title=t.name+" — uses, limits and price | SAVEONSUB";
  var h='<h1>'+e(t.name)+'</h1><p class="sub">'+(t.provider?e(t.provider)+" · ":"")+'<a href="/ai-tools/c/'+e(t.category)+'">'+e(hit.cn)+'</a></p>';
  var b=t.status==="closed"?'<span class="uts-badge closed">Closed — not recommended</span>':t.status==="checked"?'<span class="uts-badge ok">Provider price checked '+e(t.checkedOn)+'</span>':'<span class="uts-badge">Provider price not yet verified</span>';
  if(t.free&&t.status==="checked")b+='<span class="uts-badge">Free plan</span>';
  if(t.bangla==="yes")b+='<span class="uts-badge">Works in Bangla</span>';
  h+='<div class="uts-badges" style="margin:10px 0">'+b+'</div>';
  if(t.what.en)h+='<p class="uts-lead" style="font-size:17px">'+e(t.what.en)+'</p>';
  if(t.what.bn)h+='<p class="uts-lead uts-bn" lang="bn">'+e(t.what.bn)+'</p>';
  if(rows.length&&t.status!=="closed"){h+='<h2>Order from SaveOnSub</h2><table class="uts-table"><tbody>'+rows.map(function(r){
   var wa="https://wa.me/"+ix.wa+"?text="+encodeURIComponent("Hi! I want to order "+r.product+" from SaveOnSub.");
   var btn=(r.store&&r.store.length?'<a class="btn btn-primary btn-sm" href="/p/'+e(r.store[0].product)+'">Order on SaveOnSub</a>':'')+
    '<a class="btn btn-ghost btn-sm" href="'+e(wa)+'" rel="noopener" target="_blank">'+(r.store&&r.store.length?"Ask on WhatsApp":"Order on WhatsApp")+'</a>';
   var terms=r.terms?'<br><span class="uts-per">'+e(r.terms.en)+'</span><br><span class="uts-per uts-bn" lang="bn">'+e(r.terms.bn)+'</span>':"";
   return '<tr><td><b>'+e(r.product)+'</b>'+terms+'</td><td><span class="uts-price">৳'+fmt(r.bdt)+'</span> <span class="uts-per">'+per(r.period)+'</span></td><td>'+btn+'</td></tr>';
  }).join("")+'</tbody></table><p class="uts-per" style="margin-top:6px">Paid in taka by bKash, Nagad or Rocket. We confirm the plan, the account it runs on and its limits on WhatsApp before you pay.</p>';}
  h+='<div class="uts-cols"><div><h2>What you can do with it</h2>'+li(t.uses.en)+li(t.uses.bn,1)+'</div>';
  h+='<div><h2>Limits to know before you pay</h2>'+(li(t.limits.en)+li(t.limits.bn,1)||'<p class="sub">No limits recorded yet.</p>')+'</div></div>';
  if(t.plans&&t.plans.length){h+='<h2>The provider\'s own prices</h2><p class="uts-per">Checked on '+e(t.checkedOn)+' on the provider\'s site. Taka figures are rough conversions at ৳'+e(ix.rate)+' per US dollar, before Bangladesh VAT and card charges; what you pay the provider can change with country, tax and card.</p><table class="uts-table"><tbody>'+
   t.plans.map(function(p){var price=[];if(p.usd!=null)price.push(p.usd===0?"Free":"USD "+p.usd+(p.period?" / "+e(p.period):"")+(ix.rate?' <span class="uts-per">(about ৳'+fmt(Math.round(p.usd*ix.rate))+")</span>":""));
    if(p.bdtOfficial!=null)price.push("official ৳"+fmt(p.bdtOfficial)+(p.period?" / "+e(p.period):""));
    return '<tr><td><b>'+e(p.name)+'</b>'+(p.limits?'<br><span class="uts-per">'+e(p.limits)+'</span>':'')+'</td><td>'+price.join(" · ")+'</td></tr>';}).join("")+'</tbody></table>';}
  if(t.officialUrl)h+='<p class="mt2"><a href="'+e(t.officialUrl)+'" rel="noopener nofollow" target="_blank">Official site ↗</a></p>';
  if(t.alternatives&&t.alternatives.length){h+='<h2>Compare with</h2><p>'+t.alternatives.map(function(s){var a=ix.tools.filter(function(x){return x.s===s;})[0];
   return a?'<a href="/ai-tools/tool?t='+encodeURIComponent(s)+'">'+e(a.n)+'</a>':"";}).filter(Boolean).join(" · ")+'</p>';}
  box.innerHTML=h;
 });}).catch(function(){box.innerHTML='<h1>Could not load this tool</h1><p class="sub">Please refresh, or ask us on WhatsApp.</p>';});
})();
"""


# ------------------------------------------------------------------ shell + writing

def render(shell: str, title: str, desc: str, url: str, main: str, index: bool, ld: dict | None) -> str:
    t = shell
    t = re.sub(r"<title>.*?</title>", f"<title>{esc(title)}</title>", t, count=1, flags=re.S)
    t = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(desc)}">', t, count=1)
    t = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{esc(title)}">', t, count=1)
    t = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{esc(desc)}">', t, count=1)
    t = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', t, count=1)
    t = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', t, count=1)
    t = re.sub(r'<link rel="alternate" hreflang="[^"]*" href="[^"]*">\s*', "", t)
    t = re.sub(r'<meta name="robots"[^>]*>\s*', "", t)
    t = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', "", t, flags=re.S)
    t = re.sub(r"<script>\s*let cat0 = .*?</script>", "", t, count=1, flags=re.S)
    # The shell's own page styles belong to /all; ours replace them.
    t = re.sub(r"<style>.*?</style>", "", t, count=1, flags=re.S)
    robots = '<meta name="robots" content="index,follow">' if index else '<meta name="robots" content="noindex,follow">'
    head = robots + CSS
    if ld:
        head += f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
    t = t.replace("</head>", head + "\n</head>", 1)
    # Nested pages: make every relative link root-absolute so it works at any depth.
    t = re.sub(r'(\s(?:href|src)=")(?!https?:|/|#|mailto:|tel:|data:|javascript:)([^"]+)"', r'\1/\2"', t)
    t = re.sub(r"(location\.href=')(?!https?:|/|#)([^']+)'", r"\1/\2'", t)
    new, n = re.subn(r"<main\b[^>]*>.*?</main>", main.replace("\\", "\\\\"), t, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("[ai-tools] <main> not found in shell")
    return new


def page_ld(name: str, url: str, desc: str, trail: list[tuple[str, str]]) -> dict:
    crumbs_ld = [{"@type": "ListItem", "position": i + 1, "name": n, "item": u}
                 for i, (n, u) in enumerate([("Home", f"{BASE}/"), *trail])]
    return {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": name, "url": url, "description": desc, "inLanguage": ["en-BD", "bn-BD"]},
        {"@type": "BreadcrumbList", "itemListElement": crumbs_ld}]}


def pages(d: dict) -> dict[str, tuple[str, str, str, bool]]:
    """rel path (no .html) -> (title, desc, main, indexable)."""
    out = {}
    out[SLUG] = (*hub(d), True)
    for c in d["index"]["categories"]:
        out[f"{SLUG}/c/{c['key']}"] = (*category_page(d, c), True)
    for n in d["index"]["needs"]:
        out[f"{SLUG}/need/{n['key']}"] = (*need_page(d, n), True)
    out[f"{SLUG}/tasks"] = (*tasks_page(d), True)
    out[f"{SLUG}/prices"] = (*prices_page(d), True)
    out[f"{SLUG}/tool"] = (*tool_page(d), False)
    return out


def write_data(d: dict) -> None:
    ix = d["index"]
    cats = {c["key"]: c["en"] for c in ix["categories"]}
    search = {"wa": SUPPORT_PHONE_DIGITS, "rate": ix["cardRate"]["bdtPerUsd"], "tools": [
        {"s": t["slug"], "n": t["name"], "cat": t["category"], "cn": cats.get(t["category"], ""), "c": cats.get(t["category"], ""),
         "w": t["what"].get("en", ""),
         "k": " ".join([t["name"], t["slug"], cats.get(t["category"], ""), t["what"].get("en", ""), *t["needs"]]).lower()}
        for t in ix["tools"]]}
    data = SITE / SLUG / "data"
    (data / "c").mkdir(parents=True, exist_ok=True)
    (data / "search.json").write_text(json.dumps(search, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for c in ix["categories"]:
        tools = [t for t in d["full"].values() if t["category"] == c["key"]]
        (data / "c" / f"{c['key']}.json").write_text(json.dumps({"tools": tools}, ensure_ascii=False, separators=(",", ":")),
                                                     encoding="utf-8")
    public_rows = [{k: r[k] for k in ("ref", "product", "bdt", "period", "tools", "terms")} |
                   {"store": [{"product": s["product"]} for s in r["store"]]} for r in d["prices"]["prices"]]
    (data / "prices.json").write_text(json.dumps({"prices": public_rows}, ensure_ascii=False, separators=(",", ":")),
                                      encoding="utf-8")
    (data / "tool.js").write_text(TOOL_JS, encoding="utf-8")


def link_in(d: dict) -> None:
    """Footer link on every page that has the store footer, plus a pointer on /all."""
    for page in SITE.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        if "data-ai-tools-link" in text:
            continue
        rel = page.relative_to(SITE)
        bn = rel.parts[0] == "bn"
        label = "AI টুল ডিরেক্টরি" if bn else "AI Tools Directory"
        # Relative to the site root, like the footer's other links, so it resolves from any folder.
        href = "../" * (len(rel.parts) - 1) + SLUG
        new, n = re.subn(r'(<b>(?:Store|স্টোর)</b>\s*)', lambda m: f'{m.group(1)}<a href="{href}" data-ai-tools-link>'
                         f'{label}</a>\n      ', text, count=1)
        if n:
            page.write_text(new, encoding="utf-8")
    page = SITE / "all.html"
    text = page.read_text(encoding="utf-8")
    anchor = '<div class="crumbs"><a href="./">Home</a> › All Subscriptions</div>'
    if anchor in text and "data-ai-tools-pointer" not in text:
        text = text.replace(anchor, anchor + '<p data-ai-tools-pointer class="sub" style="margin:8px 0 0">Comparing tools first? '
                            f'<a href="/{SLUG}">Browse the AI Tools Directory: {d["index"]["toolCount"]} tools by job →</a></p>', 1)
        page.write_text(text, encoding="utf-8")


def product_categories(d: dict) -> dict[str, list[str]]:
    """Store product id -> directory categories of the tools its approved price rows name."""
    order = [c["key"] for c in d["index"]["categories"]]
    category = {t["slug"]: t["category"] for t in d["index"]["tools"]}
    found: dict[str, set[str]] = {}
    for row in d["prices"]["prices"]:
        keys = {category[s] for s in row.get("tools") or [] if category.get(s) in order}
        for store in row.get("store") or []:
            found.setdefault(store["product"], set()).update(keys)
    return {p: sorted(keys, key=order.index)[:CROSS_MAX] for p, keys in found.items() if keys}


def store_category_keys(d: dict, text: str, products: dict[str, list[str]]) -> list[str]:
    """Directory categories that hold the most products listed on one staged /c page."""
    order = [c["key"] for c in d["index"]["categories"]]
    count: dict[str, int] = {}
    for product in dict.fromkeys(PRODUCT_HREF.findall(text)):
        for key in products.get(product, []):
            count[key] = count.get(key, 0) + 1
    return sorted(count, key=lambda k: (-count[k], order.index(k)))[:CROSS_MAX]


def crosslink_targets(d: dict) -> dict[str, list[str]]:
    """Staged store page (rel path, no .html) -> directory category keys it links, English and Bangla.

    /p pages: from the product's approved price rows. /c pages: from the products the staged
    English category page lists, so the Bangla page gets the same categories.
    """
    products = product_categories(d)
    pages_ = {f"p/{product}": keys for product, keys in products.items()}
    for page in sorted((SITE / "c").glob("*.html")):
        pages_[f"c/{page.stem}"] = store_category_keys(d, page.read_text(encoding="utf-8"), products)
    return {f"{prefix}{rel}": keys for rel, keys in pages_.items() if keys for prefix in ("", "bn/")}


def crosslink_html(d: dict, rel: str, keys: list[str]) -> str:
    bn = rel.startswith("bn/")
    up = "../" * rel.count("/")
    names = {c["key"]: c["bn" if bn else "en"] for c in d["index"]["categories"]}
    links = " · ".join(f'<a href="{up}{SLUG}/c/{k}">{esc(names[k])}</a>' for k in keys)
    lead = ("একই কাজের আরও টুল দেখুন AI টুল ডিরেক্টরিতে:" if bn
            else "See more tools for the same job in the AI Tools Directory:")
    return f'<p {CROSS} style="margin:18px 0 0;color:var(--muted)">{lead} {links}</p>'


def cross_link(d: dict) -> int:
    """One short line at the end of the page container on matching /c and /p pages (both languages).

    Runs as its own late build step (`--crosslinks`): earlier steps match the end of <main>.
    """
    done = 0
    for rel, keys in crosslink_targets(d).items():
        page = SITE / f"{rel}.html"
        if not page.exists():
            continue
        text = page.read_text(encoding="utf-8")
        tails = list(CROSS_TAIL.finditer(text))
        if CROSS in text or len(tails) != 1:
            continue
        at = tails[0].start()
        page.write_text(text[:at] + "\n" + crosslink_html(d, rel, keys) + text[at:], encoding="utf-8")
        done += 1
    return done


def mark_withdrawn(d: dict) -> int:
    """Removed listings keep their URL but say plainly that SaveOnSub no longer sells them."""
    done = 0
    for item in d["prices"].get("remove_products") or []:
        for prefix, key in (("", "reason_en"), ("bn/", "reason_bn")):
            page = SITE / f"{prefix}p/{item['product']}.html"
            if not page.exists():
                continue
            text = page.read_text(encoding="utf-8")
            if "data-utsho-withdrawn" in text:
                continue
            note = (f'<div class="notice mt2" data-utsho-withdrawn role="note"><b>{esc(item[key])}</b> '
                    f'<a href="/{prefix}all">{"অন্য সাবস্ক্রিপশন দেখুন" if prefix else "See other subscriptions"}</a></div>')
            new, n = re.subn(r"(<main\b.*?</h1>)", lambda m: m.group(1) + note, text, count=1, flags=re.S)
            if n:
                page.write_text(new, encoding="utf-8")
                done += 1
    return done


def add_to_sitemap(urls: list[str], lastmod: str) -> None:
    sm = SITE / "sitemap.xml"
    text = sm.read_text(encoding="utf-8")
    add = "".join(f"<url><loc>{u}</loc><lastmod>{lastmod}</lastmod><changefreq>weekly</changefreq>"
                  f"<priority>{'0.7' if u == HUB_URL else '0.5'}</priority></url>"
                  for u in urls if f"<loc>{u}</loc>" not in text)
    if add:
        sm.write_text(text.replace("</urlset>", add + "</urlset>", 1), encoding="utf-8")


def build() -> int:
    d = load()
    shell = (SITE / SHELL_FROM).read_text(encoding="utf-8")
    indexed = []
    for rel, (title, desc, main, index) in pages(d).items():
        url = f"{BASE}/{rel}"
        trail = [("AI Tools Directory", HUB_URL)] + ([] if rel == SLUG else [(title.split(" | ")[0], url)])
        ld = page_ld(title.split(" | ")[0], url, desc, trail) if index else None
        path = SITE / f"{rel}.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render(shell, title, desc, url, main, index, ld), encoding="utf-8")
        if index:
            indexed.append(url)
    write_data(d)
    link_in(d)
    mark_withdrawn(d)
    add_to_sitemap(indexed, d["index"]["updated"])
    return len(indexed)


# ------------------------------------------------------------------ check

def check_crosslinks(d: dict) -> list[str]:
    errors = []
    for rel, keys in crosslink_targets(d).items():
        page = SITE / f"{rel}.html"
        if not page.exists():
            continue
        text = page.read_text(encoding="utf-8")
        block = re.search(rf"<p {CROSS}[^>]*>.*?</p>", text, re.S)
        if not block or text.count(CROSS) != 1:
            errors.append(f"{rel}: link to its AI Tools Directory category missing")
            continue
        up = "../" * rel.count("/")
        if re.findall(r'href="([^"]+)"', block.group(0)) != [f"{up}{SLUG}/c/{k}" for k in keys]:
            errors.append(f"{rel}: AI Tools Directory category links do not match the source data")
        for k in keys:
            if not (SITE / SLUG / "c" / f"{k}.html").exists():
                errors.append(f"{rel}: links a directory category page that is not staged: {k}")
    return errors


def check(crosslinks: bool = True) -> list[str]:
    errors = []
    d = load()
    expected = pages(d)
    rows = d["rows"]
    sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
    for rel, (_, _, _, index) in expected.items():
        path = SITE / f"{rel}.html"
        if not path.exists():
            errors.append(f"{rel}.html missing")
            continue
        text = path.read_text(encoding="utf-8")
        url = f"{BASE}/{rel}"
        if f'<link rel="canonical" href="{url}">' not in text:
            errors.append(f"{rel}: canonical missing")
        robots = 'content="index,follow"' if index else 'content="noindex,follow"'
        if robots not in text:
            errors.append(f"{rel}: robots should be {robots}")
        if index != (f"<loc>{url}</loc>" in sitemap):
            errors.append(f"{rel}: sitemap entry {'missing' if index else 'must not exist'}")
        main = re.search(r"<main\b.*?</main>", text, re.S)
        if not main or MARK not in main.group(0):
            errors.append(f"{rel}: directory <main> missing")
            continue
        body = re.sub(r"<script.*?</script>", "", main.group(0), flags=re.S)
        spans = re.findall(r'<span class="uts-price" data-utsho-ref="([0-9.]+)">৳([0-9,]+)</span>', body)
        for ref, amount in spans:
            if ref not in rows or rows[ref]["bdt"] != int(amount.replace(",", "")):
                errors.append(f"{rel}: price {amount} for {ref} is not the UTSHO-approved price")
        loose = re.sub(r'<span class="uts-price" data-utsho-ref="[0-9.]+">৳[0-9,]+</span>', "", body)
        if re.search(r"৳\s?[0-9০-৯]", loose):
            errors.append(f"{rel}: a taka amount outside an approved price span")
        if OTHER_UNITS.search(body):
            errors.append(f"{rel}: another business unit appears")
        for href in re.findall(r'href="/p/([a-z0-9-]+)"', body):
            if not (SITE / "p" / f"{href}.html").exists():
                errors.append(f"{rel}: dead product link /p/{href}")
    prices_page_text = (SITE / f"{SLUG}/prices.html").read_text(encoding="utf-8") if (SITE / f"{SLUG}/prices.html").exists() else ""
    listed = set(re.findall(r'data-utsho-ref="([0-9.]+)"', prices_page_text))
    if listed != set(rows):
        errors.append(f"prices: {len(set(rows) - listed)} approved price(s) not listed on /{SLUG}/prices")
    for item in d["prices"].get("remove_products") or []:
        for prefix in ("", "bn/"):
            page = SITE / f"{prefix}p/{item['product']}.html"
            if page.exists():
                text = page.read_text(encoding="utf-8")
                if "data-utsho-withdrawn" not in text:
                    errors.append(f"{prefix}p/{item['product']}: removed listing without its notice")
                if "cartAdd(" in text:
                    errors.append(f"{prefix}p/{item['product']}: removed listing still has a cart action")
    if crosslinks:
        errors += check_crosslinks(d)
    for name in ("search.json", "prices.json", "tool.js"):
        if not (SITE / SLUG / "data" / name).exists():
            errors.append(f"data/{name} missing")
    for f in (SITE / SLUG / "data").rglob("*"):
        if f.is_file() and OTHER_UNITS.search(f.read_text(encoding="utf-8")):
            errors.append(f"data/{f.name}: another business unit appears")
    return errors


def main(argv: list[str]) -> int:
    if not (SRC / "directory" / "index.json").exists():
        raise SystemExit("[ai-tools] ops/utsho/directory missing: run UTSHO scripts/export_sos_site.py")
    if "--crosslinks" in argv:
        d = load()
        n = cross_link(d)
        errors = check_crosslinks(d)
        for e in errors:
            print("[ai-tools] FAIL " + e)
        print(f"[ai-tools] linked {n} store page(s) to their directory category")
        return 1 if errors else 0
    if "--check" not in argv:
        n = build()
        print(f"[ai-tools] staged {n} indexable directory page(s) + 1 noindex tool page")
    # The build step runs before `--crosslinks`, so only `--check` looks for those links.
    errors = check(crosslinks="--check" in argv)
    for e in errors:
        print("[ai-tools] FAIL " + e)
    if errors:
        return 1
    print("[ai-tools] PASS — directory staged from UTSHO; every price is a UTSHO-approved price")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
