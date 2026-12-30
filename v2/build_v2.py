#!/usr/bin/env python3
"""SaveOnSub v2 preview generator (standalone, additive, standard library only).

  python v2/build_v2.py            full preview in v2/_site/ (serve it with `python v2/serve.py`)
  python v2/build_v2.py --demo DIR portable sample with placeholders instead of protected facts (opens from disk)

Reads the governed build output `_site/` and the price authority read-only; writes only inside v2/_site/ (or DIR).
Every page is `noindex,nofollow` and carries the live page's own title, description, H1 and canonical URL.
It is not part of `build_site.py` and nothing in the live pipeline references it.
"""
from __future__ import annotations

import argparse
import json
import posixpath
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
V2 = Path(__file__).resolve().parent
sys.path.insert(0, str(V2))
SRC = V2 / "ops"    # sources; `ops` and `_site` are folder names the governed staging step never copies
OUT = V2 / "_site"  # preview output (git-ignored)

from lib import data  # noqa: E402
from lib.pages import Site, rel_of, url_of  # noqa: E402
from lib.render import Locale, esc, icon, jsonld, keys, label, load_locales, render  # noqa: E402

NAV = [("all", "/all"), ("prices", "/prices"), ("how", "/how-to-order"), ("guides", "/blog/"), ("faq", "/faq")]
MORE = [("students", "/students"), ("offers", "/offers"), ("about", "/about"), ("contact", "/contact")]
POLICIES = [("refund", "/refund"), ("warranty", "/warranty"), ("terms", "/terms"), ("privacy", "/privacy")]
EN_FONTS = ["inter-latin-wght-normal.woff2"]
BN_FONTS = ["noto-sans-bengali-bengali-400-normal.woff2", "noto-sans-bengali-bengali-700-normal.woff2"]
BRAND_FILES = ["wordmark-full-color-600w.png", "wordmark-reverse-600w.png", "favicon-32.png"]
DEMO_PAGES = ["index.html", "bn.html", "p/chatgpt-plus.html", "bn/p/chatgpt-plus.html", "p/cursor.html", "c/ai-assistants.html", "bn/c/ai-assistants.html",
              "how-to-order.html", "blog/claude-pro-bangladesh-kivabe-kinben.html", "all.html"]
PSEUDO_PAGES = ["index.html", "p/chatgpt-plus.html", "c/ai-assistants.html", "all.html", "how-to-order.html"]


class Builder:
    def __init__(self, out: Path, demo: bool = False):
        self.out, self.demo = out, demo
        self.locales = load_locales()
        self.site = Site(self.locales, demo=demo)
        self.report = {"pages": [], "warnings": self.site.warnings}
        raw = "".join((SRC / "assets" / n).read_text(encoding="utf-8") for n in ("v2.css", "v2-components.css"))
        self.css = re.sub(r"\s*\n\s*", "", re.sub(r"/\*.*?\*/", "", raw, flags=re.S))  # comments and line breaks removed; no other minification

    # ---- shell ---------------------------------------------------------------------------------------------------
    def li(self, loc: Locale, items, current: str) -> str:
        out = []
        for key, path in items:
            href = self.site.link(loc, path)
            cur = ' aria-current="page"' if href == current else ""
            out.append(f'<li><a href="{esc(href)}"{cur}>{esc(loc.t("nav." + key if key in dict(NAV + MORE) else "footer." + key))}</a></li>')
        return "".join(out)

    def shell(self, loc: Locale, *, url: str, template: str, title: str, description: str, canonical: str, hreflang: dict, main: str,
              blocks: list, switch: str, wa_page: str = "", wa_label: str = "") -> str:
        s = self.site
        other = s.locales["en" if loc.bn else "bn"]
        cats = "".join(f'<li><a href="{esc(s.link(loc, "/c/" + c["slug"]))}">{esc(s.cat_name(c["slug"], loc))}</a></li>' for c in s.cats)
        return render(
            "base", loc, lang=esc(loc.lang), dir=esc(loc.meta["dir"]), title=esc(s.scrub(title)), description=esc(s.scrub(description)),
            canonical=esc(canonical), template=esc(template), hreflang=esc("|".join(f"{k}={v}" for k, v in sorted(hreflang.items()))),
            asset="/assets/v2/", css=self.css, preload="".join(f'<link rel="preload" href="/assets/v2/fonts/{n}" as="font" type="font/woff2" crossorigin>' for n in (BN_FONTS if loc.bn else EN_FONTS)),
            jsonld=jsonld(blocks), home=esc(s.link(loc, "/")), nav=self.li(loc, NAV, url), drawer=self.li(loc, NAV + MORE, url) + cats,
            switch_href=esc(switch), switch_lang=esc(other.lang), switch_name=esc(other.meta["name"]), wa_hello=s.wa(loc, "hello"),
            icon_chat=icon("chat"), icon_menu=icon("menu"), icon_search=icon("search"), main=main,
            footer_store=self.li(loc, NAV[:3] + MORE[:2], url), footer_cats=cats, footer_help=self.li(loc, NAV[3:] + MORE[2:], url),
            footer_policies=self.li(loc, POLICIES, url), search_href=esc(s.link(loc, "/search")),
            wa_page=wa_page or s.wa(loc, "hello"), wa_page_label=esc(wa_label or loc.t("cta.whatsapp")))

    def write(self, rel: str, page: str) -> None:
        page = page.replace("/assets/v2/brand/", "/assets/brand/")  # brand files stay at their governed path
        if self.demo:
            page = self.relativise(page, rel)
        path = self.out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page + "\n", encoding="utf-8")

    def relativise(self, page: str, rel: str) -> str:
        """Demo mode: root-absolute links become relative .html file links so the sample opens from disk."""
        here = posixpath.dirname(rel)

        def fix(match: re.Match) -> str:
            attr, url = match.group(1), match.group(2)
            frag = ""
            if "#" in url:
                url, frag = url.split("#", 1)
                frag = "#" + frag
            query = ""
            if "?" in url:
                url, query = url.split("?", 1)
                query = "?" + query
            target = url.lstrip("/") if url.startswith("/assets/") else rel_of(url)
            return f'{attr}="{posixpath.relpath(target, here or ".")}{query}{frag}"'

        page = re.sub(r'\b(href|src|srcset|action|data-index)="(/[^"/][^"]*|/)"', fix, page)
        return re.sub(r"url\((/assets/[^)]+)\)", lambda m: "url(" + posixpath.relpath(m.group(1).lstrip("/"), here or ".") + ")", page)

    # ---- pages ---------------------------------------------------------------------------------------------------
    def governed(self, rel: str, loc: Locale | None = None, out_rel: str | None = None) -> None:
        s = self.site
        f = s.facts[rel]
        loc = loc or s.locale_for(rel)
        tpl, main = s.main_for(rel, loc)
        url = url_of(rel)
        twin = f["hreflang"].get("en-bd" if loc.bn else "bn-bd", "").replace(s.cfg["site_url"], "")
        switch = twin if twin in s.urls and twin != url else s.link(s.locales["en" if loc.bn else "bn"], "/")
        wa_page = wa_label = ""
        if tpl == "product":
            p = s.by_id[rel.split("/")[-1][:-5]]
            if p["ask"]:
                wa_page, wa_label = s.wa(loc, "ask", product=p["name"]), loc.t("cta.ask_price")
            else:
                v = s.plan(p["plans"][0], loc)
                wa_page, wa_label = s.wa(loc, "order", product=p["name"], plan=v["name"], price=v["money"]), loc.t("cta.order")
        page = self.shell(loc, url=url, template=tpl, title=f["title"], description=f["description"], canonical=f["canonical"] or s.cfg["site_url"] + url,
                          hreflang=f["hreflang"], main=main, blocks=s.structured(rel, tpl, main), switch=switch, wa_page=wa_page, wa_label=wa_label)
        self.write(out_rel or rel, page)
        self.report["pages"].append({"file": out_rel or rel, "template": tpl, "locale": loc.code, "live": f["canonical"]})

    def special(self, loc: Locale, name: str, url: str, title: str, main: str) -> None:
        s = self.site
        other = s.locales["en" if loc.bn else "bn"]
        rel = rel_of(loc.prefix + url)
        switch = (other.prefix + url) if loc.code != "en-XA" else url
        page = self.shell(loc, url=loc.prefix + url, template=name, title=title, description=title, canonical=s.cfg["site_url"] + "/", hreflang={},
                          main=main, blocks=[], switch=switch)
        self.write(rel, page)
        self.report["pages"].append({"file": rel, "template": name, "locale": loc.code, "live": ""})

    def specials(self, loc: Locale) -> None:
        s = self.site
        common = dict(search_href=esc(s.link(loc, "/search")), all_href=esc(s.link(loc, "/all")))
        types = json.dumps({k: loc.t("search." + v) for k, v in (("p", "product"), ("c", "category"), ("g", "guide"), ("s", "page"))}, ensure_ascii=False)
        idx = "en" if loc.code == "en-XA" else loc.code
        self.special(loc, "search", "/search", loc.t("search.title") + " | SaveOnSub",
                     render("search", loc, index_href=f"/assets/v2/search-{idx}.json", types=esc(types), **common))
        self.special(loc, "notfound", "/404", loc.t("notfound.doc_title"), render("notfound", loc, **common))
        self.special(loc, "styleguide", "/v2-styleguide", loc.t("styleguide.doc_title"), self.styleguide(loc))

    def styleguide(self, loc: Locale) -> str:
        s, t = self.site, loc.t
        swatches = "".join(f'<div class="swatch"><i class="sw-{n}"></i>--{n}</div>' for n in
                           ("navy", "teal", "teal-ink", "teal-on-dark", "surface", "line", "ink-muted", "border", "danger"))
        priced = next(p for p in s.products if p["plans"])
        ask = next((p for p in s.products if p["ask"]), priced)
        kinds = "".join(label(loc, kind=k, access=data.truth.access_label({"type": k}, loc.bn), name_html=esc(t("sheet.sample")), meta=t("legend.confirm"),
                              price_html="BDT ___") for k in ("personal", "team", "official", "shared", "bundle"))
        return (f'<div class="wrap section--tight"><h1>{esc(t("styleguide.title"))}</h1>'
                f'<h2>{esc(t("styleguide.colour"))}</h2><div class="grid grid--cards">{swatches}</div>'
                f'<h2 class="mt">{esc(t("styleguide.type"))}</h2><p class="eyebrow">{esc(t("home.eyebrow"))}</p><p class="lead"><b>{esc(t("styleguide.sample_h"))}</b></p>'
                f'<p class="lead">{esc(t("styleguide.sample_p"))} <a href="{esc(s.link(loc, "/all"))}">{esc(t("cta.browse"))}</a></p>'
                f'<h2>{esc(t("styleguide.labels"))}</h2><div class="grid grid--cards">{s.card(priced, loc)}{s.card(ask, loc)}{kinds}</div>'
                f'<h2 class="mt">{esc(t("styleguide.buttons"))}</h2><p class="cluster"><a class="btn" href="#main">{esc(t("cta.browse"))}</a>'
                f'<a class="btn btn--accent" href="#main">{esc(t("cta.order"))}</a><a class="btn btn--ghost" href="#main">{esc(t("cta.search"))}</a></p></div>'
                f'{s.sheet(loc)}<div class="wrap section--tight"><h2>{esc(t("styleguide.empty"))}</h2>{s.trust(loc)}'
                f'<h2 class="mt">{esc(t("home.story_title"))}</h2><ol class="story" tabindex="0" aria-label="{esc(t("home.story_title"))}">{s.story(loc)}</ol></div>')

    # ---- assets and index ----------------------------------------------------------------------------------------
    def assets(self) -> None:
        dst = self.out / "assets" / "v2"
        (dst / "fonts").mkdir(parents=True, exist_ok=True)
        (dst / "v2.css").write_text(self.css, encoding="utf-8")  # reference copy; pages carry the same CSS inline (one hash for a CSP)
        shutil.copyfile(SRC / "assets" / "v2.js", dst / "v2.js")
        for sub in ("fonts", "img"):
            (dst / sub).mkdir(exist_ok=True)
            for f in sorted((SRC / "assets" / sub).glob("*")):
                shutil.copyfile(f, dst / sub / f.name)
        brand = self.out / "assets" / "brand"
        brand.mkdir(parents=True, exist_ok=True)
        for name in BRAND_FILES:  # byte-identical copies of the locked brand files; never edited
            shutil.copyfile(data.ROOT / "assets" / "brand" / name, brand / name)

    def search_index(self, code: str) -> None:
        s, loc = self.site, self.site.locales[code]
        rows = []
        aliases = {k: v for k, v in json.loads((SRC / "search_aliases.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}

        def flat(value) -> str:
            return " ".join(map(str, value)) if isinstance(value, (list, tuple)) else str(value or "")

        for p in s.products:
            seo = p["seo"]
            low = (p["name"] + " " + p["id"]).lower()
            words = [p["category"], s.cat_name(p["cat_slug"], loc), flat(seo.get("transliteration")), flat(seo.get("bangla")), flat(seo.get("primary"))]
            words += [alias for key, alias in aliases.items() if key in low]
            rows.append({"t": p["name"], "u": s.link(loc, "/p/" + p["id"]), "y": "p", "k": " ".join(w for w in words if w)})
        for c in s.cats:
            rows.append({"t": s.cat_name(c["slug"], loc), "u": s.link(loc, "/c/" + c["slug"]), "y": "c", "k": c["name"]})
        for rel, f in sorted(s.facts.items()):
            tpl = s.template_of(rel)
            if tpl in ("guide", "page", "prices", "all") and s.locale_for(rel).code == code and f["h1"]:
                rows.append({"t": s.scrub(f["h1"]), "u": url_of(rel), "y": "g" if tpl == "guide" else "s", "k": s.scrub(f["title"])})
        (self.out / "assets" / "v2" / f"search-{code}.json").write_text(s.scrub(json.dumps(rows, ensure_ascii=False, separators=(",", ":"))), encoding="utf-8")

    def run(self) -> dict:
        if self.out.exists() and any(self.out.iterdir()):
            if self.out != OUT:
                raise SystemExit(f"[v2] {self.out} is not empty; choose a new folder for --demo")
            shutil.rmtree(self.out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.assets()
        s = self.site
        for rel in (DEMO_PAGES if self.demo else sorted(s.facts)):
            if rel in s.facts:
                self.governed(rel)
        for code in ("en", "bn"):
            self.specials(s.locales[code])
            self.search_index(code)
        xa = s.locales["en-XA"]
        for rel in PSEUDO_PAGES:  # pseudo-locale: English content, stretched and accented interface strings
            if rel in s.facts:
                self.governed(rel, xa, "xa/" + rel)
        self.specials(xa)
        (self.out / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
        missing = {code: sorted(keys(self.locales["en"]) - keys(d)) for code, d in self.locales.items()}
        self.report.update(pages_built=len(self.report["pages"]), products=len(s.products), categories=len(s.cats),
                           locales=sorted(self.locales), missing_keys={k: v for k, v in missing.items() if v}, demo=self.demo)
        (self.out / "_report.json").write_text(json.dumps(self.report, ensure_ascii=False, indent=1), encoding="utf-8")
        return self.report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--demo", metavar="DIR", help="write a portable placeholder sample to DIR instead of v2/_site")
    args = ap.parse_args()
    out = Path(args.demo).resolve() if args.demo else OUT
    if not args.demo and V2 not in out.parents:
        raise SystemExit("[v2] refusing to write outside v2/")
    report = Builder(out, demo=bool(args.demo)).run()
    if report["missing_keys"]:
        raise SystemExit(f"[v2] locale dictionaries are incomplete: {report['missing_keys']}")
    print(f"[v2] built {report['pages_built']} pages ({report['products']} products, {report['categories']} categories, "
          f"locales {', '.join(report['locales'])}) into {out}; warnings: {len(report['warnings'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
