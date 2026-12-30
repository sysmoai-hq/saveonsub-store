"""Carry governed content from `_site/` into the v2 shell without retyping it.

The governed build is the only place where body copy, titles, descriptions, H1s and structured data are
approved. v2 changes the shell and the components; the words are carried over. This module reads one
governed HTML page and returns its head facts and a sanitised copy of its main content:

  * presentation is removed (classes, inline styles, scripts, buttons, forms, inline event handlers)
  * structure and words are kept (headings, paragraphs, lists, tables, definition lists, links)
  * internal links are rewritten to the preview's clean URLs; external links are kept as they are
"""
from __future__ import annotations

import html
import json
import posixpath
import re
from html.parser import HTMLParser

KEEP = {"h2", "h3", "h4", "p", "ul", "ol", "li", "table", "thead", "tbody", "tr", "th", "td", "caption", "a", "strong", "b", "em", "i",
        "br", "hr", "details", "summary", "dl", "dt", "dd", "blockquote", "small", "time", "code", "sup", "sub", "div", "section"}
VOID = {"br", "hr", "img", "input", "meta", "link", "source", "wbr"}
DROP = {"script", "style", "nav", "button", "form", "input", "select", "textarea", "svg", "canvas", "iframe", "template", "noscript", "img",
        "picture", "video", "audio", "h1", "label"}
DROP_CLASS = {"crumbs", "breadcrumb", "pill", "heroctas", "ctas", "pcard", "ptile", "fab", "buybar", "relgrid", "marquee", "hero-cards", "searchbar", "filters", "chips"}
DROP_ID = {"plans", "grid", "results", "filters"}
CALLOUT = {"notice", "quick-answer", "valuebox", "callout", "note", "warn"}


def head_facts(page: str) -> dict:
    def first(pattern: str) -> str:
        m = re.search(pattern, page, re.S)
        return html.unescape(m.group(1).strip()) if m else ""
    blocks = []
    for raw in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S):
        try:
            blocks.append(json.loads(raw))
        except ValueError:
            continue
    h1 = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", first(r"<h1[^>]*>(.*?)</h1>")))).strip()
    return {
        "lang": first(r'<html[^>]*\blang="([^"]+)"') or "en",
        "title": first(r"<title>(.*?)</title>"),
        "description": first(r'<meta name="description" content="([^"]*)"'),
        "canonical": first(r'<link rel="canonical" href="([^"]+)"'),
        "hreflang": dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', page)),
        "robots": first(r'<meta name="robots" content="([^"]*)"'),
        "h1": h1,
        "jsonld": blocks,
    }


def main_html(page: str) -> str:
    m = re.search(r"<main\b[^>]*>(.*)</main>", page, re.S)
    return m.group(1) if m else ""


def clean_href(href: str, page_path: str, base: str) -> str:
    """Rewrite an internal link to the preview's clean URL form; leave external, anchor and scheme links alone."""
    if not href or href.startswith(("#", "mailto:", "tel:", "http://", "https://", "//")):
        if href.startswith("https://saveonsub.com"):
            href = href[len("https://saveonsub.com"):] or "/"
        else:
            return href
    frag = ""
    if "#" in href:
        href, frag = href.split("#", 1)
        frag = "#" + frag
    if "?" in href:
        href = href.split("?", 1)[0]
    target = href if href.startswith("/") else posixpath.normpath(posixpath.join(posixpath.dirname("/" + page_path), href))
    if href.endswith("/") and not target.endswith("/"):
        target += "/"
    target = re.sub(r"(?:^|/)index\.html$", "/", target) if target.endswith("index.html") else target
    target = re.sub(r"\.html$", "", target)
    if target != "/" and target.endswith("/") and not target.endswith("blog/"):
        target = target.rstrip("/")
    return base + (target or "/") + frag


class _Sanitiser(HTMLParser):
    def __init__(self, page_path: str, base: str):
        super().__init__(convert_charrefs=True)
        self.page_path, self.base = page_path, base
        self.out: list[str] = []
        self.stack: list[tuple[str, str]] = []  # (tag, mode) where mode is emit, unwrap or skip
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in VOID:
            if not self.skip and tag in ("br", "hr"):
                self.out.append(f"<{tag}>")
            return
        classes = set((a.get("class") or "").split())
        if self.skip or tag in DROP or classes & DROP_CLASS or a.get("id") in DROP_ID or "onclick" in a or "hidden" in a:
            self.skip += 1
            self.stack.append((tag, "skip"))
            return
        if tag not in KEEP:
            self.stack.append((tag, "unwrap"))  # keep the children, drop the tag
            return
        extra = ""
        if tag == "a":
            href = clean_href(a.get("href", ""), self.page_path, self.base)
            extra = f' href="{html.escape(href, quote=True)}"'
            if href.startswith("http"):
                extra += ' rel="noopener nofollow"' if "nofollow" in (a.get("rel") or "") else ' rel="noopener"'
        elif tag in ("div", "section") and classes & CALLOUT:
            extra = ' class="callout"'
        elif tag in ("td", "th"):
            for key in ("colspan", "rowspan", "scope"):
                if a.get(key):
                    extra += f' {key}="{html.escape(a[key], quote=True)}"'
        elif tag == "table":
            self.out.append('<div class="tablewrap" tabindex="0" role="region" aria-label="table">')
        if tag in ("div", "section", "h2", "h3") and a.get("id") and re.fullmatch(r"[a-z][a-z0-9-]*", a["id"]):
            extra += f' id="{a["id"]}"'
        self.out.append(f"<{tag}{extra}>")
        self.stack.append((tag, "emit"))

    def handle_endtag(self, tag):
        if tag in VOID or not any(t == tag for t, _ in self.stack):
            return
        while self.stack:
            open_tag, mode = self.stack.pop()
            if mode == "emit":
                self.out.append(f"</{open_tag}>")
                if open_tag == "table":
                    self.out.append("</div>")
            elif mode == "skip":
                self.skip -= 1
            if open_tag == tag:
                break

    def handle_data(self, data):
        if not self.skip:
            self.out.append(html.escape(data, quote=False))


def sanitise(fragment: str, page_path: str, base: str = "") -> str:
    p = _Sanitiser(page_path, base)
    p.feed(fragment)
    p.close()
    text = "".join(p.out)
    for _ in range(4):  # remove wrappers left empty after drops
        text = re.sub(r"<(div|section|p|ul|ol|li|h2|h3|h4|dl|small|strong|b)(?: [^>]*)?>\s*</\1>", "", text)
    text = re.sub(r"<h([234])>([^<]*)</h\1>\s*(?=<h[234]>|$)", "", text)  # a heading whose block was replaced by a v2 component
    text = _level_headings(text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _level_headings(text: str, start: int = 1) -> str:
    """Keep the outline unbroken under the page H1: a heading may be at most one level deeper than the one before it."""
    prev, stack = start, []

    def fix(match: re.Match) -> str:
        nonlocal prev
        closing, level = match.group(1), int(match.group(2))
        if closing:
            return f"</h{stack.pop() if stack else level}"
        new = min(level, prev + 1)
        prev = new
        stack.append(new)
        return f"<h{new}"

    return re.sub(r"<(/?)h([2-6])\b", fix, text)


def visible_text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()
