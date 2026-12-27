"""Tests for robots_rules.py (keep crawlers out of Cloudflare's /cdn-cgi/)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import robots_rules as rr  # noqa: E402

ROBOTS = ("User-agent: *\nAllow: /\n# AI crawlers welcome\nUser-agent: GPTBot\nAllow: /\n"
          "User-agent: ClaudeBot\nAllow: /\n\nUser-agent: Bingbot\nAllow: /\n\n"
          "Sitemap: https://saveonsub.com/sitemap.xml\n")


class RobotsRules(unittest.TestCase):
    def test_every_group_gets_the_rule(self):
        out = rr.disallow_cdn_cgi(ROBOTS)
        self.assertEqual(out.count(rr.CDN_CGI_RULE), 4)
        self.assertEqual(rr.groups_missing_cdn_cgi(out), [])
        self.assertIn("User-agent: *\nAllow: /\nDisallow: /cdn-cgi/\n", out)

    def test_running_twice_changes_nothing(self):
        once = rr.disallow_cdn_cgi(ROBOTS)
        self.assertEqual(rr.disallow_cdn_cgi(once), once)

    def test_site_stays_crawlable_and_sitemap_line_kept(self):
        out = rr.disallow_cdn_cgi(ROBOTS)
        self.assertEqual(out.count("Allow: /\n"), 4)
        self.assertNotIn("Disallow: /\n", out)
        self.assertIn("Sitemap: https://saveonsub.com/sitemap.xml", out)

    def test_open_groups_are_reported(self):
        self.assertEqual(rr.groups_missing_cdn_cgi(ROBOTS), ["*", "GPTBot", "ClaudeBot", "Bingbot"])
        shared = "User-agent: A\nUser-agent: B\nAllow: /\n"
        self.assertEqual(rr.groups_missing_cdn_cgi(shared), ["A", "B"])
        self.assertEqual(rr.groups_missing_cdn_cgi(rr.disallow_cdn_cgi(shared)), [])


if __name__ == "__main__":
    unittest.main()
