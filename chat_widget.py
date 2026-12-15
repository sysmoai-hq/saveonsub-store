#!/usr/bin/env python3
"""Website AI chat: publish it only when ops/CHAT-WIDGET.json is enabled.

Off (the default): remove assets/chat-widget.js from ``_site``; no page, header or
request mentions the chat, so the live site is unchanged.

On: add one deferred, content-versioned script tag to each page that already loads
app.js, and add the engine's origin to the CSP connect-src. The build stops unless
the switch carries an approval and a clean https origin, and unless the contact and
privacy pages already tell visitors about the AI assistant. ``--check`` re-verifies.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from site_config import SUPPORT_PHONE_DIGITS

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
SWITCH = ROOT / "ops" / "CHAT-WIDGET.json"
ASSET = "assets/chat-widget.js"
# Payment steps stay free of the chat: nothing should compete with the written confirmation.
SKIP = {f"{d}{n}.html" for d in ("", "bn/") for n in ("checkout", "order")} | {"offline.html", "404.html"}
APP_JS = re.compile(r'<script src="[^"]*assets/app\.js[^"]*"></script>')
TAG = re.compile(r'\n?<script src="/assets/chat-widget\.js[^>]*></script>')
ORIGIN = re.compile(r"https://[a-z0-9-]+(?:\.[a-z0-9-]+)+")
# Not "AI Assistants": that is a product category in every page's menu.
AI_NAMED = re.compile(r"AI assistant(?!s)|AI সহকারী", re.I)


def switch_errors(cfg: dict) -> list[str]:
    """Reasons an enabled switch may not be published."""
    errors = []
    if not ORIGIN.fullmatch(str(cfg.get("api_base", ""))):
        errors.append("api_base must be a bare https origin, e.g. https://chat.example.com")
    if not cfg.get("approved_by") or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(cfg.get("approved_on", ""))):
        errors.append("approved_by and approved_on (YYYY-MM-DD) are required")
    return errors


def copy_errors(site: Path) -> list[str]:
    """Public pages that would be untrue, or silent, once an AI answers visitors."""
    errors = []
    for rel in ("contact.html", "bn/contact.html"):
        if re.search(r"\bno bots\b", (site / rel).read_text(encoding="utf-8"), re.I):
            errors.append(f'{rel} still says "No bots"')
    for rel in ("privacy.html", "bn/privacy.html"):
        if not AI_NAMED.search((site / rel).read_text(encoding="utf-8")):
            errors.append(f"{rel} does not mention the AI assistant")
    return errors


def tag(cfg: dict, site: Path) -> str:
    version = hashlib.sha256((site / ASSET).read_bytes()).hexdigest()[:10]
    return (f'\n<script src="/{ASSET}?v={version}" defer data-api="{cfg["api_base"]}" '
            f'data-wa="{SUPPORT_PHONE_DIGITS}"></script>')


def targets(site: Path):
    for page in sorted(site.rglob("*.html")):
        rel = page.relative_to(site).as_posix()
        text = page.read_text(encoding="utf-8")
        yield page, rel, text, rel not in SKIP and bool(APP_JS.search(text))


def with_origin(headers: str, origin: str) -> str:
    found = re.findall(r"connect-src [^;]*", headers)
    if len(found) != 1:
        raise SystemExit("[chat-widget] FAIL — expected exactly one connect-src in _headers")
    return headers if origin in found[0].split() else headers.replace(found[0], f"{found[0]} {origin}")


def apply(cfg: dict, site: Path) -> int:
    if cfg.get("enabled") is not True:
        (site / ASSET).unlink(missing_ok=True)
        return 0
    headers = site / "_headers"
    headers.write_text(with_origin(headers.read_text(encoding="utf-8"), cfg["api_base"]), encoding="utf-8", newline="\n")
    new_tag, done = tag(cfg, site), 0
    for page, _, text, wanted in targets(site):
        clean = TAG.sub("", text)
        new = APP_JS.sub(lambda m: m.group(0) + new_tag, clean, count=1) if wanted else clean
        if new != text:
            page.write_text(new, encoding="utf-8")
        done += wanted
    return done


def check(cfg: dict, site: Path) -> list[str]:
    on = cfg.get("enabled") is True
    errors = []
    if (site / ASSET).exists() != on:
        errors.append(f"{ASSET} is {'missing' if on else 'published while the switch is off'}")
        if on:
            return errors
    expected = tag(cfg, site) if on else ""
    for _, rel, text, wanted in targets(site):
        if text.count("chat-widget") != int(on and wanted) or (on and wanted and expected not in text):
            errors.append(f"{rel}: chat script tag does not match the switch")
    if on:
        headers = (site / "_headers").read_text(encoding="utf-8")
        if with_origin(headers, cfg["api_base"]) != headers:
            errors.append("_headers: connect-src does not allow the engine")
    return errors


def main(argv: list[str]) -> int:
    if not SITE.is_dir():
        print("[chat-widget] FAIL — _site missing; run build_site.py")
        return 1
    cfg = json.loads(SWITCH.read_text(encoding="utf-8"))
    on = cfg.get("enabled") is True
    errors = switch_errors(cfg) + copy_errors(SITE) if on else []
    if not errors:
        if "--check" not in argv:
            apply(cfg, SITE)
        errors = check(cfg, SITE)
    if errors:
        print("\n".join(f"[chat-widget] FAIL — {e}" for e in errors[:20]))
        return 1
    print(f"[chat-widget] PASS — switch is {'ON' if on else 'OFF; nothing published'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
