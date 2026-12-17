"""Read-only data access for the v2 preview.

Nothing here types a protected fact. Prices, plan names, access-type labels, durations and contact
constants are read from the governed sources through the repository's own helpers:

  * `_site/assets/catalog.js`  the governed public catalogue produced by `build_site.py`
  * `pricebook.load_policy`    the effective price authority (held plans removed in memory)
  * `commercial_truth_v2`      access_label, access_class, duration_label, price_label, money
  * `site_config`              brand name, canonical URL, the public WhatsApp link

This module never writes anywhere and never imports a module that writes at import time.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # importing the repository helpers must not leave __pycache__ outside v2/

V2 = Path(__file__).resolve().parent.parent
ROOT = V2.parent
SITE = ROOT / "_site"
PRICE_AUTHORITY = ROOT / "ops" / "PRICING-V2-2026-09-17.json"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import commercial_truth_v2 as truth  # noqa: E402  (read-only helpers)
import pricebook  # noqa: E402
import site_config  # noqa: E402


class DataError(SystemExit):
    """Raised with a plain message when a governed input is missing or inconsistent."""


def require_site() -> Path:
    if not (SITE / "index.html").is_file() or not (SITE / "assets" / "catalog.js").is_file():
        raise DataError("[v2] _site/ is missing. Run `python build_site.py` first: v2 reads the governed build output read-only.")
    return SITE


def slug(category: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", category.lower()).strip("-")


def load_catalog() -> dict:
    """Parse the governed public catalogue out of `_site/assets/catalog.js`."""
    text = (require_site() / "assets" / "catalog.js").read_text(encoding="utf-8")
    start = text.index("const CATALOG = ") + len("const CATALOG = ")
    end = text.rindex("}") + 1
    return json.loads(text[start:end])


def load_policy() -> dict:
    return pricebook.load_policy(PRICE_AUTHORITY)["approved_products"]


def plan_view(plan: dict, bn: bool) -> dict:
    """Everything a template may show about a plan, produced by the governed helpers."""
    access = truth.access_label(plan, bn)
    return {
        "plan_id": plan.get("plan_id", ""),
        "name": plan.get("label", ""),
        "bdt": plan["bdt"],
        "price": truth.price_label(plan, bn),
        "money": truth.money(plan["bdt"]),
        "access": access,
        "kind": truth.access_class(access),
        "duration": truth.duration_label(plan, bn),
    }


def load_products() -> list[dict]:
    """Products exactly as the governed catalogue publishes them, cross-checked against the price authority."""
    catalog = load_catalog()
    policy = load_policy()
    products = []
    for raw in catalog["products"]:
        pid = raw["id"]
        if not (SITE / "p" / f"{pid}.html").is_file():
            continue  # no governed product page: not part of the public site
        plans = raw.get("plans") or []
        rule = policy.get(pid) or {}
        book = {p["plan_id"]: p["bdt"] for p in rule.get("plans", [])}
        for plan in plans:
            if book.get(plan.get("plan_id")) != plan.get("bdt"):
                raise DataError(f"[v2] price mismatch between _site/assets/catalog.js and the price authority: {pid}/{plan.get('plan_id')}")
        ask = bool(raw.get("request_price")) or not plans
        products.append({
            "id": pid,
            "name": raw["name"],
            "category": raw["category"],
            "cat_slug": slug(raw["category"]),
            "official_url": raw.get("official_url") or "",
            "ask": ask,
            "plans": [] if ask else plans,
            "held": len(rule.get("held_plans") or []),
            "seo": raw.get("seo") or {},
        })
    if not products:
        raise DataError("[v2] the governed catalogue has no products")
    return products


def categories(products: list[dict]) -> list[dict]:
    """Categories that have a governed category page, in catalogue order."""
    seen, out = set(), []
    order = load_catalog().get("categories") or []
    names = order + [p["category"] for p in products if p["category"] not in order]
    for name in names:
        s = slug(name)
        if s in seen or not (SITE / "c" / f"{s}.html").is_file():
            continue
        seen.add(s)
        out.append({"slug": s, "name": name, "products": [p for p in products if p["cat_slug"] == s]})
    return out


def config() -> dict:
    return {
        "brand": site_config.BRAND_NAME,
        "site_url": site_config.SITE_URL,
        "whatsapp_url": site_config.WHATSAPP_URL,
        "phone_display": site_config.SUPPORT_PHONE_DISPLAY,
        "phone_display_bn": site_config.SUPPORT_PHONE_BN_DISPLAY,
    }
