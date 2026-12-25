"""Nearest-rank frame latency percentiles must have defined support."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from evidence import InvalidEvidence, nearest_rank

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
