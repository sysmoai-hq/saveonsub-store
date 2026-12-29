"""BreadcrumbList JSON-LD is rebuilt from the visible breadcrumb, never the other way round."""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import breadcrumb_schema_sync as bs  # noqa: E402

SITE = ROOT / "_site"
CANON = "https://saveonsub.com/p/chatgpt-plus"
CRUMBS = '<div class="crumbs"><a href="../">Home</a> › <a href="../all">All subscriptions</a> › ChatGPT Plus</div>'
OLD = {
    "@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://saveonsub.com/"},
        {"@type": "ListItem", "position": 2, "name": "All Products", "item": "https://saveonsub.com/all"},
        {"@type": "ListItem", "position": 3, "name": "AI Assistants", "item": "https://saveonsub.com/c/ai-assistants"},
        {"@type": "ListItem", "position": 4, "name": "ChatGPT Plus", "item": CANON},
    ]}


def page(canon: str = CANON, crumbs: str = CRUMBS, ld: str = "", head: str = "") -> str:
    canon_tag = f'<link rel="canonical" href="{canon}">' if canon else ""
    return (f'<!doctype html><html lang="en"><head><title>T</title>{canon_tag}{head}{ld}</head>'
            f'<body><main>{crumbs}<h1>T</h1></main></body></html>')


def ld(obj) -> str:
    return f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'


def lists(t: str) -> list[dict]:
    return bs.current_lists(t)


class VisibleTrail(unittest.TestCase):
    def test_names_and_links(self):
        self.assertEqual(bs.visible_trail(page()), [("Home", "../"), ("All subscriptions", "../all"), ("ChatGPT Plus", None)])

    def test_entities_and_tags_are_flattened(self):
        t = page(crumbs='<div class="crumbs"><a href="/">Home</a> › <b>Agents &amp; Automation</b></div>')
        self.assertEqual(bs.visible_trail(t)[-1], ("Agents & Automation", None))

    def test_no_trail(self):
        self.assertIsNone(bs.visible_trail(page(crumbs="")))


class Items(unittest.TestCase):
    def test_links_resolve_against_the_canonical_url(self):
        items = bs.expected_items(page())
        self.assertEqual([i["item"] for i in items],
                         ["https://saveonsub.com/", "https://saveonsub.com/all", CANON])
        self.assertEqual([i["position"] for i in items], [1, 2, 3])

    def test_bangla_relative_links_resolve_like_a_browser(self):
        t = page("https://saveonsub.com/bn/c/ai-assistants",
                 '<div class="crumbs"><a href="../../bn">হোম</a> › <a href="../all">সাবস্ক্রিপশন</a> › এআই অ্যাসিস্ট্যান্ট</div>')
        self.assertEqual([i["item"] for i in bs.expected_items(t)],
                         ["https://saveonsub.com/bn", "https://saveonsub.com/bn/all",
                          "https://saveonsub.com/bn/c/ai-assistants"])

    def test_html_suffix_and_index_are_dropped(self):
        self.assertEqual(bs.clean_url("https://saveonsub.com/blog/index.html"), "https://saveonsub.com/blog/")
        self.assertEqual(bs.clean_url("https://saveonsub.com/p/x.html?y=1"), "https://saveonsub.com/p/x")

    def test_no_canonical_means_no_items(self):
        self.assertIsNone(bs.expected_items(page(canon="")))


class Sync(unittest.TestCase):
    def test_existing_list_is_rebuilt_from_the_visible_trail(self):
        out = bs.sync(page(ld=ld(OLD)), in_sitemap=True)
        (bl,) = lists(out)
        self.assertEqual([i["name"] for i in bl["itemListElement"]], ["Home", "All subscriptions", "ChatGPT Plus"])
        self.assertNotIn("BreadcrumbList differs from the visible breadcrumb", bs.problems(out, True, SITE))

    def test_list_inside_graph_is_rebuilt_and_neighbours_kept(self):
        graph = {"@context": "https://schema.org", "@graph": [{"@type": "WebPage", "url": CANON}, dict(OLD)]}
        out = bs.sync(page(ld=ld(graph)), in_sitemap=True)
        data = json.loads(re.search(r'ld\+json">(.*?)</script>', out).group(1))
        self.assertEqual(data["@graph"][0], {"@type": "WebPage", "url": CANON})
        self.assertEqual(len(data["@graph"][1]["itemListElement"]), 3)

    def test_other_json_ld_blocks_are_untouched(self):
        other = ld({"@context": "https://schema.org", "@type": "Product", "name": "ChatGPT Plus"})
        out = bs.sync(page(ld=other + ld(OLD)), in_sitemap=True)
        self.assertIn(other, out)

    def test_missing_list_is_added_for_indexable_sitemap_page(self):
        out = bs.sync(page(), in_sitemap=True)
        self.assertEqual(len(lists(out)), 1)
        self.assertIn(bs.MARK, out)

    def test_missing_list_not_added_off_sitemap_or_noindex(self):
        self.assertEqual(bs.sync(page(), in_sitemap=False), page())
        noindex = page(head='<meta name="robots" content="noindex, follow">')
        self.assertEqual(bs.sync(noindex, in_sitemap=True), noindex)

    def test_page_without_trail_is_left_alone(self):
        t = page(crumbs="", ld=ld(OLD))
        self.assertEqual(bs.sync(t, in_sitemap=True), t)

    def test_idempotent(self):
        once = bs.sync(page(ld=ld(OLD)), in_sitemap=True)
        self.assertEqual(bs.sync(once, in_sitemap=True), once)
        added = bs.sync(page(), in_sitemap=True)
        self.assertEqual(bs.sync(added, in_sitemap=True), added)

    def test_visible_markup_is_unchanged(self):
        out = bs.sync(page(ld=ld(OLD)), in_sitemap=True)
        self.assertIn(CRUMBS, out)
        self.assertIn("<h1>T</h1>", out)


class Problems(unittest.TestCase):
    def test_mismatch_is_reported(self):
        self.assertIn("BreadcrumbList differs from the visible breadcrumb",
                      bs.problems(page(ld=ld(OLD)), True, SITE))

    def test_missing_list_on_sitemap_page_is_reported(self):
        self.assertIn("visible breadcrumb but no BreadcrumbList", bs.problems(page(), True, SITE))
        self.assertNotIn("visible breadcrumb but no BreadcrumbList", bs.problems(page(), False, SITE))

    def test_two_lists_are_reported(self):
        self.assertIn("2 BreadcrumbList blocks", bs.problems(page(ld=ld(OLD) + ld(OLD)), True, SITE))


class ParserEdges(unittest.TestCase):
    def test_separator_written_as_entity(self):
        for sep in ("&rsaquo;", "&#8250;", "&#x203a;"):
            t = page(crumbs=f'<div class="crumbs"><a href="../">Home</a> {sep} <a href="../all">All</a> {sep} X</div>')
            self.assertEqual([n for n, _ in bs.visible_trail(t)], ["Home", "All", "X"], sep)

    def test_separator_inside_link_text_does_not_split_the_link(self):
        t = page(crumbs='<div class="crumbs"><a href="../">Home</a> › <a href="../c/a">A › B</a> › X</div>')
        self.assertEqual(bs.visible_trail(t), [("Home", "../"), ("A › B", "../c/a"), ("X", None)])

    def test_unlinked_middle_crumb_is_reported(self):
        t = page(crumbs='<div class="crumbs"><a href="../">Home</a> › Store › X</div>')
        self.assertIn("a breadcrumb before the last has no link", bs.problems(t, True, SITE))

    def test_unparsable_breadcrumb_block_is_reported(self):
        t = page(ld='<script type="application/ld+json">{"@type": "BreadcrumbList",</script>')
        self.assertIn("a JSON-LD block with a BreadcrumbList does not parse", bs.problems(t, True, SITE))


class ScriptSafety(unittest.TestCase):
    def test_name_cannot_close_the_script_element(self):
        crumbs = '<div class="crumbs"><a href="../">Home</a> › Tom &lt;/script&gt;&lt;img src=x onerror=alert(1)&gt;</div>'
        out = bs.sync(page(crumbs=crumbs), in_sitemap=True)
        block = re.search(r'breadcrumb-sync">(.*?)</script>', out, re.S).group(1)
        self.assertNotIn("<", block)
        self.assertEqual(json.loads(block)["itemListElement"][-1]["name"], "Tom </script><img src=x onerror=alert(1)>")
        self.assertEqual(out.count("</script>"), 1)


class TargetCanonical(unittest.TestCase):
    def test_crumb_item_is_the_linked_page_own_canonical(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            site = Path(d)
            (site / "bn").mkdir()
            (site / "bn" / "all.html").write_text('<link rel="canonical" href="https://saveonsub.com/all">', encoding="utf-8")
            t = page("https://saveonsub.com/bn/c/x",
                     '<div class="crumbs"><a href="../../bn">হোম</a> › <a href="../all">সব</a> › X</div>')
            items = bs.expected_items(t, site)
            self.assertEqual(items[1]["item"], "https://saveonsub.com/all")
            self.assertEqual(items[0]["item"], "https://saveonsub.com/bn")  # no file: the link itself


@unittest.skipUnless((SITE / "index.html").exists(), "built _site not present")
class StagedSite(unittest.TestCase):
    def test_every_staged_page_matches_its_visible_trail(self):
        listed = bs.sitemap_urls(SITE)
        bad = []
        for path in bs.pages(SITE):
            t = path.read_text(encoding="utf-8", errors="replace")
            bad += [f"{path.name}: {p}" for p in bs.problems(t, (bs.canonical(t) or "") in listed, SITE)]
        self.assertEqual(bad, [])

    def test_product_page_has_three_levels(self):
        t = (SITE / "p" / "chatgpt-plus.html").read_text(encoding="utf-8")
        (bl,) = lists(t)
        self.assertEqual(len(bl["itemListElement"]), 3)


if __name__ == "__main__":
    unittest.main()
