import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "render_diagrams.py"


class DiagramRenderCliTests(unittest.TestCase):
    def test_help_prints_usage_without_rendering(self):
        before = {path: path.read_bytes() for path in (ROOT / "docs" / "diagrams").glob("*.svg")}
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("usage:", result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        after = {path: path.read_bytes() for path in (ROOT / "docs" / "diagrams").glob("*.svg")}
        self.assertEqual(before, after)

    def test_unknown_argument_is_rejected(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--nope"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("unrecognized arguments", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
