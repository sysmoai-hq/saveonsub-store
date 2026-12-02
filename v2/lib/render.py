"""Template engine, locale dictionaries and shared components for the v2 preview.

Templates live in `v2/ops/templates/*.html`. Placeholders:
  {{name}}       a value from the context (already-safe HTML supplied by the builder)
  {{t.a.b}}      a string from the locale dictionary, HTML-escaped
  {{UPPER_CASE}} left untouched: an owner placeholder such as {{OWNER_NAME}} that a human fills in later
A missing placeholder is an error (fail closed), so a template can never ship with a hole.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from urllib.parse import quote

V2 = Path(__file__).resolve().parent.parent
SOURCES = V2 / "ops"  # templates, dictionaries, styles and fonts; the folder name keeps them out of the governed release
TEMPLATES = SOURCES / "templates"
I18N = SOURCES / "i18n"
_PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z0-9_.]+)\s*\}\}")
_cache: dict[str, str] = {}

ICONS = {
    "chat": '<path d="M4 5h16v11H9l-5 4z"/>',
    "search": '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "ai-assistants": '<path d="M4 5h16v11H9l-5 4z"/><path d="M12 8v5M9.5 10.5h5"/>',
    "ai-image-design": '<path d="M4 5h16v14H4z"/><path d="M4 15l4-4 4 4 3-3 5 5"/><circle cx="15.5" cy="9.5" r="1.5"/>',
    "ai-video": '<path d="M4 6h12v12H4z"/><path d="M16 10l4-2v8l-4-2"/>',
    "ai-voice-music": '<path d="M5 10v4M9 7v10M13 4v16M17 8v8M21 11v2"/>',
    "ai-code-dev": '<path d="M9 7l-5 5 5 5M15 7l5 5-5 5"/>',
    "ai-writing": '<path d="M5 20h14"/><path d="M7 16l9-9 3 3-9 9H7z"/>',
    "workspace-productivity": '<path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z"/>',
    "entertainment": '<path d="M3 6h18v11H3z"/><path d="M8 21h8"/><path d="M10 9.5l5 2-5 2z"/>',
    "education-career": '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11.5V16c3 2.5 9 2.5 12 0v-4.5"/>',
    "vpn-security": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
    "bundles": '<path d="M4 8l8-4 8 4-8 4z"/><path d="M4 12l8 4 8-4"/><path d="M4 16l8 4 8-4"/>',
    "gaming": '<path d="M6 9h12a4 4 0 014 4v2a3 3 0 01-5.5 1.5L15 15H9l-1.5 1.5A3 3 0 012 15v-2a4 4 0 014-4z"/><path d="M7 12v2M6 13h2"/><circle cx="16.5" cy="13" r=".8"/>',
    "bd-lifestyle": '<path d="M5 8h14l-1 12H6z"/><path d="M9 8V6a3 3 0 016 0v2"/>',
    "guide": '<path d="M5 4h11l3 3v13H5z"/><path d="M8 9h8M8 13h8M8 17h5"/>',
    "page": '<path d="M6 3h9l4 4v14H6z"/><path d="M15 3v4h4"/>',
}


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def icon(name: str, cls: str = "") -> str:
    body = ICONS.get(name) or ICONS["page"]
    attr = f' class="{cls}"' if cls else ""
    return (f'<svg{attr} viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.75" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{body}</svg>')


def pseudo(value):
    """en-XA pseudo-locale: accents plus about 40 percent extra length; {placeholders} are preserved."""
    if isinstance(value, dict):
        return {k: (v if k == "_meta" else pseudo(v)) for k, v in value.items()}
    table = str.maketrans("aeiouyAEIOUYcnsz", "áéíóúýÁÉÍÓÚÝçñšž")
    parts = re.split(r"(\{\{?[^}]*\}?\})", value)
    text = "".join(p if p.startswith("{") else p.translate(table) for p in parts)
    pad = " ~" * max(1, len(value) * 2 // 10)
    return f"[{text}{pad}]"


def load_locales() -> dict[str, dict]:
    locales = {}
    for path in sorted(I18N.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        locales[data["_meta"]["code"]] = data
    if "en" not in locales:
        raise SystemExit("[v2] i18n/en.json is required")
    xa = pseudo(locales["en"])
    xa["_meta"] = dict(locales["en"]["_meta"], code="en-XA", lang="en-XA", prefix="/xa", name="Pseudo")
    locales["en-XA"] = xa
    return locales


def keys(d: dict, prefix: str = "") -> set[str]:
    out = set()
    for k, v in d.items():
        if k == "_meta":
            continue
        out |= keys(v, f"{prefix}{k}.") if isinstance(v, dict) else {prefix + k}
    return out


class Locale:
    def __init__(self, data: dict, fallback: dict):
        self.data, self.fallback = data, fallback
        self.meta = data["_meta"]
        self.code, self.lang, self.prefix = self.meta["code"], self.meta["lang"], self.meta["prefix"]
        self.bn = self.lang.startswith("bn")

    def t(self, key: str, **fmt) -> str:
        node = self.data
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                raise KeyError(f"[v2] missing i18n key {key!r} in locale {self.code}")
            node = node[part]
        text = str(node)
        for name, value in fmt.items():
            text = text.replace("{" + name + "}", str(value))
        return text


def render(template: str, locale: Locale, /, **ctx) -> str:
    if template not in _cache:
        _cache[template] = (TEMPLATES / f"{template}.html").read_text(encoding="utf-8")

    def sub(match: re.Match) -> str:
        key = match.group(1)
        if key.startswith("t."):
            return esc(locale.t(key[2:]))
        if key in ctx:
            return str(ctx[key])
        if re.fullmatch(r"[A-Z][A-Z0-9_]*", key):
            return match.group(0)
        raise KeyError(f"[v2] template {template}.html needs {key!r}")

    return _PLACEHOLDER.sub(sub, _cache[template]).strip()


def wa_link(base_url: str, message: str) -> str:
    return f"{base_url}?text={quote(message, safe='')}"


def label(locale: Locale, *, kind: str, access: str, name_html: str, meta: str, price_html: str, cta: str = "", large: bool = False,
          ask: bool = False, heading: str = "h3") -> str:
    return render("label", locale, kind=esc(kind), size=" label--lg" if large else "", access=esc(access), h=heading, name=name_html,
                  meta=esc(meta), price=price_html, price_class=" label__price--ask" if ask else "", cta=cta)


def jsonld(blocks: list) -> str:
    return "\n".join('<script type="application/ld+json">' + json.dumps(b, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>"
                     for b in blocks)
