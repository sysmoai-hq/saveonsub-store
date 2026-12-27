# Checkpoint — 2026-12-23 (supersedes 2026-11-17 below, kept as history)

- main af56d3a (#273 entertainment facts re-verified 23 Dec). Live: Cloudflare c1386e9d = main af56d3a, deployed 2026-12-22 22:15 UTC; rollback 587b88ad (main 35992e5, 14 Dec).
- Sitemap truth: 543 URLs; all 543 answered 200 on saveonsub.com after the release.
- How this release ran: the `production` secret `CLOUDFLARE_API_TOKEN` is invalid (HTTP 401 since at least 2 Dec), so with the CEO's approval the workflow's own gate, build, preflight, publish and verify steps were run from a cloud session with a one-hour scoped Pages token, which was deleted afterwards. `canonical-deploy-manual.yml` itself still cannot deploy until that secret is replaced.
- Freshness: every `ops/*COHORT-FACTS*.json` must be re-verified within 14 days or `build_site.py` stops. Entertainment is due again by 6 Jan 2027, and the Spotify new-user offer in it ends 31 Dec 2026. The other four cohort files were verified 21 Dec.
- Always re-read git/PR/Cloudflare state before acting; this file is a pointer, not authority.

---
# Checkpoint — 2026-11-17 (supersedes cycle 5 below, kept as history)

- main 247265c (#186 Product JSON-LD image fix). Live: Cloudflare b62a3ed7 = main ce942b4; rollback 7b3758b8. 247265c is merged but not yet deployed.
- Sitemap truth: 215 URLs (count <loc> entries, not lines).
- Held plans: 5 codes (ops/HELD-PLANS-2026-11-14.json).
- Deploy path: manual `canonical-deploy-manual.yml` now takes the approved SHA as input and requires it to equal main head; or CEO-PC `wrangler pages deploy` of a static `_site`.
- Open PRs: #187 (guide links), #163 #164 #170 #171 #172 (Order OS/support, own approval), #151, #118, #92, #74.
- Always re-read git/PR/Cloudflare state before acting; this file is a pointer, not authority.

---
# Checkpoint — cycle 5 (2026-11-03)

- main f265c25; live 77c20d55. PR #91 (CEO "APPROVED ALL" pricebook) open, CI green, unmerged.
- This branch is stacked on #91: adds `catalog_reconcile.py` (last build step) and fixes
  period labels so yearly / 6-month prices no longer render as "/ month".
- Reconcile result: 77 entries, 67 priced products, 133 plans, 10 inquiry, 0 mismatches.
  Five pricebook IDs have no catalog page and stay inquiry-only (see CAT-003).
- Generated ledger `ops/seo/control/product-coverage.json` is gitignored (contains
  provider-rights statuses); a private copy lives outside the repo on the CEO machine.
- Next: SEO-002 (Product/Offer schema) after CEO decision; SEO-003 keyword map.

## Cycle 2
- GSC (live Chrome): data only from 2026-10-31, 0 clicks / 0 impressions; indexing still processing. No baseline yet.
- kling-ai / pika-labs / gamma-pro are aliases of kling / pika / gamma; only replit and mistral remain held.
- Priced product pages now carry lastmod 2026-11-02 in sitemap; BN bundle-video title de-duplicated.
- Open: SEO-006 (20 indexable pages not in sitemap), ISO-001 (AIPS /modes pages, CEO).

## Cycle 3 (V13.0)
- `universe_registry.py --aips <checkout> --private-out <file>` classifies other units' catalogs; it never reads
  prices or sales copy. Its outputs stay private (gitignored), on the CEO machine under 00_CONTROL/saveonsub/.
- `tools_explorer.py` stages `/tools` (AI Tools Explorer) only when that private family file is present;
  publishing it needs a CEO decision (PUB-001).
- All five pricebook-only IDs resolved as aliases.

## Cycle 4
- `universe_registry.py --atlas <psv>` ingests the Notion ATLAS export (name, category, status/access, site host;
  no prices). Family flags are intersections, so one enterprise-only row does not hide a consumer family.
- Explorer skips families that are only other-unit packages, services or not-sellable per source.

## Cycle 5 (V14.0)
- `--seeds` ingests the workbook's research-seed list (category letter legend in the file header; tl;dv rejoined).
- Family status now follows SaveOnSub's own pricebook first: a family with an approved SaveOnSub plan is
  APPROVED_SELLABLE even when the research row carries no access type.
- Seed-only families have no official URL yet, so they stay NEEDS_FACT_VERIFICATION and off the explorer.
- Next: fuzzy-duplicate review of seed families (e.g. google gemini/google, kimi/moonshot, llama/meta).

## Cycle 6 (2026-11-06)
- New build step `product_rich_results.py` (after product_seo_enrich): price in title, price/payment meta,
  visible "Quick answer" + price & ordering FAQ, Product/Offer + FAQPage JSON-LD on 134 priced EN/BN pages.
  `--check` gate in quality-gates; 8 tests. AIPS + inquiry pages untouched.
- Keyword seed map: ops/seo/KEYWORD-MAP-2026-11-06.json (tiers A 18 / B 31 / C 18).
- /prices page dropped: hold_content_price_guard masks prices off product pages (SEO-007, CEO).
- /prices + /bn/prices staged by prices_page.py as pcard listing cards (guard card rule keeps only approved prices); links from every quick answer; sitemap +2.

## Cycle 7 (2026-11-06, after 542d854d live)
- Category pages now show approved 'From ৳X' card prices (guard CARD_LINK) with honest access labels
  (shared/mixed no longer 'Customer-specific'); site_seo_hygiene.py: category titles/meta/ItemList,
  og:image+twitter tags everywhere, 5 BN pages into sitemap. IndexNow key file + indexnow_submit.py
  (run only after a CEO-approved deploy).

## Cycle 8 (2026-11-10, design/conversion-seo-upgrade-2026-11-10)
- New build step `conversion_upgrade.py` (after prices_page, before price/claims guards; `--check` in quality-gates):
  134 priced product pages get a monogram tile, Key facts box, Compare plans table, How-ordering steps,
  related-product cards (no amounts: a product page may only show its own prices) and a mobile sticky
  buy bar reusing the page's WhatsApp prefill. Home (/ and /bn): shopper headline, trust bar now lists
  Shared, monogram cards, Why SaveOnSub, payment row, 5-question FAQ + matching FAQPage JSON-LD.
- Fixed: 80px global `section` padding left ~160px blank gaps on product pages; chatgpt-plus/claude-pro
  pages said "not a credential-sharing offer" directly under disclosed shared plans; "CEO-approved
  pricebook" internal wording shown to customers.
- CI: `! grep` lines never failed under `set -e` (bash exempts `!`); now `|| exit 1`. Stale
  "chatgpt-plus must not show ৳3,390" assertions flipped after CEO APPROVE PRICE 3390 (PR #117).
- Blog repair (same PR): hold_content_price_guard turned every legacy blog price into the phrase "current price on the product page" (up to 11x a page, titles like "Google AI Pro at current price on the product page — how is it possible?"). Source sentences rewritten without prices; table cells -> "See product page"; new step `blog_copy_polish.py` (after the guard, `--check`-able) collapses leftovers; Google AI Pro guide lost unverifiable claims (#1 seller, 211+ orders, "lowest-risk", "legitimate regional channels", 30-day guarantee). Bangla guide titles drop the brand suffix when over 60 chars. BN product-page template strings are now Bangla.
- Still open (CEO/facts): netflix-spotify-youtube-premium-price-bd and shared-vs-personal guides still carry 2026-09 era facts (Spotify/YouTube official prices, "Netflix has no official taka price", warranty wording) that need a fresh source check before they are rewritten.

## Cycle 9 (2026-11-10, seo/clean-links-release-audit-2026-11-10, PR #120)
- `link_hygiene.py` (after site_seo_hygiene): internal `*.html` links -> clean URLs; EN/BN hreflang pairs fixed.
- `release_truth_audit.py`: fail-closed pre-release audit (private files, WhatsApp number, dead links,
  sitemap/canonical/hreflang, JSON-LD offers visible, no ratings, AIPS price-free); `--manifest` writes the
  per-page manifest. AIPS `/modes/*` estimates are WARN only until ISO-001 is decided.
- `a11y_polish.py` (after link_hygiene, `--check`): axe WCAG 2 AA over all pages found two repeatable
  defects; scrollable `.tbl` wrappers become focusable labelled regions; in-text links underlined in
  style.css; `.btn` wraps under 480px (bkash blog overflowed at 375px); cookie-banner link underlined.
- Bangla: checkout, order, quiz, all, warranty notice and /bn/prices labels/categories translated;
  BN pages' quiz links now go to /bn/quiz (they pointed at the EN quiz). Doubled "support terms terms"
  from the warranty swap is collapsed in commercial_truth_v2. Bangla order page lost a "5–15 minutes"
  delivery promise; students.html description lost an unverified "student discount" claim.
- Google AI BD prices re-fetched 2026-11-10: unchanged (600 / 2,500 / 8,100 / 25,000 BDT).
- Motion v1 (CEO: "site looks boring"): `motion_polish.py` (after a11y_polish, `--check`) adds hero aurora,
  h1 highlight, a product-name rail (no prices) and a facts band counted from the catalog to EN/BN home,
  and versions `sw.js` CACHE from style/app/catalog content. CSS block "motion v1" + app.js reveal/count-up/
  ticker/scroll-progress; all off under prefers-reduced-motion. Mobile: logo/Track collision fixed, hero
  cards swipe, listing grids 2-up. `category_copy_polish.py` replaces 26 category intros that carried
  unverified numbers/stale "from ৳" prices and the unused official/shared·covered legend; BN cards read
  "৳X থেকে". BN home copy and ticker fully Bangla.

## Cycle 10 (2026-11-10) — buyer-phrase SEO
- Titles: "<X> Subscription Price in BD — from ৳N | SAVEONSUB" when it fits 60 chars (BD "subscription bd" phrasing out-searches "price in bd"); H1 unchanged.
- buyer_intent_polish.py: 3 answers per EN/BN product page from catalog only + FAQPage JSON-LD; `--check` in CI.
- Off-site gaps (owner actions): GSC request indexing for top product URLs, Google Business Profile, real customer reviews, BD backlinks/mentions.

## Cycle 11 (2026-11-11, CORTEX V3.0 Phase 10) — admin + Order OS on current main
- Branch `claude/sos-admin-orderos-on-main-2026-11-11` = main f5ee660 + the whole draft stack #50/#51/#53/#65/#67/#71/#75/#106
  (head of stack 6dc7a2b). 2 conflicts (.gitignore, stage_deploy.py excludes: union kept). Details and gaps C1–C12:
  `ops/order-os/INTEGRATION-2026-11-11.md`. Not merged, not deployed.
- Pricebook got stable `plan_id` on all 133 plans (prices unchanged). Server orders: allow-list personal/team = 71 plans;
  59 shared + 3 official-guide stay WhatsApp-only (provider-rights HOLD).
- `assets/order-v2.js` inert while server checkout is off; live checkout behaviour identical to main (browser test).
- Cloudflare read-only: D1 `saveonsub-order-os` exists with 0 tables; no SaveOnSub R2 bucket.
- Finance (Profit Tracker 1YlQf047…, read-only): ORDERS and REFUNDS header-only; ADS 1 row ($14.85, 46 chats,
  paid orders blank); MARGIN has 0 actual buy costs (133/133 blank) → every margin is an estimate.
- Next: CEO decision on the integration PR, then C2–C7 on staging with synthetic data.

## Cycle 2026-11-13 (CORTEX PRIME)
- main 8d480e5 = live (sw CACHE sos-58103dd90980, read in CEO Chrome 13 Nov). This file was stale since 3 Nov; the private
  CEO checkpoint (project Library, cortex-prime-2026-11-13/) is now the current-state record.
- GSC read 13 Nov: indexing is not the bottleneck (most priced pages indexed); impressions are near zero and branded only.
  Hub pages /all, /prices, /faq, /how-to-order, /students are "Crawled - currently not indexed". Next: unique Tier-A product
  copy + hub-page depth, not more URLs.
- New build step `support_terms_v1.py`: /warranty EN+BN rewritten to the Refund V1 rules (it had a duplicated title and a
  broken H1 left by an earlier global rename). Test: tests/test_support_terms_v1.py (also a post-build CI gate).
