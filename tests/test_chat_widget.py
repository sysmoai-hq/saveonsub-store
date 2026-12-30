"""Website AI chat: off means absent, on is fail-closed, replies cannot inject links or HTML."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import chat_widget as cw  # noqa: E402

JS = ROOT / cw.ASSET
ON = {"enabled": True, "api_base": "https://chat.example.com", "approved_by": "CEO", "approved_on": "2026-12-16"}
OFF = {"enabled": False, "api_base": ""}
PAGE = '<html><body><p>{}</p><script src="/assets/app.js"></script></body></html>'


class ChatWidget(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.site = Path(tmp.name)
        for rel, body in {"index.html": "x", "checkout.html": "x", "bn/order.html": "x", "p/a.html": "x",
                          "contact.html": "People answer", "bn/contact.html": "x",
                          "privacy.html": "Our AI assistant", "bn/privacy.html": "AI সহকারী"}.items():
            f = self.site / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(PAGE.format(body), encoding="utf-8")
        (self.site / "assets").mkdir()
        (self.site / cw.ASSET).write_bytes(JS.read_bytes())
        (self.site / "_headers").write_text((ROOT / "_headers").read_text(encoding="utf-8"), encoding="utf-8")

    def read(self, rel):
        return (self.site / rel).read_text(encoding="utf-8")

    def test_committed_switch_is_off(self):
        self.assertIs(json.loads(cw.SWITCH.read_text(encoding="utf-8"))["enabled"], False)

    def test_off_publishes_nothing(self):
        before = {p: p.read_bytes() for p in self.site.rglob("*") if p.is_file() and p.name != "chat-widget.js"}
        cw.apply(OFF, self.site)
        self.assertEqual(before, {p: p.read_bytes() for p in self.site.rglob("*") if p.is_file()})
        self.assertEqual(cw.check(OFF, self.site), [])

    def test_off_check_catches_a_leaked_tag(self):
        cw.apply(ON, self.site)
        self.assertGreaterEqual(len(cw.check(OFF, self.site)), 2)

    def test_on_adds_one_tag_and_is_repeatable(self):
        cw.apply(ON, self.site)
        cw.apply(ON, self.site)
        self.assertEqual(cw.check(ON, self.site), [])
        self.assertEqual(self.read("p/a.html").count("chat-widget"), 1)
        self.assertNotIn("chat-widget", self.read("checkout.html"))
        self.assertNotIn("chat-widget", self.read("bn/order.html"))
        self.assertEqual(self.read("_headers").count("https://chat.example.com"), 1)

    def test_on_needs_approval_and_a_clean_origin(self):
        self.assertEqual(cw.switch_errors(ON), [])
        for bad in ({"api_base": ""}, {"api_base": "http://chat.example.com"}, {"api_base": "https://a.com/x"},
                    {"api_base": "https://a.com;script-src *"}, {"approved_by": ""}, {"approved_on": "soon"}):
            self.assertTrue(cw.switch_errors({**ON, **bad}), bad)

    def test_on_needs_honest_pages(self):
        self.assertEqual(cw.copy_errors(self.site), [])
        (self.site / "contact.html").write_text("No bots, no ticket maze.", encoding="utf-8")
        (self.site / "privacy.html").write_text('<a href="c/ai-assistants">AI Assistants</a>', encoding="utf-8")
        self.assertEqual(len(cw.copy_errors(self.site)), 2)

    def test_script_is_small_and_never_writes_html(self):
        src = JS.read_text(encoding="utf-8")
        self.assertLess(len(src.encode("utf-8")), 20_000)
        for banned in ("innerHTML", "insertAdjacentHTML", "document.write", "eval(", "document.cookie"):
            self.assertNotIn(banned, src)

    def test_script_follows_the_agreed_api(self):
        src = JS.read_text(encoding="utf-8")
        for needed in ("/web/v1/", "call('chat'", "call('erase'", "d.replies", "d.handoff", "'saveonsub'"):
            self.assertIn(needed, src)
        for gone in ("consent", "localStorage", "d.reply.", "handover:"):
            self.assertNotIn(gone, src)

    def test_links_and_secret_guard(self):
        probe = r"""
const w = require(process.argv[1]), wa = '8801305869242';
const ok = ['https://saveonsub.com/bn/refund', '/p/chatgpt-plus', 'https://wa.me/8801305869242?text=hi'];
const bad = ['javascript:alert(1)', 'http://saveonsub.com/', 'https://saveonsub.com.evil.com/', 'https://evil.com',
  'https://wa.me/8801000000000', 'https://wa.me/8801305869242/x', 'https://user@saveonsub.com/', '//evil.com/x', 'data:text/html,x'];
const secret = ['OTP 482913', 'amar pin: 12345', 'password Abc#2291', 'পাসওয়ার্ড Rim#2291', '482913 is my OTP', 'ওটিপি ৪৮২৯১৩'];
const plain = ['ChatGPT Plus 3390 taka?', 'TrxID DIK80PG0SO', 'OTP ashe na keno?', 'I forgot my password', 'SOS-261216-4821 kothay?', 'shipping 12345'];
const p = w.parts('দেখুন https://saveonsub.com/bn/refund। https://evil.com/x', wa);
console.log(JSON.stringify({
  ok: ok.filter(u => !w.safeUrl(u, wa)), bad: bad.filter(u => w.safeUrl(u, wa)),
  secret: secret.filter(t => !w.looksSecret(t)), plain: plain.filter(t => w.looksSecret(t)),
  links: p.filter(x => x.href).map(x => x.href), text: p.map(x => x.t).join('') }));
"""
        out = subprocess.run(["node", "-e", probe, str(JS)], capture_output=True, encoding="utf-8", check=True).stdout
        self.assertEqual(json.loads(out), {
            "ok": [], "bad": [], "secret": [], "plain": [], "links": ["https://saveonsub.com/bn/refund"],
            "text": "দেখুন https://saveonsub.com/bn/refund। https://evil.com/x"})


if __name__ == "__main__":
    unittest.main()
