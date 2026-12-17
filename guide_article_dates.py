#!/usr/bin/env python3
"""Article `dateModified` for staged guides (build step, after blog_copy_polish).

The English guides under /blog print a date in their first pill
("GUIDE · UPDATED 2026-09-03") but their Article JSON-LD carried no date at
all. This step copies that visible "UPDATED" date into `dateModified`, so the
structured data says what the page says.

Rules (AGENTS.md SEO no-regression contract, points 6 and 7):
- the date is read from the page; this step never invents one and never uses
  the build clock, so a rebuild cannot make a guide look fresher;
- an Article that already has `dateModified` is left alone (the Bangla guides
  set their own dates in bangla_guides.py);
- `datePublished` is not added: the pages print no first-published date, and
  structured data must match visible content;
- only an "UPDATED" pill counts. A "VERIFIED" pill is the day provider facts
  were re-checked, which can move without the guide changing, so those guides
  get no date here;
- a guide whose pill has no date gets nothing.

`--check` verifies the staged artifact without writing.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
PILL = re.compile(r'<span class="pill">([^<]*)</span>')
DAY = re.compile(r"\bUPDATED\s+(\d{4}-\d{2}-\d{2})\b")


def visible_date(text: str) -> str | None:
    """The ISO date printed in the first pill of the page, if it is a real day."""
    pill = PILL.search(text)
    if not pill:
        return None
    day = DAY.search(pill.group(1))
    if not day:
        return None
    try:
        dt.date.fromisoformat(day.group(1))
    except ValueError:
        return None
    return day.group(1)


def article_block(text: str):
    """(match, data) for the page's Article JSON-LD, or (None, None)."""
    for m in LD.finditer(text):
        try:
            data = json.loads(m.group(2))
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("@type") == "Article":
            return m, data
    return None, None


def stamp(text: str) -> str:
    m, data = article_block(text)
    if not m or data.get("dateModified"):
        return text
    day = visible_date(text)
    if not day:
        return text
    data["dateModified"] = day
    # "</" must stay escaped inside a script block (same rule as cross_unit_quarantine.py).
    block = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return text[:m.start(2)] + block + text[m.end(2):]


def problems(text: str) -> list[str]:
    m, data = article_block(text)
    if not m:
        return []
    out = []
    day = visible_date(text)
    modified = data.get("dateModified")
    if day and not modified:
        out.append(f"visible date {day} but no dateModified")
    if day and modified and str(modified)[:10] != day:
        out.append(f"dateModified {modified} differs from the visible date {day}")
    published = data.get("datePublished")
    if published and modified and str(published)[:10] > str(modified)[:10]:
        out.append(f"datePublished {published} is after dateModified {modified}")
    return out


def main(argv: list[str]) -> int:
    check = "--check" in argv
    if not (SITE / "blog").is_dir():
        raise SystemExit("[guide-dates] _site/blog missing; run the build first")
    bad, changed, dated = [], 0, 0
    for path in sorted((SITE / "blog").glob("*.html")):
        text = path.read_text(encoding="utf-8")
        if not check:
            new = stamp(text)
            if new != text:
                path.write_text(new, encoding="utf-8")
                changed += 1
                text = new
        bad += [f"{path.name}: {p}" for p in problems(text)]
        _m, data = article_block(text)
        dated += bool(data and data.get("dateModified"))
    if bad:
        print("[guide-dates] FAIL — " + "; ".join(bad))
        return 1
    print(f"[guide-dates] PASS — {changed} guide(s) stamped; {dated} Article block(s) carry dateModified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
