#!/usr/bin/env python3
"""Final customer-facing commercial truth projection for the staged site.

Runs after legacy provider cohorts so this stage has the final word on public
prices, access labels and unsupported operational claims. It preserves canonical
URLs and the approved brand assets while replacing stale AI commerce with the
2026-09-17 governed projection.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from urllib.parse import quote as urlquote, unquote as urlunquote
from pricebook import load_policy

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
CATALOG = ROOT / "catalog.json"
POLICY = ROOT / "ops" / "PRICING-V2-2026-09-17.json"
REVISION = "pricing-v2-2026-09-17"
WA = "8801305869242"


def esc(value) -> str:
    return html.escape(str(value or ""), quote=True)


def money(value: int) -> str:
    return f"৳{int(value):,}"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def remove_jsonld(html_text: str, needles: tuple[str, ...]) -> str:
    pat = re.compile(r'<script\s+type=["\']application/ld\+json["\'][^>]*>.*?</script>', re.I | re.S)
    def repl(match):
        block = match.group(0)
        low = block.lower()
        return "" if any(n.lower() in low for n in needles) else block
    return pat.sub(repl, html_text)


def set_title(text: str, title: str) -> str:
    if re.search(r"<title>.*?</title>", text, re.I | re.S):
        return re.sub(r"<title>.*?</title>", f"<title>{esc(title)}</title>", text, count=1, flags=re.I | re.S)
    return text.replace("</head>", f"<title>{esc(title)}</title>\n</head>", 1)


def set_meta(text: str, name: str, content: str, prop: bool = False) -> str:
    attr = "property" if prop else "name"
    pat = re.compile(rf'<meta\s+{attr}=["\']{re.escape(name)}["\'][^>]*>', re.I)
    tag = f'<meta {attr}="{esc(name)}" content="{esc(content)}">'
    if pat.search(text):
        return pat.sub(tag, text, count=1)
    return text.replace("</head>", tag + "\n</head>", 1)


def add_revision_meta(text: str) -> str:
    if 'name="saveonsub-commercial-revision"' in text:
        return text
    return text.replace(
        "</head>",
        f'<meta name="saveonsub-commercial-revision" content="{REVISION}">\n</head>',
        1,
    )


def sanitize_common(text: str) -> str:
    # Unsupported global merchandising/operations claims. Provider references
    # such as "official provider pricing" are intentionally not blanket-removed.
    replacements = {
        "Official · Personal · Shared": "Customer-specific · Team / Workspace · Bundle · Setup / Service",
        "official · personal · shared": "customer-specific · team/workspace · bundle · setup/service",
        "shared, personal or official": "customer-specific, team/workspace, bundle or setup/service",
        "SHARED · POLICY RISK": "PRICE / ACCESS REVIEW REQUIRED",
        "SHARED · WARRANTY COVERED": "ACCESS METHOD REQUIRES CONFIRMATION",
        "WARRANTY COVERED": "SUPPORT TERMS: CONFIRM BEFORE PAYMENT",
        "100% official": "clearly labeled",
        "100% Official": "Clearly labeled",
        "100% authentic": "clearly labeled",
        "100% Authentic": "Clearly labeled",
        "customer-owned": "customer-specific",
        "Customer-owned": "Customer-specific",
        "instant delivery": "delivery timing confirmed before payment",
        "Instant delivery": "Delivery timing confirmed before payment",
        "human replies in minutes": "human support is available through WhatsApp",
        "Human replies in minutes": "Human support is available through WhatsApp",
        "delivered to WhatsApp": "coordinated through WhatsApp",
        "Delivered to WhatsApp": "Coordinated through WhatsApp",
        "the only BD store": "a Bangladesh subscription store",
        "The only BD store": "A Bangladesh subscription store",
        "Bangladesh's honest subscription store": "Bangladesh subscription store",
        "BANGLADESH'S HONEST SUBSCRIPTION STORE": "BANGLADESH SUBSCRIPTION STORE",
        "বাজারের সবচেয়ে সস্তা": "বর্তমান মূল্য অর্ডারের আগে নিশ্চিত করুন",
        "what&#x27;s the cheapest way to get AI tools?": "what&#x27;s a low-cost way to get AI tools?",
        "ওয়ারেন্টি": "সাপোর্ট শর্ত",
        "ওয়ারেন্টি": "সাপোর্ট শর্ত",
        "warranty": "support terms",
        "Warranty": "Support terms",
        "bestseller": "listed product",
        "Bestseller": "Listed product",
        # Business-boundary separation (CEO directive 2026-09-18): SaveOnSub is
        # presented as independently operated, not as a SYSmoAI venture/family/group.
        "A SYSmoAI venture — Dhaka, Bangladesh.": "Independently run — Dhaka, Bangladesh.",
        "A SYSmoAI venture from Dhaka.": "Independently run from Dhaka.",
        "operated by the SYSmoAI group, Dhaka, Bangladesh": "an independently operated service, Dhaka, Bangladesh",
        "SYSmoAI গ্রুপ দ্বারা পরিচালিত, ঢাকা, বাংলাদেশ": "স্বাধীনভাবে পরিচালিত, ঢাকা, বাংলাদেশ",
        "the SYSmoAI-family store": "an independent Bangladesh subscription store",
        "public brand (SYSmoAI family)": "public brand",
        "আমাদের পাবলিক ব্র্যান্ড (SYSmoAI)": "আমাদের পাবলিক ব্র্যান্ড",
        "the SYSmoAI-family store": "an independent Bangladesh subscription store",
        "আমাদের পাবলিক ব্র্যান্ড (SYSmoAI), লিখিত": "আমাদের পাবলিক ব্র্যান্ড, লিখিত",
        # Pay-After-Testing is a per-order exception, not a standard feature — the
        # default policy is payment verified before activation. These specific
        # sentences claimed or implied blanket/first-order entitlement.
        "A trust feature pioneered for first orders: the reseller sends access before you pay, you verify it works, then pay within an hour. SAVEONSUB offers it on most instant products.":
            "Payment is made only after support confirms the price, access method and timing in writing; use the standard checkout flow.",
        "5) Ideally: <b>pay-after-testing</b> for first orders.": "5) Get the price, access method and terms confirmed in writing before paying.",
        # /terms and /bn/terms section 1 and the Bangla section 3 (keys are the text
        # after the entries above have run): status wording as on the home page
        # and in llms.txt; no blanket statement about providers' terms.
        "SAVEONSUB is a subscription reseller and activation service an independently operated service, Dhaka, Bangladesh.":
            "SAVEONSUB is an independent online store and activation service based in Dhaka, Bangladesh.",
        "any provider whose products we resell/activate.": "any provider whose products are listed here.",
        "SAVEONSUB একটি সাবস্ক্রিপশন রিসেলার ও অ্যাক্টিভেশন সেবা, স্বাধীনভাবে পরিচালিত, ঢাকা, বাংলাদেশ।":
            "SAVEONSUB ঢাকা, বাংলাদেশ-ভিত্তিক একটি স্বাধীন অনলাইন স্টোর ও অ্যাক্টিভেশন সেবা।",
        "শেয়ার্ড সিট বেশিরভাগ প্রোভাইডারের শর্ত লঙ্ঘন করে — এ কারণেই সস্তা।":
            "শেয়ার্ড লেবেলযুক্ত প্ল্যানে একটি সাবস্ক্রিপশন কয়েকজন ব্যবহার করেন।",
        "Haven't sent payment yet? Send it via <b id=\"method2\">bKash</b> — or use <b>Pay-After-Testing</b> on your first order.":
            "Haven't sent payment yet? Send it via <b id=\"method2\">bKash</b> after support confirms the price and access method.",
        "Send money via <b id=\"method2\">bKash</b> (or use <b>Pay-After-Testing</b> on your first order).":
            "সাপোর্ট মূল্য ও অ্যাক্সেস পদ্ধতি নিশ্চিত করার পর <b id=\"method2\">bKash</b>-এ টাকা পাঠান।",
        # Remaining blanket replacement/guarantee-duration promises the generic
        # "(?:7|30)[- ]day (warranty|support terms)" regex below does not catch
        # because these specific sentences use the word "guarantee" rather than
        # "warranty"/"support terms", or combine both numbers in one sentence.
        "the lowest-risk product type, covered by a 30-day guarantee.": "the lowest-risk product type; order-specific support terms apply.",
        "That is why it earns a 30-day guarantee.": "That is why order-specific support terms apply.",
        "covered by our support terms (replacement in 1 hour, 7-day guarantee).": "covered by order-specific support terms shown before payment.",
        "SAVEONSUB replaces dead seats within 1 hour (7-day guarantee).": "SaveOnSub's order-specific support terms apply if a seat stops working.",
        # FAQ (EN + BN): no delivery-time, refund-shortcut or reminder promise
        # (AGENTS.md claim safety). Each sentence occurs in the visible answer
        # and in the FAQPage JSON-LD; one exact replacement keeps them equal.
        # Keys are the text as it stands after the entries above have run.
        "Instant products: 5–15 minutes on WhatsApp. Fast products: 1–2 hours. Managed personal accounts: 1–2 days. The SLA is printed on every product page — if we miss it badly, ask for a free extension.":
            "Delivery timing depends on the product and the access type. It is confirmed in writing on WhatsApp before you pay.",
        "Exact provider rules, delivery SLA and SaveOnSub support terms are shown for the selected plan.":
            "Exact provider rules and SaveOnSub support terms are shown for the selected plan; delivery timing is confirmed in writing before payment.",
        ". Short version: not delivered in 24h → full refund; dead seat we can't replace → refund for unused days; you changed your mind before delivery → full refund; after successful delivery → replacement-first, refund if we fail.":
            ". It lists the cases and the conditions. Ask support to confirm in writing what applies to your order before you pay.",
        "নার্ভাস নতুনদের জন্য: আগে অ্যাক্সেস পাঠাই, আপনি যাচাই করেন যে কাজ করছে, তারপর এক ঘণ্টার মধ্যে টাকা দেন। বেশিরভাগ ইনস্ট্যান্ট প্রোডাক্টে প্রথম অর্ডারে পাওয়া যায়। প্রোডাক্ট ও প্রথম অর্ডারের যোগ্যতা অনুযায়ী এটি পাওয়া যায়; অর্ডারের আগে জেনে নিন।":
            "এটি সব প্রোডাক্টে প্রযোজ্য নয়। নির্বাচিত প্রোডাক্ট বা অর্ডারের জন্য স্পষ্টভাবে অফার করা হলে সাপোর্ট পেমেন্টের আগে ধাপগুলো লিখিতভাবে নিশ্চিত করে। না হলে সাধারণ চেকআউট প্রক্রিয়া অনুসরণ করুন।",
        "কখনো না। কোনো অটো-চার্জ নেই — প্রতিবার আপনি ম্যানুয়ালি পে করেন। মেয়াদ শেষের ৩ দিন আগে হোয়াটসঅ্যাপে রিমাইন্ডার দিই; না চাইলে সাবস্ক্রিপশন এমনিই শেষ। আপনার টাকা আপনার নিয়ন্ত্রণে।":
            "স্টোর স্বয়ংক্রিয়ভাবে রিনিউয়াল চার্জ করে না। রিনিউয়াল ম্যানুয়াল: চালিয়ে যেতে চাইলে মেয়াদ শেষের আগে সাপোর্টে যোগাযোগ করুন। আপনার অর্ডারের জন্য স্পষ্টভাবে নিশ্চিত করা না হলে স্বয়ংক্রিয় রিমাইন্ডারের ওপর নির্ভর করবেন না।",
        " দেখুন। সংক্ষেপে: ২৪ ঘণ্টায় ডেলিভারি না হলে পূর্ণ রিফান্ড; রিপ্লেস করা না গেলে বাকি দিনের রিফান্ড; ডেলিভারির আগে মত বদলালে পূর্ণ রিফান্ড।":
            " দেখুন। কোন ক্ষেত্রে ও কী শর্তে রিফান্ড হয় তা সেখানে লেখা আছে। আপনার অর্ডারে কী প্রযোজ্য তা পেমেন্টের আগে সাপোর্টের কাছ থেকে লিখিতভাবে জেনে নিন।",
    }
    # Prose rewrites must never touch link targets: "warranty" -> "support
    # terms" previously turned href="warranty.html" into a broken
    # href="support terms.html" on every page. Mask href/src/action values and
    # bare URLs, rewrite the prose, then restore the originals exactly.
    masked: list[str] = []

    def _mask(m: "re.Match") -> str:
        masked.append(m.group(0))
        return f"\x00URL{len(masked) - 1}\x00"

    text = re.sub(r'\b(?:href|src|action)\s*=\s*(?:"[^"]*"|\'[^\']*\')|https?://[^\s"\'<>]+', _mask, text, flags=re.I)
    for old, new in replacements.items():
        text = text.replace(old, new)
    # "Warranty terms" / "1-hour replacement warranty" become doubled phrases
    # after the swap above ("Support terms terms"); collapse them.
    text = re.sub(r"\b(support terms)(?:\s+(?:support\s+)?terms)+\b", r"\1", text, flags=re.I)
    text = re.sub(r"\x00URL(\d+)\x00", lambda m: masked[int(m.group(1))], text)

    text = re.sub(r"(?:·|&middot;)\s*A SYSmoAI venture\.\s*", "· ", text)
    text = re.sub(r"একটি\s*SYSmoAI\s*উদ্যোগ[^।]*।\s*", "", text)
    text = re.sub(
        r'<tr><td><a href="https://sysmoai\.com"[^>]*>SYSmoAI</a></td><td>[^<]*</td></tr>',
        "",
        text,
        flags=re.I,
    )
    text = re.sub(r'<a href="https://sysmoai\.com"[^>]*>\s*SYSmoAI\s*</a>', "", text, flags=re.I)
    text = re.sub(
        r'"parentOrganization":\s*\{[^{}]*"name":\s*"SYSmoAI"[^{}]*\},?',
        "",
        text,
    )
    text = re.sub(r"5\s*[–-]\s*15\s*(?:minutes?|mins?|min)\b", "timing confirmed before payment", text, flags=re.I)
    text = re.sub(r"৫\s*[–-]\s*১৫\s*মিনিট", "ডেলিভারি সময় অর্ডারের আগে নিশ্চিত করা হয়", text)
    text = re.sub(r"\b1\s*[–-]\s*2\s*(?:days?|দিন)\b", "timing confirmed before payment", text, flags=re.I)
    text = re.sub(r"\b1[- ]hour\s+replacement\b", "order-specific support terms", text, flags=re.I)
    text = re.sub(r"\b(?:7|30)[- ]day\s+(?:warranty|support terms)\b", "order-specific support terms", text, flags=re.I)
    text = re.sub(r"\bSAVE\s+\d{1,3}%\b", "CONFIRM ACCESS TYPE", text, flags=re.I)
    text = re.sub(r"\b\d[\d,]*\+?\s+orders\b", "customer orders", text, flags=re.I)
    text = re.sub(r"\b\d[\d,]*\+?\s+customers\b", "customers", text, flags=re.I)
    text = re.sub(r"<s>\s*৳[\d,]+(?:\.\d+)?\s*</s>", "", text, flags=re.I)
    text = re.sub(r"\b(?:our\s+)?#1\s+(?:seller|product)\b", "listed product", text, flags=re.I)
    # Pay-After-Testing is not a general offer (EXEC-010 D6). Backstop for any
    # residual wording on pages not rewritten above; exec003_claims_guard.py
    # fails the build if any form survives.
    text = re.sub(r"\bPay[- ]?After[- ]?Testing\b", "order-specific payment/access confirmation", text, flags=re.I)

    # Every floating WhatsApp button sitewide (not just governed AI product
    # pages) used a raw, unescaped message spliced into a single-quoted JS
    # string literal inside an onclick attribute. That breaks or mis-renders on
    # apostrophes, ampersands and non-ASCII text, and makes HTML/JS escaping a
    # second manual step the generator could forget. Replace with a plain
    # percent-encoded anchor — no inline JS, no escaping required at the call
    # site. Governed product pages get their price-correct message from
    # rewrite_product_page() afterwards; this just makes every other instance
    # (checkout, non-AI product pages, blog posts, etc.) safe in the meantime.
    def _fab_to_anchor(m: "re.Match") -> str:
        # The onclick URL is already percent-encoded ("Hi!%20I%20want…"); decode it
        # first so quoting below yields "%20", not the customer-visible "%2520".
        raw_message = urlunquote(html.unescape(m.group(1)))
        href = f"https://wa.me/8801305869242?text={urlquote(raw_message, safe='')}"
        return f'<a class="fab fab-wa" href="{esc(href)}" target="_blank" rel="noopener" aria-label="WhatsApp">💬 WhatsApp</a>'

    text = re.sub(
        r'<button class="fab fab-wa" onclick="location\.href=\'https://wa\.me/8801305869242\?text=([^\']*)\'"[^>]*>.*?</button>',
        _fab_to_anchor,
        text,
        flags=re.S,
    )
    return text


def js_args(*values) -> str:
    raw = ",".join(json.dumps(v, ensure_ascii=False) for v in values)
    return html.escape(raw, quote=True)


def access_label(plan: dict, bn: bool = False) -> str:
    kind = plan.get("type") or plan.get("access_type")
    if bn:
        return {"personal": "কাস্টমার-নির্দিষ্ট অ্যাক্সেস", "team": "টিম / ওয়ার্কস্পেস অ্যাক্সেস",
                "shared": "শেয়ার্ড অ্যাকাউন্ট (একাধিক ব্যবহারকারী)", "official": "অফিসিয়াল প্ল্যান — সেটআপ সহায়তা",
                "bundle": "বান্ডেল"}.get(kind, "অ্যাক্সেস পদ্ধতি নিশ্চিত করুন")
    return {"personal": "Customer-specific access", "team": "Team / Workspace access",
            "shared": "Shared account (multiple users)", "official": "Official plan — setup help",
            "bundle": "Bundle"}.get(kind, "Confirm access method")


def access_class(access: str) -> str:
    """Badge colour for an access label: shared plans never get the 'personal' colour."""
    low = access.lower()
    if "shared" in low or "শেয়ার্ড" in access:
        return "shared"
    if "team" in low or "টিম" in access:
        return "team"
    if low.startswith("official") or access.startswith("অফিসিয়াল"):
        return "official"
    return "personal"


def duration_label(plan: dict, bn: bool = False) -> str:
    duration = plan.get("duration", "1 month")
    if bn:
        return {"1 month": "১ মাস", "6 months": "৬ মাস", "1 year": "১ বছর"}.get(duration, duration)
    return duration


def price_label(plan: dict, bn: bool = False) -> str:
    base = money(plan["bdt"])
    unit = plan.get("billing_unit", "month")
    if unit == "user/month":
        return f"{base} / {'ব্যবহারকারী / মাস' if bn else 'user / month'}"
    if unit == "year":
        return f"{base} / {'বছর' if bn else 'year'}"
    if unit == "6 months":
        return f"{base} / {'৬ মাস' if bn else '6 months'}"
    return f"{base} / {'মাস' if bn else 'month'}"


def product_main(product: dict, bn: bool) -> str:
    pid = product.get("id", "")
    name = product.get("name", pid)
    plans = product.get("plans") or []
    request_price = bool(product.get("request_price")) or not plans
    official_url = product.get("official_url") or product.get("url") or ""
    # Fail closed for provider USD figures the fact files could not confirm.
    from conversion_upgrade import UNVERIFIED_PROVIDER_USD
    official_usd = None if product.get("id") in UNVERIFIED_PROVIDER_USD else product.get("official_usd")
    prefix = "../.." if bn else ".."
    home = f"{prefix}/bn.html" if bn else f"{prefix}/index.html"
    all_link = f"{prefix}/all.html"
    checkout = f"{prefix}/checkout.html"
    cat = esc(product.get("category", "Subscriptions"))
    icon = esc(product.get("emoji", "✨"))

    if bn:
        heading = f"{name} — বাংলাদেশে মূল্য ও অ্যাক্সেস"
        intro = "বিকাশ, নগদ বা রকেটে টাকায় পেমেন্ট করুন। প্রতিটি প্ল্যানের পাশে অ্যাক্সেস টাইপ লেখা আছে; পেমেন্টের আগে WhatsApp-এ প্ল্যান, অ্যাক্সেস পদ্ধতি ও সময় নিশ্চিত করা হয়।"
        access_heading = "অ্যাক্সেস আগে নিশ্চিত করুন"
        access_copy = "SaveOnSub শেয়ার করা লগইনকে প্রোভাইডার-সমর্থিত ব্যক্তিগত বা টিম অ্যাক্সেস হিসেবে দেখায় না। সঠিক অ্যাক্সেস পদ্ধতি পেমেন্টের আগে লিখিতভাবে জানানো হয়; প্রোভাইডারের নিজস্ব চেকআউট মূল্য আলাদা হতে পারে।"
        how_heading = "অর্ডার করার আগে"
        how_items = ["সঠিক প্ল্যান বা টিয়ার নিশ্চিত করুন", "অ্যাক্সেস পদ্ধতি এবং অ্যাকাউন্ট বা ওয়ার্কস্পেসের মালিকানা নিশ্চিত করুন", "বর্তমানে পাওয়া যাচ্ছে কি না এবং কত সময় লাগবে তা নিশ্চিত করুন", "তারপর চেকআউটে দেখানো স্থানীয় পেমেন্ট পদ্ধতি ব্যবহার করুন"]
        independent = "SaveOnSub একটি স্বাধীন স্থানীয় সাবস্ক্রিপশন ও পেমেন্ট সহায়তা স্টোর; প্রোভাইডারের সাথে সম্পর্কের কথা কেবল স্পষ্ট প্রমাণ থাকলেই বলা হয়। প্রোভাইডারের প্ল্যান, সীমা ও শর্ত বদলাতে পারে।"
        confirm = "WhatsApp-এ বর্তমান মূল্য নিশ্চিত করুন"
        provider_text = "প্রোভাইডারের দাম ও শর্ত যাচাই করুন"
    else:
        heading = f"{name} Price in Bangladesh"
        intro = "Pay in taka with bKash, Nagad or Rocket. Every plan below shows its access type, and we confirm the exact plan, access method and timing on WhatsApp before you pay."
        access_heading = "Confirm the access model before payment"
        access_copy = "SaveOnSub does not present credential-sharing arrangements as provider-supported personal or team access. The exact access method is disclosed in writing before payment; the provider checkout price can be different."
        how_heading = "Before you order"
        how_items = ["Confirm the exact plan or tier", "Confirm the account/workspace access method and ownership", "Confirm current availability and delivery timing", "Then use the local payment method shown at checkout"]
        independent = "SaveOnSub is an independent local subscription/payment assistance store. Provider affiliation is stated only when it is explicitly evidenced. Provider plans, limits and terms can change."
        confirm = "Confirm current price on WhatsApp"
        provider_text = "Verify provider pricing/terms"

    if request_price:
        how_items = how_items[:3] + (["কোনো পেমেন্ট নয় যতক্ষণ না SaveOnSub লিখিতভাবে মূল্য ও অ্যাক্সেস পদ্ধতি নিশ্চিত করে"] if bn else
                                     ["No payment until SaveOnSub confirms the price and access method in writing"])

    provider_ref = ""
    # Bundles carry our own address as "official_url": that is not a provider reference.
    if official_url and "saveonsub.com" not in official_url:
        ref = f"{provider_text} ↗"
        usd = (f" · প্রোভাইডারের তালিকা মূল্য: ${official_usd:g}" if bn else f" · provider list reference: ${official_usd:g}") if isinstance(official_usd, (int, float)) else ""
        provider_ref = f'<a href="{esc(official_url)}" target="_blank" rel="noopener nofollow" style="font-size:13px;color:var(--muted);text-decoration:underline;display:inline-block;padding:6px 0">{esc(ref)}</a>{esc(usd)}'

    if request_price:
        # The query value needs percent-encoding (it's a URL, not HTML body
        # text) — esc() alone leaves literal spaces/commas/parens and mangles
        # non-ASCII product names. Same defect class fixed in the floating CTA.
        confirm_msg = urlquote(f"Hi, please confirm the current {name} price, exact tier and access method.", safe="")
        plan_html = f'''<div class="pcard"><div><b>{esc(confirm)}</b><br><span class="tos">{esc("PRICE ON REQUEST" if not bn else "মূল্য অনুরোধসাপেক্ষ")}</span></div><div class="ctas"><a class="btn btn-primary btn-sm" href="https://wa.me/{WA}?text={confirm_msg}" target="_blank" rel="noopener">{esc(confirm)}</a></div></div>'''
        anchor = esc(confirm)
    else:
        cards = []
        for plan in plans:
            label = str(plan.get("label", "Plan"))
            price = int(plan["bdt"])
            access = access_label(plan, bn)
            billing = price_label(plan, bn)
            plan_id = str(plan.get("plan_id") or "")
            if not plan_id:
                raise RuntimeError(f"Missing governed plan_id for {pid}: {label}")
            onclick = js_args(pid, label, price, name, plan_id)
            cards.append(
                f'''<div class="pcard" style="flex-direction:row;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px"><div><b>{esc(label)}</b><br><span class="tos {access_class(access)}">{esc(access)}</span><span style="font-size:12px;color:var(--muted)"> · {esc(duration_label(plan, bn))}</span></div><div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap"><span style="font-size:22px;font-weight:900;color:var(--green2)">{esc(billing)}</span><button class="btn btn-primary btn-sm" onclick="cartAdd({onclick})">{'কার্টে যোগ করুন' if bn else 'Add to cart'}</button></div></div>'''
            )
        plan_html = "\n".join(cards)
        anchor = ("From " if len(plans) > 1 and not bn else "") + money(min(int(p["bdt"]) for p in plans))

    caveat = ""
    if pid == "chatgpt-plus" and request_price:
        caveat = ("<div class=\"notice mt2\">ChatGPT Plus বর্তমানে commercial HOLD-এ আছে: এই পেজ থেকে অর্ডার বা পেমেন্ট নেওয়া হচ্ছে না। কোনো মূল্য প্রকাশিত নেই।</div>" if bn else
                  "<div class=\"notice mt2\">ChatGPT Plus is currently on commercial HOLD: it is not available to order or pay for from this page, and no price is published.</div>")
    elif pid == "google-ai-pro" and request_price:
        caveat = ("<div class=\"notice mt2\">Google AI Pro: মূল্য অনুরোধসাপেক্ষ। এই পেজে কোনো মূল্য বা চেকআউট নেই।</div>" if bn else
                  "<div class=\"notice mt2\">Google AI Pro is Price on Request. This page has no published price and no checkout.</div>")
    elif request_price:
        caveat = ""
    elif pid == "canva-pro" and any((pl.get("type") or pl.get("access_type")) == "team" for pl in plans):
        # Only while a Team seat is sold. CEO 2026-11-14: the Team seat is delivered as a Canva Team invitation to the buyer's own email. Nothing else is claimed.
        caveat = ("<div class=\"notice mt2\" data-canva-team-delivery=\"1\">Team seat: আপনি আপনার নিজের ইমেইলে Canva Team আমন্ত্রণ পান।</div>" if bn else
                  "<div class=\"notice mt2\" data-canva-team-delivery=\"1\">Team seat: you receive a Canva Team invitation to your own email.</div>")
    elif pid == "chatgpt-business":
        caveat = ("<div class=\"notice mt2\">ChatGPT Business একটি ওয়ার্কস্পেস প্ল্যান; ন্যূনতম সিট ও বিলিংয়ের নিয়ম OpenAI ঠিক করে। পেমেন্টের আগে এখনকার সিটের নিয়ম ও ওয়ার্কস্পেসে আপনার ভূমিকা জেনে নিন।</div>" if bn else
                  "<div class=\"notice mt2\">ChatGPT Business is a workspace product and provider minimum-seat/billing rules can apply. Confirm the current seat requirement and workspace role before payment.</div>")
    elif pid in {"chatgpt-go", "chatgpt-plus", "claude-pro"} and not any(
            (pl.get("type") or pl.get("access_type")) == "shared" for pl in plans):
        # Only true when no shared plan is listed on this page; a page that
        # also lists disclosed shared plans must not claim the opposite.
        caveat = ("<div class=\"notice mt2\">এখানে শেয়ার করা লগইন দেওয়া হয় না। আপনার জন্য ঠিক কীভাবে অ্যাক্টিভেট হবে, পেমেন্টের আগে তা জেনে নিন।</div>" if bn else
                  "<div class=\"notice mt2\">This listing is not a credential-sharing offer. Confirm the exact customer-specific activation method before payment.</div>")

    held = product.get("held_plans") or []
    if held and plans and not request_price:
        # The page also sells plans: say so first, so the notice does not read as "sold out".
        caveat += ('<div class="notice mt2" data-held-plans="1">উপরের প্ল্যানগুলো এখন অর্ডার করা যায়। এই পণ্যের অন্য কিছু প্ল্যান আপাতত বন্ধ আছে।</div>' if bn else
                   '<div class="notice mt2" data-held-plans="1">The plans listed above can be ordered now. Some other plans for this product are paused.</div>')
    elif held:
        # No plan label or price here: the notice must not re-advertise what is on hold.
        caveat += ('<div class="notice mt2" data-held-plans="1">এই পণ্যের কিছু প্ল্যান এখন নতুন অর্ডার নিচ্ছে না। এখন কী পাওয়া যায় তা WhatsApp-এ জিজ্ঞেস করুন।</div>' if bn else
                   '<div class="notice mt2" data-held-plans="1">Some plans for this product are not taking new orders right now. Ask on WhatsApp what is available.</div>')

    items = "".join(f"<li>{esc(x)}</li>" for x in how_items)
    # Price-on-request (HOLD) pages carry no checkout path at all.
    checkout_link = "" if request_price else f'<p><a class="btn btn-ghost btn-sm" href="{checkout}">{"চেকআউট দেখুন" if bn else "View checkout"}</a></p>'
    return f'''<main id="main" data-commercial-truth="{REVISION}"><div class="wrap" style="max-width:880px">
<div class="crumbs"><a href="{home}">{'হোম' if bn else 'Home'}</a> › <a href="{all_link}">{'সব সাবস্ক্রিপশন' if bn else 'All subscriptions'}</a> › {esc(name)}</div>
<div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap"><span style="font-size:46px">{icon}</span><div><h1 style="font-size:clamp(26px,4vw,38px)">{esc(heading)}</h1><span class="cat">{cat}</span></div></div>
<p class="sub mt2">{esc(intro)}</p>
<div class="anchor mt2"><span class="ours">{esc(anchor)}</span>{provider_ref}</div>
<h2 class="mt3" style="font-size:22px">{'বর্তমান অফার' if bn else 'Current public offer'}</h2>
<div class="grid mt2" style="grid-template-columns:1fr;gap:10px">{plan_html}</div>
{caveat}
<section class="mt3"><h2 style="font-size:22px">{esc(access_heading)}</h2><p>{esc(access_copy)}</p></section>
<section class="mt3"><h2 style="font-size:22px">{esc(how_heading)}</h2><ul>{items}</ul>{checkout_link}</section>
<div class="notice mt3">{esc(independent)}</div>
</div></main>'''


def rewrite_product_page(path: Path, product: dict, bn: bool) -> None:
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    name = product.get("name", product.get("id", "Subscription"))
    plans = product.get("plans") or []
    request_price = bool(product.get("request_price")) or not plans
    if bn:
        price_part = "বর্তমান মূল্য নিশ্চিত করুন" if request_price else f"{money(min(int(p['bdt']) for p in plans))} থেকে"
        title = f"{name} বাংলাদেশে — {price_part} | SAVEONSUB"
        desc = f"{name} বাংলাদেশে: বর্তমান SaveOnSub মূল্য, access method এবং provider tier পেমেন্টের আগে নিশ্চিত করুন।"
    else:
        price_part = "Current Price Confirmation" if request_price else f"From {money(min(int(p['bdt']) for p in plans))}"
        title = f"{name} Price in Bangladesh — {price_part} | SAVEONSUB"
        desc = f"{name} in Bangladesh: review the current SaveOnSub price and confirm the exact provider tier, access method and availability before payment."
    text = remove_jsonld(text, ('"@type": "FAQPage"', '"@type":"FAQPage"', '"@type": "Product"', '"@type":"Product"'))
    text = set_title(text, title)
    text = set_meta(text, "description", desc)
    text = set_meta(text, "og:title", title, prop=True)
    text = set_meta(text, "og:description", desc, prop=True)
    text = add_revision_meta(text)
    new_main = product_main(product, bn)
    if re.search(r'<main\b[^>]*>.*?</main>', text, re.I | re.S):
        text = re.sub(r'<main\b[^>]*>.*?</main>', new_main, text, count=1, flags=re.I | re.S)
    else:
        text = text.replace("</body>", new_main + "\n</body>", 1)

    # The floating WhatsApp FAB sits outside <main> and is not covered by the
    # product-body rewrite above. It was previously left carrying the raw
    # catalog's first plan (often a stale/cheaper credential-shared offer),
    # letting a buyer request a price the governed page no longer sells.
    if request_price:
        fab_msg = f"Hi, please confirm the current {name} price, exact tier and access method." if not bn \
            else f"হাই, {name}-এর বর্তমান মূল্য, exact tier ও access method নিশ্চিত করুন।"
    else:
        first = plans[0]
        fab_msg = f"Hi! I want to order {name} ({first.get('label', 'Plan')}, {money(int(first['bdt']))})" if not bn \
            else f"হাই! আমি {name} অর্ডার করতে চাই ({first.get('label', 'Plan')}, {money(int(first['bdt']))})"

    # Generate a plain percent-encoded anchor instead of inline onclick/location.href
    # JS with a raw, unescaped message spliced into a single-quoted JS string
    # literal inside an HTML attribute. That pattern breaks (or worse, silently
    # mis-renders) on apostrophes, ampersands, and non-ASCII/emoji content, and
    # is fragile to maintain. A href-only anchor needs only one encoding step
    # (percent-encoding the query value) and no JS-string escaping at all.
    fab_href = f"https://wa.me/8801305869242?text={urlquote(fab_msg, safe='')}"
    new_fab = f'<a class="fab fab-wa" href="{esc(fab_href)}" target="_blank" rel="noopener" aria-label="WhatsApp">💬 WhatsApp</a>'
    # sanitize_common() (run on every page before this governed-only rewrite)
    # already converts the legacy button/onclick form into the anchor form, so
    # in the real pipeline this will normally match the anchor. The button
    # pattern is kept too so this function is correct standalone (as exercised
    # by test_whatsapp_cta.py) regardless of call order.
    fab_pattern = re.compile(
        r'<button class="fab fab-wa" onclick="location\.href=\'https://wa\.me/8801305869242\?text=[^\']*\'"[^>]*>.*?</button>'
        r'|<a class="fab fab-wa" href="https://wa\.me/8801305869242\?text=[^"]*"[^>]*>.*?</a>',
        re.S,
    )
    new_text, replaced = fab_pattern.subn(new_fab, text, count=1)
    if replaced == 0:
        # Fail closed: a missing or unrecognized floating WhatsApp CTA must not
        # silently pass. Either the template changed (update the pattern above)
        # or this page genuinely lost its CTA (that's a real regression).
        try:
            shown_path = path.relative_to(SITE)
        except ValueError:
            shown_path = path
        raise SystemExit(f"[commercial-truth] expected floating WhatsApp CTA not found on governed page: {shown_path}")
    text = new_text
    path.write_text(sanitize_common(text), encoding="utf-8")


def card_price(product: dict, bn: bool) -> tuple[str, str]:
    plans = product.get("plans") or []
    if product.get("request_price") or not plans:
        return ("বর্তমান মূল্য নিশ্চিত করুন" if bn else "Confirm current price", "মূল্য/অ্যাক্সেস নিশ্চিত করুন" if bn else "Confirm price/access")
    low = min(int(p["bdt"]) for p in plans)
    label = ("৳" + f"{low:,}")
    if len(plans) > 1:
        label = ("থেকে " if bn else "From ") + label
    kinds = {p.get("type") or p.get("access_type") for p in plans}
    if kinds == {"team"}:
        access = "Team / Workspace"
    elif kinds == {"shared"}:
        access = "শেয়ার্ড অ্যাকাউন্ট" if bn else "Shared account"
    elif "shared" in kinds:
        # The lowest price is usually the shared plan; never label it customer-specific.
        access = "শেয়ার্ড ও পার্সোনাল প্ল্যান" if bn else "Shared and personal plans"
    else:
        access = "কাস্টমার-নির্দিষ্ট" if bn else "Customer-specific"
    return label, access


CARD_START = re.compile(r'(?=<(?:a|div)\b[^>]*class="pcard\b)')
CARD_PID = re.compile(r'href="[^"]*?\bp/([a-z0-9-]+?)(?:\.html)?(?=["?#])')


def patch_listing_cards(text: str, governed: dict, bn: bool) -> str:
    # Internal links are clean URLs by now (technical_seo_hardening strips
    # ".html"), so identify each card's product from either href form, and
    # patch every card on a line, not just the first.
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if "pcard" not in line:
            continue
        chunks = CARD_START.split(line)
        for j, chunk in enumerate(chunks):
            m = CARD_PID.search(chunk) if 'class="pcard' in chunk[:200] else None
            product = governed.get(m.group(1)) if m else None
            if not product:
                continue
            price, access = card_price(product, bn)
            chunk = re.sub(r'<div class="price">.*?</div>', f'<div class="price">{esc(price)}</div>', chunk, flags=re.I)
            chunk = re.sub(r'<span class="tos[^"]*">.*?</span>', f'<span class="tos {access_class(access)}">{esc(access)}</span>', chunk, flags=re.I)
            chunk = re.sub(r'<s>.*?</s>', '', chunk, flags=re.I)
            chunks[j] = chunk
        lines[i] = "".join(chunks)
    return "\n".join(lines)


def hold_projection(text: str, bn: bool) -> str:
    """EXEC-010 HOLD on non-product surfaces: no SaveOnSub sell price, bundle/Mode
    price, discount or savings figure. Official provider facts are untouched.
    Build-time only, so lifting the HOLD restores the source content."""
    on_request = "মূল্য অনুরোধসাপেক্ষ" if bn else "Price on request"
    text = re.sub(r'(<div class="price"[^>]*>)\s*৳\s?[\d,]+(?:\s*<s>[^<]*</s>)?\s*(</div>)', rf"\1{on_request}\2", text)
    text = re.sub(r'(<a class="btn[^"]*"[^>]*>)\s*(?:From\s+|থেকে\s+)?৳\s?[\d,]+\s*(</a>)', rf"\1{'দেখুন' if bn else 'View'}\2", text)
    text = re.sub(r'<span class="ours">Mode price: ৳[\d,]+</span>', f'<span class="ours">Mode price: {"অনুরোধসাপেক্ষ" if bn else "on request"}</span>', text)
    text = re.sub(r'<span class="official">Official total if activated separately: ~?৳[\d,]+</span>', "", text)
    text = re.sub(r"\s*Saves? ৳[\d,]+ vs…", "", text)
    text = re.sub(r"Save up to ৳[\d,]+ vs buying separately\.", "Bundle pricing is on request.", text)
    text = re.sub(r"(?:You both get )?<b>৳[\d,]+ off</b>[^<.।]*[.।]?", "Ask support for current written terms." if not bn else "বর্তমান লিখিত শর্তের জন্য সাপোর্টকে জিজ্ঞাসা করুন।", text)
    text = re.sub(r"get <b>৳[\d,]+ off</b>", "ask about", text)
    text = re.sub(r"<b>৳[০-৯\d,]+ ছাড়</b>", "লিখিত শর্তের জন্য সাপোর্টকে জিজ্ঞাসা করুন", text)
    text = re.sub(r"\b[Ff]rom ৳\s?[\d,]+(?:\.\d+)?", "price on request", text)
    text = re.sub(r"৳\s?[\d,]+\s*থেকে(?: শুরু)?", "মূল্য অনুরোধসাপেক্ষ", text)
    return text


def home_body(governed: dict, bn: bool) -> str:
    # Featured cards should be orderable; Runway is on HOLD, so Canva Pro takes its slot.
    picks = ["chatgpt-plus", "claude-pro", "google-ai-pro", "midjourney", "canva-pro", "github-copilot"]
    cards = []
    for pid in picks:
        product = governed.get(pid)
        if not product:
            continue
        price, access = card_price(product, bn)
        cards.append(f'<div class="pcard"><span class="icon">{esc(product.get("emoji", "✨"))}</span><h3>{esc(product.get("name", pid))}</h3><div class="price">{esc(price)}</div><span class="tos {access_class(access)}">{esc(access)}</span><div class="ctas"><a class="btn btn-primary btn-sm" href="p/{esc(pid)}.html">{"দেখুন" if bn else "View"}</a></div></div>')
    card_html = "".join(cards)
    categories = [
        ("🤖", "ai-assistants", "এআই অ্যাসিস্ট্যান্ট" if bn else "AI Assistants"),
        ("🎨", "ai-image-design", "ইমেজ ও ডিজাইন" if bn else "Image & Design"),
        ("🎬", "ai-video", "এআই ভিডিও" if bn else "AI Video"),
        ("🎙️", "ai-voice-music", "ভয়েস ও মিউজিক" if bn else "Voice & Music"),
        ("💻", "ai-code-dev", "কোডিং ও ডেভ" if bn else "Code & Dev"),
        ("✍️", "ai-writing", "এআই রাইটিং" if bn else "AI Writing"),
        ("🗂️", "workspace-productivity", "ওয়ার্কস্পেস" if bn else "Workspace"),
        ("🍿", "entertainment", "এন্টারটেইনমেন্ট" if bn else "Entertainment"),
        ("🔒", "vpn-security", "ভিপিএন ও সিকিউরিটি" if bn else "VPN & Security"),
        ("🎁", "bundles", "কাস্টম বান্ডেল" if bn else "Custom Bundles"),
    ]
    cat_html = "".join(f'<a class="cattile" href="c/{slug}.html"><span class="icon">{icon}</span>{esc(label)}</a>' for icon, slug, label in categories)
    if bn:
        eyebrow = "🇧🇩 বাংলাদেশ সাবস্ক্রিপশন স্টোর"
        h1 = "সঠিক সাবস্ক্রিপশন বেছে নিন। BDT-তে পেমেন্ট করুন। অ্যাক্সেস আগে বুঝে নিন।"
        sub = "AI, প্রোডাক্টিভিটি, স্ট্রিমিং সহ নানা সাবস্ক্রিপশন তুলনা করুন। নির্দিষ্ট দাম শুধু অনুমোদিত প্ল্যানে দেখানো হয়; বাকিগুলোতে পেমেন্টের আগে সঠিক প্ল্যান, অ্যাক্সেস পদ্ধতি ও বর্তমান দাম নিশ্চিত করা হয়।"
        how = [("১. প্রোডাক্ট বাছুন", "আপনার কাজ অনুযায়ী টুল বা প্ল্যান বেছে নিন।"), ("২. অ্যাক্সেস নিশ্চিত করুন", "পার্সোনাল, প্রোভাইডারের টিম/ওয়ার্কস্পেস সিট, বান্ডেল নাকি সেটআপ সার্ভিস, অ্যাক্সেসের সঠিক পদ্ধতি আগে জেনে নিন।"), ("৩. মূল্য নিশ্চিত করুন", "অনুমোদিত নির্দিষ্ট দাম থাকলে পেইজেই দেখবেন; না থাকলে হোয়াটসঅ্যাপে বর্তমান দাম আবার নিশ্চিত করা হবে।"), ("৪. তারপর পেমেন্ট", "প্রাপ্যতা, ডেলিভারির সময় ও সাপোর্ট শর্ত নিশ্চিত হওয়ার পর দেখানো লোকাল পদ্ধতিতে পেমেন্ট করুন।")]
        note = "SaveOnSub লগইন শেয়ার করার ব্যবস্থাকে প্রোভাইডার-সমর্থিত পার্সোনাল বা টিম প্ল্যান হিসেবে দেখায় না। SaveOnSub একটি স্বাধীন লোকাল সাবস্ক্রিপশন ও পেমেন্ট সহায়তা স্টোর; প্রোভাইডারের প্ল্যান ও শর্ত বদলাতে পারে।"
        browse = "সব সাবস্ক্রিপশন দেখুন"
        ask = "হোয়াটসঅ্যাপে সাহায্য নিন"
    else:
        eyebrow = "🇧🇩 BANGLADESH SUBSCRIPTION STORE"
        h1 = "Choose the right subscription. Pay in BDT. Know the access model first."
        sub = "Compare AI, productivity, streaming and other subscriptions. Fixed prices are published only for approved plans; dynamic plans require confirmation of the exact tier, access method and current checkout before payment."
        how = [("1. Pick the product", "Choose the tool or plan that matches the work you need to do."), ("2. Confirm access", "Know whether it is customer-specific, a provider-supported Team/Workspace seat, a Bundle, or a Setup/Service arrangement."), ("3. Confirm the price", "Approved fixed prices appear on the page; dynamic plans are reconfirmed against the current provider tier before payment."), ("4. Pay after confirmation", "Use the displayed local payment method after availability, delivery timing and support terms are confirmed.")]
        note = "SaveOnSub does not present credential-sharing arrangements as provider-supported personal/team commerce. SaveOnSub is an independent local subscription/payment assistance store; provider plans and terms can change."
        browse = "Browse subscriptions"
        ask = "Ask on WhatsApp"
    steps = "".join(f'<div class="step"><h3>{esc(a)}</h3><p>{esc(b)}</p></div>' for a, b in how)
    return f'''<header class="hero" id="main" data-commercial-truth="{REVISION}"><div class="wrap hgrid"><div><span class="pill">{esc(eyebrow)}</span><h1>{esc(h1)}</h1><p class="sub">{esc(sub)}</p><div class="heroctas"><a href="all.html" class="btn btn-primary">{esc(browse)} →</a><a href="https://wa.me/{WA}" class="btn btn-ghost" target="_blank" rel="noopener">{esc(ask)}</a></div><div class="ticker mt2"><span class="dotp"></span><span id="tick">{esc(note)}</span></div></div><div><div class="grid g3" style="gap:12px">{card_html}</div></div></div></header>
<section><div class="wrap"><span class="pill">{'ক্যাটাগরি' if bn else 'CATEGORIES'}</span><h2>{'প্রয়োজন অনুযায়ী ব্রাউজ করুন' if bn else 'Browse by what you need'}</h2><div class="grid g4 mt3">{cat_html}</div></div></section>
<section style="background:var(--bg2);border-block:1px solid var(--line)"><div class="wrap"><span class="pill">{'কীভাবে কাজ করে' if bn else 'HOW IT WORKS'}</span><h2>{'পেমেন্টের আগে গুরুত্বপূর্ণ তথ্য নিশ্চিত করুন' if bn else 'Confirm the important details before payment'}</h2><div class="steps mt3">{steps}</div></div></section>
<section><div class="wrap" style="max-width:900px"><div class="notice"><b>{'অ্যাক্সেস ও মূল্য নীতি:' if bn else 'Access and pricing policy:'}</b> {esc(note)}</div></div></section>'''


def rewrite_home(path: Path, governed: dict, bn: bool) -> None:
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    title = "SAVEONSUB — AI & Subscription Plans in Bangladesh" if not bn else "SAVEONSUB — বাংলাদেশে AI ও সাবস্ক্রিপশন প্ল্যান"
    desc = "Compare subscription plans in Bangladesh, see approved BDT prices and confirm the exact access model, provider tier and availability before payment." if not bn else "বাংলাদেশে subscription plan তুলনা করুন, approved BDT price দেখুন এবং payment-এর আগে exact access model, provider tier ও availability নিশ্চিত করুন।"
    text = remove_jsonld(text, ('"@type":"FAQPage"', '"@type": "FAQPage"', '"@type":"OnlineStore"', '"@type": "OnlineStore"'))
    text = set_title(text, title)
    text = set_meta(text, "description", desc)
    text = set_meta(text, "og:title", title, prop=True)
    text = set_meta(text, "og:description", desc, prop=True)
    text = add_revision_meta(text)
    replacement = home_body(governed, bn)
    if re.search(r'<header\s+class="hero"[^>]*>.*?(?=<footer\b)', text, re.I | re.S):
        text = re.sub(r'<header\s+class="hero"[^>]*>.*?(?=<footer\b)', replacement + "\n", text, count=1, flags=re.I | re.S)
    else:
        # Fail closed rather than leave a legacy commercial homepage untouched.
        raise SystemExit(f"[commercial-truth] homepage structure not recognized: {path}")
    path.write_text(sanitize_common(text), encoding="utf-8")


def main() -> int:
    if not SITE.exists():
        raise SystemExit("[commercial-truth] _site is missing; stage_deploy.py must run first")
    catalog = read_json(CATALOG)
    policy = load_policy(POLICY)
    if catalog.get("meta", {}).get("commercial_revision") != policy.get("revision"):
        raise SystemExit("[commercial-truth] catalog projection revision mismatch")

    products = {str(p.get("id")): p for p in catalog.get("products", []) if p.get("id")}
    governed = {
        pid: p for pid, p in products.items()
        if p.get("pricing_status") in {"approved-fixed", "price-review-required"}
    }

    # First sanitize every public HTML surface, then replace the high-risk AI and
    # bundle product bodies with deterministic governed content.
    html_files = list(SITE.rglob("*.html"))
    hold = (policy.get("commercial_hold") or {}).get("status") == "HOLD"
    for path in html_files:
        text = path.read_text(encoding="utf-8", errors="replace")
        text = sanitize_common(text)
        bn_page = "/bn/" in path.as_posix() or path.name == "bn.html"
        text = patch_listing_cards(text, governed, bn=bn_page)
        if hold:
            text = hold_projection(text, bn_page)
        path.write_text(text, encoding="utf-8")

    llms_txt = SITE / "llms.txt"
    if llms_txt.exists():
        llms_txt.write_text(sanitize_common(llms_txt.read_text(encoding="utf-8", errors="replace")), encoding="utf-8")

    rewrite_home(SITE / "index.html", governed, False)
    rewrite_home(SITE / "bn.html", governed, True)

    rewritten = 0
    for pid, product in governed.items():
        for path, bn in ((SITE / "p" / f"{pid}.html", False), (SITE / "bn" / "p" / f"{pid}.html", True)):
            if path.exists():
                rewrite_product_page(path, product, bn)
                rewritten += 1

    # Runtime/public catalog must expose the same revision as the HTML artifact.
    public_catalog = SITE / "assets" / "catalog.js"
    if not public_catalog.exists() or REVISION not in public_catalog.read_text(encoding="utf-8", errors="replace"):
        raise SystemExit("[commercial-truth] staged assets/catalog.js is not pricing-v2 governed")

    # Business-boundary separation gate: no staged page may describe SaveOnSub
    # as a SYSmoAI venture/family/group. Fail closed rather than let it reappear.
    boundary_violations = []
    boundary_scan_files = html_files + ([llms_txt] if llms_txt.exists() else [])
    for path in boundary_scan_files:
        text = path.read_text(encoding="utf-8", errors="replace")
        if re.search(r"SYSmoAI\s*(venture|family|group)|একটি\s*SYSmoAI\s*উদ্যোগ|SYSmoAI গ্রুপ", text, re.I):
            boundary_violations.append(str(path.relative_to(SITE)))
    if boundary_violations:
        raise SystemExit(
            "[commercial-truth] business-boundary violation — SYSmoAI venture/family/group language survived in: "
            + ", ".join(sorted(boundary_violations))
        )

    # The floating WhatsApp CTA lives outside <main> on every product page and is
    # hand-patched above. Confirm (a) every governed page actually has the CTA —
    # a missing/unrecognized CTA must FAIL the build, not be silently skipped —
    # and (b) it never quotes a price the page's own governed plan list does not
    # contain, the exact drift that let a buyer request a stale cheaper/shared
    # seat the main body no longer offers.
    from urllib.parse import urlsplit, parse_qs

    fab_violations = []
    for pid, product in governed.items():
        plans = product.get("plans") or []
        approved_prices = {int(p["bdt"]) for p in plans}
        for path, bn in ((SITE / "p" / f"{pid}.html", False), (SITE / "bn" / "p" / f"{pid}.html", True)):
            if not path.exists():
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            m = re.search(r'<a class="fab fab-wa" href="(https://wa\.me/8801305869242\?text=[^"]*)"', text)
            if not m:
                fab_violations.append(f"{path.relative_to(SITE)}: no floating WhatsApp CTA found (missing CTA is a failure, not a pass)")
                continue
            href = html.unescape(m.group(1))
            query_text = parse_qs(urlsplit(href).query).get("text", [""])[0]
            fab_prices = {int(n.replace(",", "")) for n in re.findall(r"৳([\d,]+)", query_text)}
            if fab_prices and not fab_prices.issubset(approved_prices):
                fab_violations.append(f"{path.relative_to(SITE)}: CTA quotes {sorted(fab_prices)}, approved={sorted(approved_prices)}")
    if fab_violations:
        raise SystemExit("[commercial-truth] floating WhatsApp CTA audit failed — " + "; ".join(fab_violations))

    print(f"[commercial-truth] revision={REVISION}; sanitized_html={len(html_files)}; rewritten_product_pages={rewritten}; governed_products={len(governed)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
