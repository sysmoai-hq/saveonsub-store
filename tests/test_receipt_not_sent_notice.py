"""The saved-request page must say the request is not sent until WhatsApp Send is pressed.

Why: checkout opens WhatsApp in a new tab and moves this tab to the request
page. If the new tab is blocked or the buyer does not press Send, the page
headline alone ("saved") reads as if the order had reached the store.
Synthetic assertions only: no real orders, payments or secrets.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    "order.html": ("has not reached us yet", "press Send"),
    "bn/order.html": ("এখনো আমাদের কাছে পৌঁছায়নি", "Send চাপলে"),
}


def roots():
    out = [ROOT]
    if (ROOT / "_site" / "order.html").is_file():
        out.append(ROOT / "_site")
    return out


class ReceiptNotSentNotice(unittest.TestCase):
    def test_notice_is_inside_the_receipt_and_above_the_whatsapp_button(self):
        for root in roots():
            for rel, phrases in PAGES.items():
                with self.subTest(root=root.name, page=rel):
                    text = (root / rel).read_text(encoding="utf-8")
                    main = text.split("<main", 1)[1].split("</main>", 1)[0]
                    self.assertEqual(main.count("data-receipt-not-sent"), 1)
                    for phrase in phrases:
                        self.assertIn(phrase, main)
                    notice, button = main.find("data-receipt-not-sent"), main.find('id="waBtn"')
                    receipt, empty = main.find('id="receipt"'), main.find('id="empty"')
                    self.assertTrue(receipt < notice < button < empty, (root, rel))

    def test_notice_makes_no_payment_or_timing_promise(self):
        for root in roots():
            for rel in PAGES:
                text = (root / rel).read_text(encoding="utf-8")
                block = text.split("data-receipt-not-sent", 1)[1].split("</p>", 1)[0]
                self.assertNotRegex(block, r"\d|paid|verified|minute|hour|মিনিট|ঘণ্টা")


if __name__ == "__main__":
    unittest.main()
