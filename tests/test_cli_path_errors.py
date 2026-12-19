"""Command-line path errors should be reported without a traceback."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"


class CliPathErrorTests(unittest.TestCase):
    def run_tool(self, *args):
        return subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, timeout=120)

    def assert_clean_failure(self, result, message):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn(message, result.stderr)

    def test_pack_output_under_a_file_is_reported(self):
        with tempfile.TemporaryDirectory() as root:
            blocker = Path(root) / "not-a-directory"
            blocker.write_text("file")
            target = blocker / "pack.zip"
            for tool, flag, label in (
                ("shaders.py", "--pack", "shader pack"),
                ("geometry.py", None, "relief pack"),
                ("demo_pack.py", None, "demo pack"),
            ):
                with self.subTest(tool=tool):
                    args = [str(TOOLS / tool)] + ([flag] if flag else []) + [str(target)]
                    self.assert_clean_failure(self.run_tool(*args), f"Cannot write {label} {target}")
            self.assertEqual(blocker.read_text(), "file")

    def test_pack_output_that_is_a_directory_is_reported(self):
        with tempfile.TemporaryDirectory() as root:
            self.assert_clean_failure(
                self.run_tool(str(TOOLS / "geometry.py"), root), f"Cannot write relief pack {root}")

    def test_release_check_reports_missing_distribution(self):
        with tempfile.TemporaryDirectory() as root:
            missing = Path(root) / "missing"
            self.assert_clean_failure(
                self.run_tool(str(TOOLS / "release_check.py"), str(missing)),
                f"Cannot check release distribution {missing}")

    def test_release_check_reports_incomplete_distribution(self):
        sys.path.insert(0, str(TOOLS))
        from shaders import package as shader_pack
        with tempfile.TemporaryDirectory() as root:
            shader_pack(Path(root) / "Worldlight-Shader.zip")
            self.assert_clean_failure(
                self.run_tool(str(TOOLS / "release_check.py"), root),
                "Worldlight-Demo.zip: No such file or directory")

    def test_valid_pack_output_still_writes_archives(self):
        with tempfile.TemporaryDirectory() as root:
            for tool, name in (("geometry.py", "relief.zip"), ("demo_pack.py", "demo.zip")):
                target = Path(root) / "nested" / name
                result = self.run_tool(str(TOOLS / tool), str(target))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(target.is_file())


if __name__ == "__main__":
    unittest.main()
