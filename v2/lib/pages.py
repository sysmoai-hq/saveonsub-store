"""Page builders for the v2 preview. Every protected fact shown comes from `lib.data`; every body word from `lib.carry`."""
from __future__ import annotations

import posixpath
import re

from . import carry, data
from .render import Locale, esc, icon, jsonld, label, render, wa_link

SKIP_ROOT = {"checkout", "order", "track", "quiz", "modes", "os", "offline", "404", "subscriptions", "sitemap"}
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️⃣]+ ?")
PRICE = re.compile(r"(?:৳|BDT|Tk\.?)\s?[\d০-৯][\d০-৯,]*|\$\s?\d[\d,.]*")


def url_of(rel: str) -> str:
    """Governed file path -> clean URL path, the way the live host serves it."""
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel[: -len(".html")]


def rel_of(url: str) -> str:
    url = url.split("#")[0]
    if url == "/":
        return "index.html"
    return url.strip("/") + ("/index.html" if url.endswith("/") else ".html")


class Site:
    def __init__(self, locales: dict, demo: bool = False):
        self.site = data.require_site()
        self.cfg = data.config()
        self.products = data.load_products()
        self.by_id = {p["id"]: p for p in self.products}
        self.cats = data.categories(self.products)
        self.locales = {code: Locale(d, locales["en"]) for code, d in locales.items()}
        self.demo = demo
        self.warnings: list[str] = []
        self.facts: dict[str, dict] = {}
        self.raw: dict[str, str] = {}
        for path in sorted(self.site.rglob("*.html")):
            rel = path.relative_to(self.site).as_posix()
            parts = rel.split("/")
            stem = parts[-1][:-5]
            if parts[0] in ("modes", "assets") or (len(parts) == 1 and stem in SKIP_ROOT) or (parts[0] == "bn" and len(parts) == 2 and stem in SKIP_ROOT):
                continue
            text = path.read_text(encoding="utf-8")
            self.raw[rel] = text
            self.facts[rel] = carry.head_facts(text)
        self.urls = {url_of(rel) for rel in self.facts}

    # ---- helpers -------------------------------------------------------------------------------------------------
    def locale_for(self, rel: str) -> Locale:
        bn = rel == "bn.html" or rel.startswith("bn/") or self.facts[rel]["lang"].startswith("bn")
        return self.locales["bn" if bn else "en"]

    def link(self, loc: Locale, path: str) -> str:
        """Locale-prefixed URL if that governed page exists, else the default-language URL."""
        want = (loc.prefix + path).rstrip("/") or "/" if path != "/" else (loc.prefix or "/")
        if path.endswith("/") and path != "/":
            want = loc.prefix + path
        if loc.code == "en-XA":
            return path
        return want if want in self.urls or path.startswith("/search") or path.startswith("/v2-") else path

    def plan(self, plan: dict, loc: Locale) -> dict:
        view = data.plan_view(plan, loc.bn)
        if self.demo:
            view.update(price="BDT ___", money="BDT ___", access="___")
        return view

    def wa(self, loc: Locale, key: str, **fmt) -> str:
        src = self.locales["en"] if loc.code == "en-XA" else loc
        return esc(wa_link(self.cfg["whatsapp_url"], src.t(f"wa.{key}", **fmt)))

    def scrub(self, text: str) -> str:
        return PRICE.sub("BDT ___", text) if self.demo else text

    def card(self, p: dict, loc: Locale, heading: str = "h3") -> str:
        """A product as one plan label for listings. Access types and prices come from the governed helpers."""
        name = f'<a href="{esc(self.link(loc, "/p/" + p["id"]))}">{esc(p["name"])}</a>'
        if p["ask"]:
            return label(loc, kind="ask", access=loc.t("label.on_request"), name_html=name, meta=self.cat_name(p["cat_slug"], loc),
                         price_html=esc(loc.t("cta.ask_price")), ask=True, heading=heading)
        views = [self.plan(pl, loc) for pl in p["plans"]]
        low = min(views, key=lambda v: v["bdt"])
        access = ", ".join(dict.fromkeys(v["access"] for v in views))
        price = esc(low["money"]) if len(views) == 1 else f'<small>{esc(loc.t("label.from"))}</small> {esc(low["money"])}'
        meta = self.cat_name(p["cat_slug"], loc) + (" · " + loc.t("label.plan_count", n=len(views)) if len(views) > 1 else "")
        return label(loc, kind=low["kind"], access=access, name_html=name, meta=meta, price_html=price, heading=heading)

    def cat_name(self, slug: str, loc: Locale) -> str:
        """Category display name: the governed category page's own breadcrumb name in that language."""
        rel = rel_of(self.link(loc, "/c/" + slug))
        for block in self.facts.get(rel, {}).get("jsonld", []):
            if isinstance(block, dict) and block.get("@type") == "BreadcrumbList":
                return block["itemListElement"][-1]["name"]
        return next((c["name"] for c in self.cats if c["slug"] == slug), slug)

    def crumbs(self, rel: str, loc: Locale, h1: str) -> str:
        items = []
        for block in self.facts[rel]["jsonld"]:
            if isinstance(block, dict) and block.get("@type") == "BreadcrumbList":
                for it in block["itemListElement"]:
                    url = (it.get("item") or "").replace(self.cfg["site_url"], "") or "/"
                    items.append((it["name"], re.sub(r"\.html$", "", url)))
        if not items:
            items = [(loc.t("nav.home"), self.link(loc, "/")), (h1, "")]
        out = []
        for i, (name, url) in enumerate(items):
            last = i == len(items) - 1
            out.append(f'<li aria-current="page">{esc(name)}</li>' if last or not url else f'<li><a href="{esc(url)}">{esc(name)}</a></li>')
        return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(out)}</ol></nav>'

    def carried(self, rel: str, start_at_section: bool = False) -> str:
        if self.demo:
            return "<p>[The governed body copy of this page is carried here at build time. It is not typed into the template.]</p>"
        body = carry.main_html(self.raw[rel])
        if start_at_section and "<section" in body:
            body = body[body.index("<section"):]
        body = re.sub(r'<h2[^>]*>[^<]*</h2>\s*(?=<div[^>]*id="plans")', "", body)
        return EMOJI.sub("", carry.sanitise(body, rel))

    def lead(self, rel: str) -> str:
        m = re.search(r'<p class="sub[^"]*"[^>]*>(.*?)</p>', carry.main_html(self.raw[rel]), re.S)
        text = EMOJI.sub("", carry.visible_text(m.group(1))) if m else ""
        return f'<p class="lead">{esc(self.scrub(text))}</p>' if text else ""

    def head(self, rel: str, loc: Locale, h1: str, eyebrow: str = "", glyph: str = "", lead: str = "") -> str:
        return render("pagehead", loc, crumbs=self.crumbs(rel, loc, h1), eyebrow=eyebrow, h1=esc(self.scrub(h1)), lead=lead,
                      glyph=icon(glyph, "pagehead__glyph") if glyph else "")

    def sheet(self, loc: Locale) -> str:
        return render("sheet", loc, how_href=esc(self.link(loc, "/how-to-order")))

    def trust(self, loc: Locale) -> str:
        return render("trust", loc, wa_hello=self.wa(loc, "hello"))

    def story(self, loc: Locale, scenes=range(1, 7)) -> str:
        return "".join(
            f'<li><figure class="illus"><img src="/assets/v2/img/scene-{n}.svg" width="320" height="240" loading="lazy" alt="{esc(loc.t(f"story.s{n}"))}">'
            f'<figcaption>{esc(loc.t("story.tag"))}</figcaption></figure><p>{esc(loc.t(f"story.s{n}"))}</p></li>' for n in scenes)

    # ---- templates -----------------------------------------------------------------------------------------------
    def home(self, rel: str, loc: Locale, f: dict) -> str:
        ids = list(dict.fromkeys(i for i in re.findall(r'href="[^"]*?p/([a-z0-9-]+?)(?:\.html)?"', carry.main_html(self.raw[rel])) if i in self.by_id))
        ids += [p["id"] for p in self.products if p["id"] not in ids]
        legend = []
        for kind_plan in ({"type": "personal"}, {"type": "team"}, {"type": "official"}):
            access = data.truth.access_label(kind_plan, loc.bn)
            legend.append(f'<li><span class="label label--{data.truth.access_class(access)}"><span class="label__stub"></span></span>'
                          f'<div><b>{esc(access)}</b><span>{esc(loc.t("legend.confirm"))}</span></div></li>')
        legend.append(f'<li><span class="label label--ask"><span class="label__stub"></span></span><div><b>{esc(loc.t("legend.ask_title"))}</b>'
                      f'<span>{esc(loc.t("legend.ask_text"))}</span></div></li>')
        cats = "".join(f'<li><a class="cat" href="{esc(self.link(loc, "/c/" + c["slug"]))}">{icon(c["slug"])}<span>{esc(self.cat_name(c["slug"], loc))}'
                       f'<br><small>{esc(loc.t("label.product_count", n=len(c["products"])))}</small></span></a></li>' for c in self.cats)
        guides = [r for r in sorted(self.facts) if r.startswith("blog/") and r != "blog/index.html" and self.facts[r]["lang"][:2] == loc.lang[:2]][:6]
        guide_html = "".join(f'<li><a href="{esc(url_of(r))}"><b>{esc(self.scrub(self.facts[r]["h1"]))}</b><small>{esc(loc.t("guide.eyebrow"))}</small></a></li>' for r in guides)
        faq = ""
        for block in f["jsonld"]:
            if isinstance(block, dict) and block.get("@type") == "FAQPage" and not self.demo:
                rows = "".join(f'<details><summary>{esc(q["name"])}</summary><p>{esc(q["acceptedAnswer"]["text"])}</p></details>' for q in block["mainEntity"])
                faq = f'<section class="section--tight"><div class="wrap"><h2>{esc(loc.t("nav.faq"))}</h2><div class="prose">{rows}</div></div></section>'
        return render("home", loc, h1=esc(f["h1"]), search_href=esc(self.link(loc, "/search")), all_href=esc(self.link(loc, "/all")),
                      wa_hello=self.wa(loc, "hello"), hero_labels="".join(self.card(self.by_id[i], loc, "h2") for i in ids[:3]),
                      legend="".join(legend), sheet=self.sheet(loc), featured="".join(self.card(self.by_id[i], loc) for i in ids[3:9]),
                      prices_href=esc(self.link(loc, "/prices")), cats=cats, story=self.story(loc), guides=guide_html,
                      guides_href="/blog/", faq=faq, trust=self.trust(loc))

    def product(self, rel: str, loc: Locale, f: dict) -> str:
        p = self.by_id[rel.split("/")[-1][:-5]]
        eyebrow = f'<a class="eyebrow" href="{esc(self.link(loc, "/c/" + p["cat_slug"]))}">{esc(self.cat_name(p["cat_slug"], loc))}</a>'
        out = [self.head(rel, loc, f["h1"], eyebrow, p["cat_slug"], self.lead(rel))]
        if p["ask"]:
            cta = f'<a class="btn btn--accent label__cta" href="{self.wa(loc, "ask", product=p["name"])}" rel="noopener">{esc(loc.t("cta.ask_price"))}</a>'
            labels = label(loc, kind="ask", access=loc.t("label.on_request"), name_html=esc(p["name"]), meta=loc.t("label.on_request_note"),
                           price_html=esc(loc.t("label.on_request")), cta=cta, large=True, ask=True)
            title = loc.t("product.ask_title")
        else:
            rows = []
            for pl in p["plans"]:
                v = self.plan(pl, loc)
                href = self.wa(loc, "order", product=p["name"], plan=v["name"], price=v["money"])
                cta = f'<a class="btn btn--accent label__cta" href="{href}" rel="noopener" data-plan="{esc(v["plan_id"])}">{esc(loc.t("cta.order"))}</a>'
                rows.append(label(loc, kind=v["kind"], access=v["access"], name_html=esc(v["name"]), meta=v["duration"], price_html=esc(v["price"]), cta=cta, large=True))
            labels, title = "".join(rows), loc.t("product.plans_title")
        provider = (f' <a href="{esc(p["official_url"])}" rel="noopener nofollow">{esc(loc.t("label.provider_page"))}</a>' if p["official_url"] else "")
        out.append(f'<section class="wrap section--tight"><h2 id="plans">{esc(title)}</h2><div class="plans anchor">{labels}</div>'
                   f'<p class="muted mt">{esc(loc.t("legend.confirm"))}{provider}</p></section>')
        out.append(self.sheet(loc))
        out.append(f'<section class="wrap section"><div class="prose">{self.carried(rel, start_at_section=True)}</div></section>')
        related = [q for q in self.products if q["cat_slug"] == p["cat_slug"] and q["id"] != p["id"]][:4]
        if related:
            out.append(f'<section class="wrap section--tight"><h2>{esc(loc.t("product.related", category=self.cat_name(p["cat_slug"], loc)))}</h2>'
                       f'<div class="grid grid--cards">{"".join(self.card(q, loc) for q in related)}</div></section>')
        return "".join(out)

    def category(self, rel: str, loc: Locale, f: dict) -> str:
        slug = rel.split("/")[-1][:-5]
        items = next((c["products"] for c in self.cats if c["slug"] == slug), [])
        count = loc.t("category.count", n=len(items)) if items else loc.t("category.empty")
        return (self.head(rel, loc, f["h1"], f'<span class="eyebrow">{esc(count)}</span>', slug, self.lead(rel))
                + f'<section class="wrap section--tight"><div class="grid grid--cards">{"".join(self.card(p, loc, "h2") for p in items)}</div></section>'
                + self.sheet(loc) + f'<section class="wrap section"><div class="prose">{self.carried(rel)}</div></section>')

    def all(self, rel: str, loc: Locale, f: dict) -> str:
        chips = "".join(f'<li><a href="#{c["slug"]}">{esc(self.cat_name(c["slug"], loc))}</a></li>' for c in self.cats)
        blocks = "".join(f'<section class="section--tight" id="{c["slug"]}"><h2 class="sec-h"><a href="{esc(self.link(loc, "/c/" + c["slug"]))}">{esc(self.cat_name(c["slug"], loc))}</a></h2>'
                         f'<div class="grid grid--cards">{"".join(self.card(p, loc) for p in c["products"])}</div></section>' for c in self.cats)
        return (self.head(rel, loc, f["h1"], f'<span class="eyebrow">{esc(loc.t("label.product_count", n=len(self.products)))}</span>')
                + f'<div class="wrap"><nav class="section--tight" aria-label="{esc(loc.t("all.jump"))}"><ul class="chips">{chips}</ul></nav>{blocks}</div>')

    def prices(self, rel: str, loc: Locale, f: dict) -> str:
        head = "".join(f"<th scope=\"col\">{esc(loc.t('prices.' + k))}</th>" for k in ("product", "plan", "access", "price"))
        out = []
        for c in self.cats:
            rows = []
            for p in c["products"]:
                name = f'<a href="{esc(self.link(loc, "/p/" + p["id"]))}">{esc(p["name"])}</a>'
                if p["ask"]:
                    rows.append(f'<tr><th scope="row">{name}</th><td colspan="3">{esc(loc.t("prices.ask"))}</td></tr>')
                for pl in p["plans"]:
                    v = self.plan(pl, loc)
                    rows.append(f'<tr><th scope="row">{name}</th><td>{esc(v["name"])}</td><td>{esc(v["access"])}</td><td class="num">{esc(v["price"])}</td></tr>')
            out.append(f'<h2 id="{c["slug"]}">{esc(self.cat_name(c["slug"], loc))}</h2><div class="tablewrap" tabindex="0" role="region" '
                       f'aria-label="{esc(self.cat_name(c["slug"], loc))}"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
        intro = re.sub(r"<h2>[^<]*</h2>", "", self.carried(rel))
        return self.head(rel, loc, f["h1"]) + f'<div class="wrap section--tight"><div class="prose">{intro}</div><div class="prose prose--wide">{"".join(out)}</div></div>'

    def guide(self, rel: str, loc: Locale, f: dict) -> str:
        nxt = render("next", loc, all_href=esc(self.link(loc, "/all")), wa_hello=self.wa(loc, "hello"))
        if rel == "blog/index.html":
            posts = [r for r in sorted(self.facts) if r.startswith("blog/") and r != rel]
            rows = "".join(f'<li><a href="{esc(url_of(r))}" lang="{esc(self.facts[r]["lang"])}"><b>{esc(self.scrub(self.facts[r]["h1"]))}</b>'
                           f'<small>{esc(self.scrub(self.facts[r]["description"]))}</small></a></li>' for r in posts)
            return self.head(rel, loc, f["h1"], glyph="guide") + f'<div class="wrap section--tight"><ul class="results">{rows}</ul>{nxt}</div>'
        visual = (f'<figure class="illus"><img src="/assets/v2/img/scene-3.svg" width="320" height="240" alt="{esc(loc.t("guide.visual_alt"))}">'
                  f'<figcaption>{esc(loc.t("story.tag"))}</figcaption></figure>')
        return (self.head(rel, loc, f["h1"], f'<span class="eyebrow">{esc(loc.t("guide.eyebrow"))}</span>', "guide")
                + f'<div class="wrap section--tight"><div class="prose">{visual}{render("guide_extras", loc)}{self.carried(rel)}{nxt}</div></div>')

    def page(self, rel: str, loc: Locale, f: dict) -> str:
        stem = rel.split("/")[-1][:-5]
        extra = ""
        if stem == "how-to-order":
            extra = f'<section class="wrap section--tight"><ol class="story" tabindex="0" aria-label="{esc(loc.t("home.story_title"))}">{self.story(loc, range(3, 6))}</ol><p class="muted"><small>{esc(loc.t("story.note"))}</small></p></section>' + self.sheet(loc)
        elif stem == "students":
            extra = f'<section class="wrap section--tight"><ol class="story" tabindex="0" aria-label="{esc(loc.t("home.story_title"))}">{self.story(loc)}</ol><p class="muted"><small>{esc(loc.t("story.note"))}</small></p></section>'
        elif stem in ("about", "contact"):
            extra = f'<section class="wrap section--tight">{self.trust(loc)}</section>'
        return self.head(rel, loc, f["h1"], lead="") + f'<div class="wrap section--tight"><div class="prose">{self.carried(rel)}</div></div>' + extra

    def template_of(self, rel: str) -> str:
        parts = rel.split("/")
        if parts[0] == "bn":
            parts = parts[1:]
        if rel in ("index.html", "bn.html"):
            return "home"
        if parts[0] in ("p", "c", "blog"):
            return {"p": "product", "c": "category", "blog": "guide"}[parts[0]]
        return {"all.html": "all", "prices.html": "prices"}.get(parts[0], "page")

    def structured(self, rel: str, tpl: str, main: str) -> list:
        """Governed JSON-LD is carried; Product offers are regenerated from data; a FAQ block survives only if its questions are visible."""
        if self.demo:
            return []
        text = carry.visible_text(main)
        blocks = []
        for block in self.facts[rel]["jsonld"]:
            kind = block.get("@type") if isinstance(block, dict) else None
            if kind == "FAQPage" and any(q["name"] not in text for q in block.get("mainEntity", [])):
                self.warnings.append(f"{rel}: FAQPage JSON-LD dropped (a question is not visible in the v2 page)")
                continue
            if kind == "Product":
                p = self.by_id[rel.split("/")[-1][:-5]]
                loc = self.locale_for(rel)
                block = dict(block)
                if p["plans"]:
                    seller = (block.get("offers") or [{}])[0].get("seller")
                    block["offers"] = [{"@type": "Offer", "name": f'{p["name"]} — {v["name"]}', "price": str(v["bdt"]), "priceCurrency": "BDT",
                                        "url": block.get("url"), **({"seller": seller} if seller else {}), "description": f'{v["access"]} · {v["duration"]}'}
                                       for v in (self.plan(pl, loc) for pl in p["plans"])]
                else:
                    block.pop("offers", None)
            blocks.append(block)
        return blocks

    def main_for(self, rel: str, loc: Locale) -> tuple[str, str]:
        tpl = self.template_of(rel)
        return tpl, getattr(self, tpl)(rel, loc, self.facts[rel])
