"""Nearest-rank frame latency percentiles must have defined support."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from evidence import InvalidEvidence, nearest_rank, mean_patch_luma

class EvidencePercentileTests(unittest.TestCase):
    def test_observed_frame_ranks(self):
        data = [12, 4, 8, 20]
        self.assertEqual(nearest_rank(data, 1), 4)
        self.assertEqual(nearest_rank(data, 50), 8)
        self.assertEqual(nearest_rank(data, 95), 20)
        self.assertEqual(data, [12, 4, 8, 20])

    def test_reject_undefined_percentiles_and_invalid_samples(self):
        for data, percentile in (([1, 3], 0), ([1, 3], 101), ([], 50),
                                 ([1, float("nan")], 95), ([1, float("inf")], 50)):
            with self.subTest(data=data, percentile=percentile):
                with self.assertRaises(InvalidEvidence):
                    nearest_rank(data, percentile)


class EvidencePatchTests(unittest.TestCase):
    def test_normalized_bounds_are_checked_before_pixel_rounding(self):
        # 2x1 RGB, filter zero, white and black. No file or external data needed.
        raw = bytes([0, 255,255,255, 0,0,0])
        self.assertAlmostEqual(mean_patch_luma(raw, 2, 1, 3, (0,0,1,1)), 127.5)
        for region in [(-.1,0,1,1), (0,0,1.1,1), (0,0,float("nan"),1),
                       (0,0,1), (0,0,1,True)]:
            with self.subTest(region=region), self.assertRaises(InvalidEvidence):
                mean_patch_luma(raw, 2, 1, 3, region)
        for bad in [raw[:-1], bytes([5])+raw[1:]]:
            with self.assertRaises(InvalidEvidence):
                mean_patch_luma(bad, 2, 1, 3, (0,0,1,1))
