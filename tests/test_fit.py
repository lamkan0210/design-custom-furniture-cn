"""Exercise the same CLI used by the skill, with both a path and standard input."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_fit.py"
EXAMPLE = ROOT / "examples" / "desk.json"


class CheckFit(unittest.TestCase):
    def setUp(self):
        self.model = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def check_model(self, expected):
        p = subprocess.run([sys.executable, str(SCRIPT), "-"], input=json.dumps(self.model),
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, expected, p.stderr)
        if expected == 2:
            self.assertIn("Check input", p.stderr)
            return
        return json.loads(p.stdout)

    def test_example(self):
        out = subprocess.check_output([sys.executable, str(SCRIPT), str(EXAMPLE)], text=True)
        self.assertEqual([r["margin_mm"] for r in json.loads(out)], [5, 5, 35])

    def test_pad_too_close(self):
        self.model["boxes"]["pad"][0] = 495
        first = self.check_model(1)[0]
        self.assertEqual((first["result"], first["margin_mm"]), ("review", -5))

    def test_arm_at_limit(self):
        self.model["boxes"]["clear_bay"][5] = 685
        self.assertEqual(self.check_model(0)[1]["margin_mm"], 0)

    def test_reduced_bay(self):
        self.model["boxes"]["clear_bay"][5] = 670
        self.assertEqual(self.check_model(1)[1]["clearance_mm"], -5)

    def test_drawer_overlap(self):
        self.model["boxes"]["drawer_sweep"][3] = 580
        self.assertEqual(self.check_model(1)[2]["clearance_mm"], -25)

    def test_units_and_unknown_box(self):
        self.model["units"] = "cm"
        self.check_model(2)
        self.model["units"] = "mm"
        del self.model["boxes"]["pad"]
        self.check_model(2)


if __name__ == "__main__":
    unittest.main()
