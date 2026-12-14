#!/usr/bin/env python3
"""Effective pricebook: the CEO pricebook minus plans on commercial HOLD.

The pricebook (ops/PRICING-V2-2026-09-17.json) is the approved price list and is
never edited here. Plans named in ops/HELD-PLANS-2026-11-14.json are removed in
memory for every build step and audit that decides what may be sold, shown,
priced in JSON-LD or put in a cart. They are kept in rule["held_plans"] so the
product page can say plainly that the plan is not taking new orders.

The canonical production pricebook REQUIRES its HOLD manifest. Only isolated
noncanonical synthetic fixtures may omit the file.
"""
from __future__ import annotations

import json
from pathlib import Path

HELD_FILE = "HELD-PLANS-2026-11-14.json"
CANONICAL_PRICEBOOK = "PRICING-V2-2026-09-17.json"


def load_policy(path: Path) -> dict:
    path = Path(path)
    policy = json.loads(path.read_text(encoding="utf-8"))
    held_path = path.parent / HELD_FILE
    canonical = path.name == CANONICAL_PRICEBOOK
    if not held_path.is_file():
        if canonical:
            raise SystemExit(f"[pricebook] required HOLD manifest missing for canonical pricebook: {held_path}")
        # Noncanonical synthetic fixture only; never a canonical release path.
        return policy
    try:
        manifest = json.loads(held_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SystemExit(f"[pricebook] invalid HOLD manifest: {held_path}: {exc}") from exc
    held = manifest.get("held_plans") if isinstance(manifest, dict) else None
    if not isinstance(held, dict) or (canonical and not held):
        raise SystemExit(f"[pricebook] missing or empty held_plans map: {held_path}")
    book = policy.get("approved_products") or {}
    for pid, plan_ids in held.items():
        if (not isinstance(pid, str) or not isinstance(plan_ids, list) or not plan_ids
                or any(not isinstance(i, str) or not i for i in plan_ids)
                or len(set(plan_ids)) != len(plan_ids)):
            raise SystemExit(f"[pricebook] invalid held SKU list for product: {pid}")
        rule = book.get(pid)
        if not rule:
            raise SystemExit(f"[pricebook] held plan names unknown product: {pid}")
        known = {p["plan_id"]: p for p in rule.get("plans") or []}
        missing = [i for i in plan_ids if i not in known]
        if missing:
            raise SystemExit(f"[pricebook] held plan id not in pricebook for {pid}: {missing}")
        rule["held_plans"] = [
            {"plan_id": i, "label": known[i]["label"], "access_type": known[i].get("access_type", "personal")}
            for i in plan_ids
        ]
        rule["plans"] = [p for p in rule["plans"] if p["plan_id"] not in plan_ids]
        if not rule["plans"]:
            rule["mode"] = "inquiry"
            rule["note"] = ("Price on Request — no plan is currently taking new orders. Confirm the exact provider "
                            "tier, access method and availability with SaveOnSub support; no fixed price is published.")
    # Reject stale declared SKU counts before projecting public offers.
    if canonical:
        declared = (policy.get("commercial_hold") or {}).get("approved_sku_count")
        actual = sum(len(rule.get("plans") or []) + len(rule.get("held_plans") or [])
                     for rule in book.values())
        if declared is not None and declared != actual:
            raise SystemExit(f"[pricebook] approved_sku_count mismatch: declared={declared} actual={actual}")

    # Provider rights fail closed. Price approval is NOT account-sharing or
    # unrelated third-party seat resale authorization. Until a separately
    # reviewed exact-SKU contractual exception exists, no shared access can
    # be published, quoted as an order, or added to a governed cart.
    # Retain raw prices in source solely as historical records.
    for pid, rule in book.items():
        active = rule.get("plans") or []
        restricted = [p for p in active if p.get("access_type") == "shared"]
        if not restricted:
            continue
        held_rows = rule.setdefault("held_plans", [])
        known = {p["plan_id"] for p in held_rows}
        for plan in restricted:
            if plan["plan_id"] not in known:
                held_rows.append({
                    "plan_id": plan["plan_id"], "label": plan["label"],
                    "access_type": "shared",
                    "reason": "PROVIDER_RIGHTS_UNVERIFIED",
                })
        rule["plans"] = [p for p in active if p.get("access_type") != "shared"]
        if not rule["plans"]:
            rule["mode"] = "inquiry"
            rule["note"] = (
                "Shared-account access is not taking new orders while provider rights "
                "are unverified. Ask about customer-owned setup and training instead."
            )
    # The repository's own pricebook must have the UTSHO export (fail closed); an isolated
    # synthetic copy of the pricebook in a test folder keeps the behaviour it had before.
    utsho = path.parent / UTSHO_PRICES
    if canonical and (utsho.is_file() or path.resolve().parent == Path(__file__).resolve().parent / "ops"):
        apply_utsho_prices(policy, utsho)
    return policy


# UTSHO (the founder's master catalog) is the single source of selling prices.
# scripts/export_sos_site.py in UTSHO writes this file from the founder-approved
# standard price list; it is the only place a SaveOnSub price may come from.
UTSHO_PRICES = "utsho/sos-prices.json"
UTSHO_ACCESS = {"personal", "official", "team"}  # shared access is never sold from the overlay
UTSHO_DURATIONS = {"1 month", "1 year"}
NO_UTSHO_PRICE = ("Price on request: ask SaveOnSub on WhatsApp for the current plan, access method and price "
                  "before you pay.")


def apply_utsho_prices(policy: dict, path: Path) -> None:
    """Replace every sellable plan with the UTSHO-approved plans for that product.

    - A plan UTSHO approved for a product is sold at exactly the approved taka price.
    - A plan with no UTSHO-approved price is not sold and carries no number anywhere; it is
      recorded in rule["unpriced_plans"] (held_plans keeps its meaning: the CEO's HOLD
      manifest plus rights-restricted shared plans).
    - A product with no UTSHO-approved plan becomes Price on Request (ask on WhatsApp).
    - A product UTSHO marks for removal is not sold and says so.
    - The provider list price shown on a product page ("official_usd") is the UTSHO-verified
      US-dollar list price of the cheapest plan sold, or nothing.
    Fails closed when the file is missing, malformed or names an unknown product.
    """
    if not path.is_file():
        raise SystemExit(f"[pricebook] UTSHO price export missing: {path} (run UTSHO scripts/export_sos_site.py)")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SystemExit(f"[pricebook] invalid UTSHO price export: {path}: {exc}") from exc
    if data.get("business_id") != "sos" or not isinstance(data.get("prices"), list):
        raise SystemExit(f"[pricebook] UTSHO price export is not SaveOnSub's: {path}")
    book = policy.get("approved_products") or {}
    plans: dict[str, list[dict]] = {}
    dates: dict[str, str] = {}
    for row in data["prices"]:
        bdt = row.get("bdt")
        if not isinstance(bdt, int) or bdt <= 0:
            raise SystemExit(f"[pricebook] UTSHO row {row.get('ref')} has no valid price")
        usd = row.get("officialUsd")
        if usd is not None and (not isinstance(usd, (int, float)) or usd <= 0):
            raise SystemExit(f"[pricebook] UTSHO row {row.get('ref')} has an invalid provider list price")
        for spec in row.get("store") or []:
            pid = spec["product"]
            if pid not in book or pid.startswith("aips-"):
                raise SystemExit(f"[pricebook] UTSHO row {row['ref']} names an unknown product: {pid}")
            if spec.get("access_type") not in UTSHO_ACCESS or spec.get("duration") not in UTSHO_DURATIONS:
                raise SystemExit(f"[pricebook] UTSHO row {row['ref']} on {pid}: access {spec.get('access_type')!r} "
                                 f"or billing {spec.get('duration')!r} is not sellable")
            plans.setdefault(pid, []).append({
                "plan_id": spec["plan_id"], "label": spec["label"], "bdt": bdt, "duration": spec["duration"],
                "access_type": spec["access_type"], "utsho_ref": row["ref"], "official_usd_ref": usd,
            })
            dates[pid] = max(dates.get(pid, ""), str(row.get("approvedOn") or ""))
    removed = {item["product"]: item for item in data.get("remove_products") or []}
    # Brand takedown (CEO 2026-12-14, ops/BRAND-TAKEDOWN-2026-12-14.json): never sold, no page.
    takedown = path.parent.parent / "BRAND-TAKEDOWN-2026-12-14.json"
    if takedown.is_file():
        for pid in json.loads(takedown.read_text(encoding="utf-8")).get("products") or []:
            if pid in book:
                removed[pid] = {"product": pid, "reason_en": "SaveOnSub no longer offers this product."}
    for pid, rule in book.items():
        if pid.startswith("aips-"):
            continue  # other business unit: stays Price on Request
        approved = sorted(plans.get(pid, []), key=lambda p: (p["duration"] != "1 month", p["bdt"]))
        approved_ids = {p["plan_id"] for p in approved}
        if len(approved_ids) != len(approved):
            raise SystemExit(f"[pricebook] UTSHO export repeats a plan id on {pid}")
        reused = approved_ids & {h["plan_id"] for h in rule.get("held_plans") or []}
        if reused:
            raise SystemExit(f"[pricebook] UTSHO export would re-sell held plan(s) on {pid}: {sorted(reused)}")
        unpriced = [{"plan_id": old["plan_id"], "label": old["label"], "reason": "NO_UTSHO_APPROVED_PRICE"}
                    for old in rule.get("plans") or [] if old["plan_id"] not in approved_ids]
        if unpriced:
            rule["unpriced_plans"] = unpriced
        rule["plans"] = approved
        rule["official_usd"] = approved[0]["official_usd_ref"] if approved and pid not in removed else None
        if pid in removed:
            rule["plans"] = []
            rule["mode"] = "inquiry"
            rule["withdrawn"] = True
            rule["note"] = removed[pid].get("reason_en") or "SaveOnSub no longer sells this subscription."
        elif approved:
            rule["mode"] = "fixed"
            rule["approved_on"] = dates[pid]
            rule.pop("note", None)
        else:
            rule["mode"] = "inquiry"
            rule["note"] = NO_UTSHO_PRICE
    policy["utsho"] = {"updated": data.get("updated"), "rows": len(data["prices"]),
                       "store_plans": sum(len(v) for v in plans.values())}
