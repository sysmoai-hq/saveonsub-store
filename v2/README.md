# SaveOnSub v2 preview ("Plain Label")

A standalone, additive preview of a new shell and component system for saveonsub.com. It is **not** part of the live pipeline: `build_site.py` does not know it exists, nothing here is copied into `_site/`, and every page it writes is `noindex,nofollow`.

## What it does
`build_v2.py` reads the governed build output `_site/` and the price authority **read-only** and writes a preview to `v2/_site/` that mirrors the live URL patterns (English at `/`, Bangla under `/bn`).

- **Words are carried, not retyped.** Each preview page takes its title, meta description, H1, canonical URL, breadcrumb names, body copy and structured data from the governed page of the same path (`lib/carry.py`).
- **Protected facts come from the governed helpers.** Prices, plan names, access-type labels, durations and the WhatsApp link come from `_site/assets/catalog.js`, `pricebook.load_policy`, `commercial_truth_v2` (`access_label`, `price_label`, `duration_label`, `money`) and `site_config` (`lib/data.py`). The build stops if the public catalogue and the price authority disagree. No template, stylesheet, script or dictionary contains a price.
- **Interface strings live in dictionaries.** `ops/i18n/en.json` and `ops/i18n/bn.json`; a third language is one more file. An `en-XA` pseudo-locale (accented, about 40 percent longer) is generated on every build under `/xa/` to catch overflow.

## Why the folders are called `ops/` and `_site/`
The governed staging step (`stage_deploy.py`) copies every file in the repository into the release unless its folder name or extension is on its exclusion lists. `ops` and `_site` are on the folder list; `.py`, `.md` and `.mjs` are on the extension list. So v2 keeps its templates, dictionaries, styles, fonts and images under `v2/ops/` and writes its preview to `v2/_site/`, and nothing from v2 can reach the live release even before anyone edits the staging step. `tests/test_v2_build.py` proves it against the staging step's own lists. (A one-line proposal adds `v2` to that list as a second lock.)

## Run
```
python build_site.py            # the governed build; v2 needs its _site/ output
python v2/build_v2.py           # writes v2/_site/ (about one second)
python v2/serve.py 8765         # clean URLs, gzip, real 404; open http://127.0.0.1:8765/
python -m unittest discover -s tests -p 'test_v2_*.py'
node v2/qa/gates.mjs --base http://127.0.0.1:8765 --axe /path/to/axe.min.js --out gates.csv   # browser gates (needs Playwright)
python v2/build_v2.py --demo /some/new/folder   # portable sample with BDT ___ placeholders, opens from disk
```
After `build_site.py`, restore its residue (`git checkout -- catalog.json assets/catalog.js ops/seo/control/product-coverage.json`) before committing.

## Layout
| Path | What |
|---|---|
| `build_v2.py` | orchestrator: shell, special pages (search, 404, style guide), assets, search index, report |
| `lib/data.py` | read-only access to governed data |
| `lib/carry.py` | reads a governed page; sanitises its main content for the v2 shell |
| `lib/pages.py` | page builders: home, all, category, product, prices, guide, generic page |
| `lib/render.py` | tiny template engine, locale loader, pseudo-locale, icons, plan label |
| `lib/testkit.py` | helpers for `tests/test_v2_*.py` |
| `ops/templates/*.html` | templates (`{{name}}`, `{{t.key}}`; `{{UPPER_CASE}}` stays for a human to fill) |
| `ops/search_aliases.json` | Bangla-script and short names people type |
| `ops/assets/v2.css`, `ops/assets/v2-components.css` | tokens, base, components (inlined into each page; one hash for a CSP) |
| `ops/assets/v2.js` | search and Escape-to-close for the menu (about 5 KB; the menu itself is a native `<details>`) |
| `ops/assets/fonts/` | Inter (variable, Latin), Noto Sans Bengali 400 and 700, a one-glyph taka subset; all SIL OFL 1.1 |
| `ops/assets/img/scene-1..6.svg` | the six story scenes (code-made; always shown with the "Illustration" tag) |
| `qa/gates.mjs` | browser gates: reflow, layout shift, third-party hosts, axe, no-JS, reduced motion, dark contrast |
| `_site/` | build output (git-ignored) |

## Rules built into the code and tests
- every page: `lang`, `noindex,nofollow`, one H1, canonical equal to the live page's canonical
- prices in labels and JSON-LD equal the price authority; held plans never appear; price-on-request products show no price
- the WhatsApp order message equals the governed page's message
- FAQ structured data is kept only when every question is visible on the page
- brand files are byte-identical copies, checked against `assets/brand/brand-export.json`
- no new third-party host, no inline script, no inline event handler
- no price literal and no forbidden claim wording in v2 source or dictionaries
- every illustration carries the "Illustration" tag
- HTML plus CSS at most 60 KB gzipped per page, JS at most 10 KB, fonts at most 160 KB

## What is deliberately not here
The cart, checkout, order, tracking and quiz pages keep their governed versions (they depend on `assets/app.js` and `assets/order-*.js`, which are propose-only). Product pages in the preview order through WhatsApp directly. Wiring v2 into the live pipeline is a proposal, never a patch: see the delivery's `build-kit/INTEGRATION-MAP.md`.

All interface copy is a draft: `needs-owner-review`; Bangla is also `needs-native-review`.
