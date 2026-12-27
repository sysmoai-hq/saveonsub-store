"""robots.txt rules shared by the build.

Cloudflare rewrites every visible email address into a link to
/cdn-cgi/l/email-protection. That endpoint answers crawlers with 404, so site
audits count every page that shows an email as "links to a broken page".
Cloudflare's own guidance is to keep crawlers out of /cdn-cgi/, which holds no
content of ours. Each crawler obeys only its most specific group, so the rule
goes into every group, not just `User-agent: *`.
"""
from __future__ import annotations

import re

CDN_CGI_RULE = "Disallow: /cdn-cgi/"


def disallow_cdn_cgi(text: str) -> str:
    """Add the /cdn-cgi/ rule after each `Allow: /` line; safe to run twice."""
    text = re.sub(rf"(?m)^{re.escape(CDN_CGI_RULE)}[ \t]*\n?", "", text)
    return re.sub(r"(?m)^(Allow:[ \t]*/)[ \t]*$", rf"\1\n{CDN_CGI_RULE}", text)


def groups_missing_cdn_cgi(text: str) -> list[str]:
    """User-agent groups that still let a crawler into /cdn-cgi/."""
    missing: list[str] = []
    agents: list[str] = []
    rules: list[str] = []

    def close() -> None:
        if agents and CDN_CGI_RULE not in rules:
            missing.extend(agents)

    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.lower().startswith("user-agent:"):
            if rules:
                close()
                agents, rules = [], []
            agents.append(line.split(":", 1)[1].strip())
        elif agents:
            rules.append(line)
    close()
    return missing
