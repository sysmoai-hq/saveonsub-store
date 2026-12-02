"""Checkout, receipt and tracking pages escape every value read from browser storage."""
import shutil
import subprocess
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "node is required for the stored-values VM test")
class StoredValuesEscapedTest(unittest.TestCase):
    def test_six_order_pages_escape_stored_values(self):
        r = subprocess.run([NODE, str(HERE / "stored_values_escape_vm.cjs")],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
