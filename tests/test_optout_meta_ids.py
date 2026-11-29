"""Opt-out must keep Meta cookie ids out of WhatsApp messages (no network)."""
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "node is required for synthetic browser smoke test")
class OptOutMetaIdsVm(unittest.TestCase):
    def test_attribution_line_honours_opt_out(self):
        p = subprocess.run(
            [NODE, str(ROOT / "tests" / "optout_meta_ids_vm.cjs")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(p.returncode, 0, p.stdout + "\n" + p.stderr)
        self.assertIn("PASS: WhatsApp attribution honours measurement opt-out", p.stdout)


if __name__ == "__main__":
    unittest.main()
