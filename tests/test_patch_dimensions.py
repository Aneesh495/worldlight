import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from evidence import InvalidEvidence, fractional_patch_luma, mean_patch_luma


class PatchDimensions(unittest.TestCase):
    def test_shape_is_integral_not_boolean_or_fractional(self):
        raw = bytes([0, 20, 20, 20])
        for width, height, channels in ((True, 1, 3), (1.0, 1, 3), (1, 1.0, 3), (1, 1, 3.0)):
            for method in (mean_patch_luma, fractional_patch_luma):
                with self.subTest(width=width, height=height, channels=channels), self.assertRaisesRegex(InvalidEvidence, "image shape"):
                    method(raw, width, height, channels, [0, 0, 1, 1])
        self.assertEqual(mean_patch_luma(raw, 1, 1, 3, [0, 0, 1, 1]), 20)
        self.assertEqual(fractional_patch_luma(raw, 1, 1, 3, (0, 0, 1, 1))["mean_luma"], 20)

    def test_missing_patch_region_has_typed_diagnostic(self):
        with self.assertRaisesRegex(InvalidEvidence, "normalized patch bounds"):
            mean_patch_luma(bytes([0, 0, 0, 0]), 1, 1, 3, None)
