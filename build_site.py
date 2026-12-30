#!/usr/bin/env python3
"""Canonical staged-site build orchestrator.

Keep vercel.json's buildCommand short enough for Vercel schema limits while
preserving the exact ordered, fail-closed build pipeline used to validate the
same hardened artifact intended for canonical Cloudflare Pages production.
"""
import subprocess
import sys

STEPS = [
    "check_prices.py",
    "provider_fact_freshness.py",
    "catalog_source_hardening.py",
    "apply_pricing_v2.py",
    "brand_takedown.py --catalog",
    "build_public_catalog.py",
    "catalog_hold_gate.py",
    "stage_deploy.py",
    "brand_takedown.py --early",
    "release_hardening.py",
    "google_ai_cohort.py",
    "chatgpt_cohort.py",
    "design_cohort.py",
    "claude_cohort.py",
    "supergrok_cohort.py",
    "perplexity_cohort.py",
    "entertainment_cohort.py",
    "runway_cohort.py",
    "trust_cohort.py",
    "homepage_truth_cohort.py",
    "cache_safe_brand.py",
    "technical_seo_hardening.py",
    "commercial_truth_v2.py",
    "bangla_guides.py",
    "tools_explorer.py",
    "ai_tools_directory.py",
    "product_seo_enrich.py",
    "product_rich_results.py",
    "prices_page.py",
    "all_static_index.py",
    "conversion_upgrade.py",
    "sanitize_pricing_v2_legacy.py",
    "hold_content_price_guard.py",
    "blog_copy_polish.py",
    "guide_article_dates.py",
    "guide_internal_links.py",
    "site_seo_hygiene.py",
    "link_hygiene.py",
    "hreflang_integrity.py",
    "a11y_polish.py",
    "motion_polish.py",
    "bn_guide_hub.py",
    "tech_motion.py",
    "category_copy_polish.py",
    "buyer_intent_polish.py",
    "ai_search_facts.py",
    "fab_polish.py",
    "mobile_policy_tables.py",
    "support_terms_v1.py",
    "coverage_disclosure.py",
    "order_sequence_truth.py",
    "checkout_sequence_truth.py",
    "bn_buyer_copy.py",
    "store_ux_polish.py",
    "home_visuals.py",
    "chat_widget.py",
    "brand_takedown.py",
    "language_annotations.py",
    "audit_commercial_truth_v2.py",
    "exec003_claims_guard.py",
    "shared_copy_check.py",
    "audit_policy.py",
    "catalog_reconcile.py",
    "cross_unit_quarantine.py",
    "breadcrumb_schema_sync.py",
    "brand_takedown.py",
]


def main():
    for script in STEPS:
        print(f"BUILD STEP — {script}", flush=True)
        subprocess.run([sys.executable, *script.split()], check=True)
    print("Canonical site build OK", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
