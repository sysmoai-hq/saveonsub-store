"""v2 preview: locale dictionaries are complete, the pseudo-locale builds, and English and Bangla pages are twins."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "v2"))
sys.dont_write_bytecode = True
from lib import carry, render, testkit  # noqa: E402

PLACEHOLDER = re.compile(r"\{\{?[A-Za-z_]+\}?\}")
BENGALI = re.compile(r"[ঀ-৿]")
LATIN_OK = {"wa.hello", "home.search_ph", "guide.author_role"}  # keys whose Bangla value may legitimately contain no Bengali letter


def flat(node: dict, prefix: str = "") -> dict:
    out = {}
    for k, v in node.items():
        if k == "_meta":
            continue
        out.update(flat(v, f"{prefix}{k}.") if isinstance(v, dict) else {prefix + k: v})
    return out


class V2Languages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = testkit.pages()
        cls.locales = render.load_locales()

    def test_every_locale_has_every_key_and_the_same_placeholders(self):
        en = flat(self.locales["en"])
        self.assertGreater(len(en), 100)
        for code, data in self.locales.items():
            other = flat(data)
            self.assertEqual(set(other), set(en), f"{code}: key set differs from en")
            for key, value in en.items():
                self.assertEqual(sorted(PLACEHOLDER.findall(value)), sorted(PLACEHOLDER.findall(other[key])), f"{code}:{key} placeholders differ")

    def test_bangla_dictionary_is_actually_bangla(self):
        for key, value in flat(self.locales["bn"]).items():
            if key not in LATIN_OK:
                self.assertRegex(value, BENGALI, f"bn:{key} has no Bengali text: {value!r}")

    def test_no_interface_string_is_typed_in_templates_or_builders(self):
        for path in (ROOT / "v2" / "ops" / "templates").glob("*.html"):
            body = re.sub(r"\{\{[^}]+\}\}", "", path.read_text(encoding="utf-8"))
            body = re.sub(r"<template\b.*?</template>", "", body, flags=re.S)
            words = re.findall(r">([^<>{}]*[A-Za-zঀ-৿]{3,}[^<>{}]*)<", body)
            self.assertEqual([w.strip() for w in words if w.strip() and w.strip() not in ("S",)], [], f"{path.name}: text outside the dictionaries")

    def test_pseudo_locale_pages_are_built_and_stretched(self):
        for rel in ("xa/index.html", "xa/p/chatgpt-plus.html", "xa/c/ai-assistants.html", "xa/search.html", "xa/v2-styleguide.html"):
            self.assertIn(rel, self.pages)
            self.assertIn("[", testkit.text(self.pages[rel]))
        en = flat(self.locales["en"])
        xa = flat(self.locales["en-XA"])
        self.assertTrue(all(len(xa[k]) > len(v) for k, v in en.items()))

    def test_each_governed_twin_exists_and_the_language_switch_points_to_it(self):
        checked = 0
        for rel, page in self.pages.items():
            if rel.startswith("xa/") or testkit.meta(page, "v2-template") in ("search", "notfound", "styleguide"):
                continue
            facts = carry.head_facts(testkit.governed(rel))
            lang = facts["lang"][:2]
            twin = facts["hreflang"].get("bn-bd" if lang == "en" else "en-bd", "").replace("https://saveonsub.com", "")
            switch = re.search(r'<a class="hdr__lang" href="([^"]+)" lang="([^"]+)"', page)
            self.assertIsNotNone(switch, rel)
            self.assertEqual(switch.group(2), "bn" if lang == "en" else "en", rel)
            if twin and twin != facts["canonical"].replace("https://saveonsub.com", ""):
                twin_rel = "index.html" if twin == "/" else twin.strip("/") + ".html"
                if (testkit.SITE / twin_rel).is_file() and twin_rel in self.pages:
                    self.assertEqual(switch.group(1), twin, f"{rel}: language switch does not go to the twin page")
                    checked += 1
        self.assertGreaterEqual(checked, 150)

    def test_english_and_bangla_product_pages_have_the_same_plans(self):
        for rel, page in self.pages.items():
            if rel.startswith("p/"):
                self.assertEqual(re.findall(r'data-plan="([^"]+)"', page), re.findall(r'data-plan="([^"]+)"', self.pages["bn/" + rel]), rel)

    def test_a_third_language_is_one_file(self):
        """Adding i18n/<code>.json is enough for the loader to register a locale (no code change)."""
        sample = dict(self.locales["en"], _meta=dict(self.locales["en"]["_meta"], code="zz", lang="zz", prefix="/zz", name="ZZ"))
        path = ROOT / "v2" / "ops" / "i18n" / "zz.json"
        try:
            path.write_text(json.dumps(sample, ensure_ascii=False), encoding="utf-8")
            self.assertIn("zz", render.load_locales())
        finally:
            path.unlink()


if __name__ == "__main__":
    unittest.main()
