#!/usr/bin/env python3
"""Brand takedowns (CEO 2026-12-14): brands SaveOnSub no longer offers.

Manifests: ops/BRAND-TAKEDOWN-*.json, one per CEO decision (products, guides, directory
tools, brand_pattern, redirect targets):
  ops/BRAND-TAKEDOWN-2026-12-14.json                Grammarly and Canva (brand complaints)
  ops/BRAND-TAKEDOWN-2026-12-14-LOCAL-PAYABLE.json  Hoichoi, Chorki, Bongo, Foodpanda pro,
                                                    Spotify, YouTube Premium / Music (payable
                                                    in Bangladesh without an international card)
The build enforces every manifest the same way it enforces the price HOLD, so a later
catalog, pricebook or copy change cannot bring the pages back.

Three build steps:
  python brand_takedown.py --catalog
      Runs right after apply_pricing_v2.py, on the build working copy of catalog.json:
      drops the taken-down products and every list entry (bundle contents, FAQs,
      keywords) of other products that names either brand, so no page, card, price
      list, search index or browser catalog is generated from them.
  python brand_takedown.py --early
      Runs right after stage_deploy.py: removes the cards, links and offers below from
      every other staged page before the cohort steps and audits read them.
  python brand_takedown.py
      Runs last, on _site: deletes the taken-down product, mode and guide pages and
      removes every remaining card, link, list row, FAQ, ItemList entry, sitemap URL,
      llms.txt line and offer wording that names either brand, then checks.
  python brand_takedown.py --check
      Re-verifies _site without writing.

Only the /ai-tools directory may still name the brands, as plain facts with no
SaveOnSub price or order button (ai_tools_directory.py drops those price rows).
Old URLs answer 301 (to /all or /bn/all, or a manifest's guide_redirects target)
through _redirects: Cloudflare Pages _redirects supports only redirects and 200
proxies, not 410.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
CATALOG = ROOT / "catalog.json"
MANIFESTS = sorted((ROOT / "ops").glob("BRAND-TAKEDOWN-*.json"), key=lambda p: (len(p.name), p.name))
TEXT_SUFFIX = {".html", ".js", ".txt", ".xml", ".json", ".webmanifest"}


def in_directory(rel: str) -> bool:
    """The /ai-tools directory may name the tools as facts; it is checked to be offer-free."""
    return rel == "ai-tools.html" or rel.startswith("ai-tools/")


def manifests() -> list[dict]:
    out = []
    for path in MANIFESTS:
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in ("products", "guides", "directory_tools"):
            if not isinstance(data.get(key), list) or not all(isinstance(v, str) and v for v in data[key]):
                raise SystemExit(f"[brand-takedown] {path.name}: {key} must be a list of ids")
        if not isinstance(data.get("brand_pattern"), str) or not data["brand_pattern"]:
            raise SystemExit(f"[brand-takedown] {path.name}: brand_pattern missing")
        re.compile(data["brand_pattern"])
        out.append(data)
    if not out:
        raise SystemExit("[brand-takedown] no ops/BRAND-TAKEDOWN-*.json manifest")
    return out


MANIFEST_LIST = manifests()
M = {key: [v for m in MANIFEST_LIST for v in m[key]] for key in ("products", "guides", "directory_tools")}
PATTERN = "|".join(f"(?:{m['brand_pattern']})" for m in MANIFEST_LIST)
BRAND = re.compile(PATTERN, re.I)
IDS = M["products"] + M["guides"]
_ID = "|".join(re.escape(i) for i in sorted(IDS, key=len, reverse=True))
# Any href/url to a removed page: absolute or relative, with or without /bn, p/, modes/, blog/, .html.
TARGET = (r'(?:https://saveonsub\.com)?(?:\.\./|\./|/)*(?:bn/)?(?:p/|modes/|blog/)?'
          rf'(?:{_ID})(?:\.html)?(?:[?#][^"]*)?')
HREF = rf'href="{TARGET}"'

BLOCKS = [
    # whole cards / rows / list items that carry a link to a removed page or name a brand
    re.compile(rf'<div class="pcard"[^>]*>(?:(?!<div class="pcard").)*?{HREF}.*?</div></div>', re.S),
    re.compile(rf'<div class="tcard">(?:(?!<div class="tcard">).)*?{HREF}[^>]*>.*?</a></div>', re.S),
    re.compile(r'<div class="pcard"[^>]*>\s*<span class="icon">[^<]*</span>\s*<h3>[^<]*(?:' + PATTERN + r')[^<]*</h3>'
               r'.*?</div></div>', re.S | re.I),
    re.compile(r'<tr>(?:(?!</tr>).)*?(?:' + HREF + r'|' + PATTERN + r')(?:(?!<tr>).)*?</tr>', re.S | re.I),
    re.compile(r'<li>(?:(?!</li>).)*?(?:' + HREF + r'|' + PATTERN + r')(?:(?!<li>).)*?</li>', re.S | re.I),
    re.compile(r'<details>(?:(?!</details>).)*?(?:' + PATTERN + r')(?:(?!<details>).)*?</details>', re.S | re.I),
    re.compile(rf'<a\b[^>]*{HREF}[^>]*>.*?</a>', re.S),
]

# Offer/marketing sentences that name a brand outside a removable block. Each is
# replaced with brand-free wording; anything left is caught by check().
PROSE = [
    (r"ChatGPT, Claude, Netflix, Canva, Midjourney", "ChatGPT, Claude, Netflix, Midjourney"),
    (r"ChatGPT, Netflix, Canva, Midjourney", "ChatGPT, Netflix, Midjourney"),
    (r"ChatGPT, Claude, Canva and more", "ChatGPT, Claude, Gemini and more"),
    (r"ChatGPT, Claude, Gemini, Canva, Midjourney", "ChatGPT, Claude, Gemini, Midjourney"),
    (r"ChatGPT, Gemini, Claude, Canva, Netflix", "ChatGPT, Gemini, Claude, Netflix"),
    (r"ChatGPT, Gemini, Claude, Canva and Netflix", "ChatGPT, Gemini, Claude and Netflix"),
    (r"ChatGPT, Claude, Gemini or Canva", "ChatGPT, Claude or Gemini"),
    (r"ChatGPT, Gemini বা Canva", "ChatGPT বা Gemini"),
    (r"ChatGPT, Canva, Netflix", "ChatGPT, Netflix, Gemini"),
    (r"ChatGPT, Netflix, Canva", "ChatGPT, Netflix, Gemini"),
    (r"ChatGPT, Canva, Netflix…", "ChatGPT, Netflix, Gemini…"),
    (r"Claude Pro, Canva Pro-র মতো", "Claude Pro-র মতো"),
    (r", Canva Education and the ChatGPT free tier", " and the ChatGPT free tier"),
    (r"Copilot for students, Canva Edu, Spotify student", "Copilot for students, Spotify student"),
    (r"GitHub Copilot \(free for students via Student Pack\), Canva Education \(free for eligible institutions\), and",
     "GitHub Copilot (free for students via Student Pack), and"),
    (r"GitHub Copilot Pro \(via Student Pack\), Canva Education, and", "GitHub Copilot Pro (via Student Pack) and"),
    (r"\s*· <b>Canva Education</b> — free Pro for eligible institutions\.", ""),
    (r", Canva Education is free for eligible institutions\.", "."),
    (r"(\w), Canva(?: Pro)?(,| and| or| সহ)", r"\1\2"),
    (r"Starter Bundle ChatGPT \+ Canva, ", ""),
    (r"Bundles Prices in Bangladesh: Starter Bundle ChatGPT \+ Canva", "Bundles Prices in Bangladesh"),
    (r"AI Writing Prices in Bangladesh: Grammarly Premium", "AI Writing Prices in Bangladesh"),
    (r"(?:Compare )?Grammarly Premium, (QuillBot Premium)", r"Compare \1"),
    (r"বাংলাদেশে Grammarly Premium, (QuillBot Premium)", r"বাংলাদেশে \1"),
    (r"\['canva', 'ক্যানভা'\],\s*", ""),
    (r"আমার ক্যানভা লাগবে", "আমার নেটফ্লিক্স লাগবে"),
    (r", ক্যানভা এডু,", ","),
    (r"\['canva-pro',\s*'perplexity-pro',\s*'spotify'\]", "['perplexity-pro','spotify']"),
    (r"\['canva-pro',\s*'perplexity-pro'\]", "['perplexity-pro']"),
    (r'alt="bundle-starter"; why="ChatGPT writes scripts/captions; add Canva later via the Starter Bundle\.";',
     'alt="bundle-research"; why="ChatGPT writes scripts/captions; add Perplexity later for research.";'),
    (r'alt="bundle-starter"; why="ChatGPT স্ক্রিপ্ট ও ক্যাপশন লিখে দেয়; পরে স্টার্টার বান্ডেল থেকে Canva যোগ করতে পারেন।";',
     'alt="bundle-research"; why="ChatGPT স্ক্রিপ্ট ও ক্যাপশন লিখে দেয়; পরে রিসার্চের জন্য Perplexity যোগ করতে পারেন।";'),
    (r'alt="canva-pro";', 'alt="chatgpt-plus";'),
    # Local-payable delist (2026-12-14): Spotify / YouTube Premium wording on pages that stay.
    # Runs after the Canva rules above, so it matches the text those rules leave behind.
    (r"Copilot for students, Spotify student", "Copilot for students"),
    (r"\s*· <b>Spotify Student</b> — official BD ৳109/mo\.", ""),
    (r" Spotify's official BD student price is ৳109/month\.", ""),
    (r"free tiers, GitHub Copilot \(free for students via Student Pack\), and Spotify's free ad-supported tier\.",
     "free tiers and GitHub Copilot (free for students via Student Pack)."),
    (r"\['perplexity-pro',\s*'spotify'\]", "['perplexity-pro']"),
    (r"\['spotify', 'স্পটিফাই'\],\s*", ""),
]
PROSE_RE = [(re.compile(a), b) for a, b in PROSE]
LDJSON = re.compile(r'(<script[^>]+application/ld\+json[^>]*>)(.*?)(</script>)', re.S)
CATALOG_JS = re.compile(r"(const CATALOG = )(\{.*?\})(;\s*)$", re.S | re.M)
TARGET_RE = re.compile(TARGET)


def names_brand(node) -> bool:
    return bool(BRAND.search(json.dumps(node, ensure_ascii=False)))


def names_target(node) -> bool:
    s = json.dumps(node, ensure_ascii=False)
    return any(re.search(rf'"(?:https://saveonsub\.com)?/(?:bn/)?(?:p|modes|blog)/{re.escape(i)}(?:\.html)?"', s)
               for i in IDS)


def prune(node):
    """Drop list entries that name a brand or link to a removed page (JSON-LD, catalog)."""
    if isinstance(node, dict):
        for k, v in list(node.items()):
            node[k] = prune(v)
        if isinstance(node.get("itemListElement"), list):
            for i, e in enumerate(node["itemListElement"], 1):
                if isinstance(e, dict) and "position" in e:
                    e["position"] = i
            if "numberOfItems" in node:
                node["numberOfItems"] = len(node["itemListElement"])
        return node
    if isinstance(node, list):
        return [prune(v) for v in node
                if not (isinstance(v, (dict, str)) and (names_brand(v) or names_target(v) or v in IDS))]
    return node


# ------------------------------------------------------------------ catalog step

def catalog_step() -> int:
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    drop = set(M["products"])
    before = len(data["products"])
    data["products"] = [prune(p) for p in data["products"] if p.get("id") not in drop]
    data.setdefault("meta", {})["brand_takedown_removed"] = before - len(data["products"])
    left = [p["id"] for p in data["products"] if names_brand(p) or names_target(p)]
    if left:
        raise SystemExit(f"[brand-takedown] catalog products still name a removed brand: {left}")
    CATALOG.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return before - len(data["products"])


# ------------------------------------------------------------------ _site step

def clean_html(t: str, prose: bool = True) -> str:
    t = LDJSON.sub(lambda m: m.group(1) + _ld(m.group(2)) + m.group(3), t)
    for rx in BLOCKS:
        t = rx.sub("", t)
    for rx, new in PROSE_RE if prose else ():
        t = rx.sub(new, t)
    t = re.sub(r"<ul([^>]*)>\s*</ul>", "", t)
    return t


def _ld(raw: str) -> str:
    if not (BRAND.search(raw) or TARGET_RE.search(raw)):
        return raw
    try:
        data = json.loads(raw.replace("<\\/", "</"))
    except ValueError:
        return raw
    out = json.dumps(prune(data), ensure_ascii=False)
    return out.replace("</", "<\\/") if "<\\/" in raw else out


def stage(site: Path, delete: bool = True) -> int:
    """delete=False (early run, right after stage_deploy.py) removes cards, links, rows and structured
    data from every other page but keeps the removed pages on disk (later cohort steps still harden
    them) and leaves wording alone (later steps rewrite it). The last run deletes the pages, rewrites
    the remaining brand wording and is followed by check()."""
    removed = 0
    for i in IDS:
        for f in list(site.rglob(f"{i}.html")):
            if delete:
                f.unlink()
                removed += 1
    cat_js = site / "assets" / "catalog.js"
    m = CATALOG_JS.search(cat_js.read_text(encoding="utf-8"))
    if m:  # belt and braces: the catalog step already removed them before catalog.js was built
        t = cat_js.read_text(encoding="utf-8")
        cat = prune(json.loads(m.group(2)))
        cat["products"] = [p for p in cat["products"] if p.get("id") not in set(M["products"])]
        cat_js.write_text(t[:m.start(2)] + json.dumps(cat, ensure_ascii=False, separators=(",", ":")) + t[m.end(2):],
                          encoding="utf-8", newline="\n")
        if not delete:
            # Committed pages carry the source catalog's product count ("All 72 ", numberOfItems);
            # cross_unit_quarantine.py later maps the browser-catalog count, so align them first.
            import cross_unit_quarantine as cuq
            gone = json.loads(CATALOG.read_text(encoding="utf-8")).get("meta", {}).get("brand_takedown_removed", 0)
            cuq.fix_counts(site, len(cat["products"]) + gone, len(cat["products"]))
    for f in site.rglob("*"):
        rel = f.relative_to(site).as_posix()
        if (not f.is_file() or f.suffix not in TEXT_SUFFIX or f.name == "_redirects"
                or in_directory(rel) or rel == "assets/catalog.js" or f.stem in IDS):
            continue
        t = f.read_text(encoding="utf-8")
        if not (BRAND.search(t) or TARGET_RE.search(t)):
            continue
        if f.suffix == ".xml":
            new = re.sub(r"\s*<url>(?:(?!</url>).)*?</url>",
                         lambda u: "" if re.search(rf"<loc>https://saveonsub\.com/(?:bn/)?(?:p|modes|blog)/(?:{_ID})</loc>",
                                                   u.group(0)) else u.group(0), t, flags=re.S)
        elif f.suffix == ".txt":
            lines = [ln for ln in t.splitlines(keepends=True) if not TARGET_RE.search(ln) or "saveonsub.com" not in ln]
            new = "".join(lines)
            for rx, rep in PROSE_RE if delete else ():
                new = rx.sub(rep, new)
        else:
            new = clean_html(t, prose=delete)
        if new != t:
            f.write_text(new, encoding="utf-8")
    import cross_unit_quarantine as cuq
    cuq.refresh_sw_cache(site)
    return removed


def check(site: Path) -> list[str]:
    errors = []
    for i in IDS:
        for f in site.rglob(f"{i}.html"):
            errors.append(f"{f.relative_to(site).as_posix()}: removed page staged")
    rows = _taken_down_price_refs()
    for f in site.rglob("*"):
        if not f.is_file() or f.suffix not in TEXT_SUFFIX or f.name == "_redirects":
            continue
        rel = f.relative_to(site).as_posix()
        t = f.read_text(encoding="utf-8", errors="ignore")
        if in_directory(rel):
            for ref in rows:
                if f'data-utsho-ref="{ref}"' in t or f'"ref":"{ref}"' in t:
                    errors.append(f"{rel}: SaveOnSub price row {ref} for a removed brand")
            for i in M["products"]:
                if re.search(rf'/p/{re.escape(i)}\b', t):
                    errors.append(f"{rel}: order link to removed product {i}")
            continue
        hit = BRAND.search(t)
        if hit:
            errors.append(f"{rel}: names a removed brand: …{t[max(0, hit.start() - 60):hit.end() + 60]!r}…")
        link = re.search(HREF, t) or re.search(rf"https://saveonsub\.com/(?:bn/)?(?:p|modes|blog)/(?:{_ID})\b", t)
        if link:
            errors.append(f"{rel}: links to a removed page: {link.group(0)}")
    red = (site / "_redirects").read_text(encoding="utf-8") if (site / "_redirects").exists() else ""
    for rule in redirect_rules():
        if rule not in red:
            errors.append(f"_redirects: missing '{rule}'")
    return errors


def _taken_down_price_refs() -> set[str]:
    prices = json.loads((ROOT / "ops" / "utsho" / "sos-prices.json").read_text(encoding="utf-8"))
    return {r["ref"] for r in prices["prices"] if taken_down_row(r)}


def taken_down_row(row: dict) -> bool:
    """A UTSHO price row SaveOnSub may no longer show (used by ai_tools_directory.py)."""
    return (any(s.get("product") in M["products"] for s in row.get("store") or [])
            or bool(set(row.get("tools") or []) & set(M["directory_tools"])))


def redirect_rules() -> list[str]:
    rules = []
    for m in MANIFEST_LIST:
        en, bn = m["redirect_to"]["en"], m["redirect_to"]["bn"]
        for pid in m["products"]:
            rules += [f"/p/{pid} {en} 301", f"/p/{pid}.html {en} 301",
                      f"/bn/p/{pid} {bn} 301", f"/bn/p/{pid}.html {bn} 301",
                      f"/modes/{pid} {en} 301", f"/modes/{pid}.html {en} 301"]
        for g in m["guides"]:
            to = (m.get("guide_redirects") or {}).get(g, en)
            rules += [f"/blog/{g} {to} 301", f"/blog/{g}.html {to} 301"]
    return rules


def main(argv: list[str]) -> int:
    if "--catalog" in argv:
        n = catalog_step()
        print(f"[brand-takedown] dropped {n} product(s) and every brand mention from the build catalog")
        return 0
    if not (SITE / "assets" / "catalog.js").exists():
        raise SystemExit("[brand-takedown] _site missing; run the build first")
    if "--early" in argv:
        stage(SITE, delete=False)
        print("[brand-takedown] early pass: taken-down brand cards, links and offers removed from staged pages")
        return 0
    if "--check" not in argv:
        n = stage(SITE)
        print(f"[brand-takedown] removed {n} page(s) and every taken-down brand card, link and offer from _site")
    errors = check(SITE)
    if errors:
        print("\n".join(errors[:60]), file=sys.stderr)
        raise SystemExit(f"[brand-takedown] FAIL — {len(errors)} issue(s)")
    print(f"[brand-takedown] PASS — {len(M['products'])} taken-down products: no page, link, price or offer in _site; old URLs 301")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
