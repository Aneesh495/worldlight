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

class FractionalPatchTests(unittest.TestCase):
    def test_subpixel_boundary_area_and_unchanged_legacy(self):
        from evidence import fractional_patch_luma
        raw = bytes([0,255,255,255,0,0,0])
        boundary = (.375,0,.625,1)
        self.assertEqual(mean_patch_luma(raw,2,1,3,boundary),255)
        actual = fractional_patch_luma(raw,2,1,3,boundary)
        self.assertAlmostEqual(actual["mean_luma"],127.5)
        self.assertAlmostEqual(actual["coverage_pixels"],.5)
        self.assertEqual(actual["touched_pixels"],2)
        tiny = fractional_patch_luma(raw,2,1,3,(.1,0,.2,1))
        self.assertAlmostEqual(tiny["mean_luma"],255)
        self.assertAlmostEqual(tiny["coverage_pixels"],.2)
        with self.assertRaises(InvalidEvidence):
            mean_patch_luma(raw,2,1,3,(.1,0,.2,1))
        for region in [(0,0,0,1),(.8,0,.2,1),(0,0,float("nan"),1)]:
            with self.assertRaises(InvalidEvidence):
                fractional_patch_luma(raw,2,1,3,region)

    def test_exact_rational_overlap_oracle(self):
        from fractions import Fraction as F
        from evidence import fractional_patch_luma
        import random
        rng=random.Random(1335)
        w,h=4,3
        values=[[10,40,80,120],[30,60,100,140],[50,90,160,240]]
        # Encode rows with alternating Sub and Up. Oracle uses decoded planes.
        raw=bytearray()
        previous=[0]*(w*3)
        for y,row in enumerate(values):
            pixels=[v for v in row for _ in range(3)]
            mode=1 if y%2==0 else 2
            raw.append(mode)
            for i,v in enumerate(pixels):
                predictor=(pixels[i-3] if i>=3 else 0) if mode==1 else previous[i]
                raw.append((v-predictor)%256)
            previous=pixels
        for _ in range(60):
            l,r=sorted(rng.sample(range(w*8+1),2))
            t,b=sorted(rng.sample(range(h*8+1),2))
            l,r,t,b=(F(x,8) for x in (l,r,t,b))
            area=(r-l)*(b-t)
            weighted=F(0)
            for y in range(h):
                for x in range(w):
                    dx=max(F(0),min(r,x+1)-max(l,x))
                    dy=max(F(0),min(b,y+1)-max(t,y))
                    weighted+=dx*dy*values[y][x]
            got=fractional_patch_luma(raw,w,h,3,(float(l/w),float(t/h),float(r/w),float(b/h)))
            self.assertAlmostEqual(got["coverage_pixels"],float(area),places=12)
            self.assertAlmostEqual(got["mean_luma"],float(weighted/area),places=11)

    def test_fractional_patch_cli_reads_verified_png(self):
        import json, struct, subprocess, tempfile, zlib
        raw = bytes([0]+list(range(48)))
        def chunk(kind, payload):
            return struct.pack(">I",len(payload))+kind+payload+struct.pack(">I",zlib.crc32(kind+payload))
        png=(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">2I5B",16,1,8,2,0,0,0))
             +chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"capture.png"
            path.write_bytes(png)
            command=[sys.executable,str(Path(__file__).resolve().parents[1]/"tools/evidence.py"),
                     "patch",str(path),"--region",str(.5/16),"0",str(1.5/16),"1"]
            result=subprocess.run(command,capture_output=True,text=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stderr)
            metric=json.loads(result.stdout)["fractional_patch"]
            # Pixels 0 and 1 each contribute one half of a pixel.
            expected=(2126*1.5+7152*2.5+722*3.5)/10000
            self.assertAlmostEqual(metric["mean_luma"],expected)
            self.assertEqual(metric["coverage_pixels"],1)
            self.assertEqual(metric["touched_pixels"],2)

class CaptureChunkOrderTests(unittest.TestCase):
    def test_canonical_rgb_chunks_accept_ancillary_and_reject_invalid_order(self):
        import struct
        import tempfile
        import zlib
        from evidence import inspect_png, PNGSIG
        from geometry import chunk
        header = chunk(b"IHDR", struct.pack(">2I5B", 16, 1, 8, 2, 0, 0, 0))
        raster = zlib.compress(bytes([0]) + bytes(range(48)))
        first = chunk(b"IDAT", raster[:len(raster)//2])
        last = chunk(b"IDAT", raster[len(raster)//2:])
        ancillary = chunk(b"tEXt", b"title\\0capture")
        end = chunk(b"IEND", b"")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"capture.png"
            path.write_bytes(PNGSIG + header + ancillary + first + last + end)
            self.assertEqual(inspect_png(path)[0], (16, 1))
            path.write_bytes(PNGSIG + header + first + last + ancillary + end)
            self.assertEqual(inspect_png(path)[0], (16, 1))
            for bad in (
                header + first + ancillary + last + end,
                header + chunk(b"ABCD", b"") + first + last + end,
                header + first + chunk(b"PLTE", b"\\x00\\x00\\x00") + last + end,
            ):
                with self.subTest(case=len(bad)), self.assertRaises(InvalidEvidence):
                    path.write_bytes(PNGSIG + bad)
                    inspect_png(path)
