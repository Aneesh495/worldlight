"""Independent numerical fixtures and direct checks of shipped routing and assets."""
import csv
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from geometry import BLOCKS, FACES, bevel_model
from shaders import SHADERS, presets

FIXTURE = ROOT / "src/main/resources/worldlight/demo"


def decode_srgb(channel):
    return channel / 12.92 if channel < 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def encode_srgb(channel):
    return channel * 12.92 if channel < 0.0031308 else 1.055 * channel ** (1 / 2.4) - 0.055


def smoothstep(edge0, edge1, value):
    t = max(0.0, min(1.0, (value - edge0) / (edge1 - edge0)))
    return t * t * (3 - 2 * t)


def occlusion(solid, transparent, receiver, tint):
    if receiver > solid:
        return (0, 0, 0)
    if receiver > transparent:
        return tint
    return (1, 1, 1)


class NumericalContract(unittest.TestCase):
    def test_display_roundtrip_and_linear_mix(self):
        self.assertAlmostEqual(decode_srgb(0.50), 0.2140411405, places=9)
        self.assertAlmostEqual(encode_srgb(0.5), 0.735356983, places=8)
        for byte in range(256):
            sample = byte / 255
            self.assertAlmostEqual(encode_srgb(decode_srgb(sample)), sample, places=10)

    def test_reconstruct_opengl_depth_across_scene(self):
        near, far = 0.05, 192.0
        a = -(far + near) / (far - near)
        b = -(2 * far * near) / (far - near)
        for view_z in (-near, -0.11, -1, -11, -96, -far):
            clip_z = a * view_z + b
            depth = (clip_z / -view_z) * 0.5 + 0.5
            rebuilt_z = -b / (2 * depth - 1 + a)
            self.assertAlmostEqual(rebuilt_z, view_z, places=8)
            self.assertGreaterEqual(depth, -1e-12)
            self.assertLessEqual(depth, 1.0 + 1e-12)

    def test_texel_aligned_translation(self):
        resolution = 1024
        relative_receiver = -0.42
        previous = None
        for camera in (0.001, 0.0012, 0.0031, 0.0033):
            anchor_ndc = -camera
            offset = round(anchor_ndc * resolution / 2) * 2 / resolution - anchor_ndc
            ndc = relative_receiver - camera + offset
            if previous is not None:
                difference = (ndc - previous) * resolution / 2
                self.assertAlmostEqual(difference, round(difference))
            previous = ndc

    def test_zero_direct_light_inside_caves(self):
        for lm_step in range(4):
            self.assertEqual(smoothstep(0.20, 0.94, lm_step / 15), 0)
        self.assertAlmostEqual(smoothstep(0.20, 0.94, 1.0), 1.0)
        self.assertGreater(smoothstep(0.20, 0.94, 0.50), 0.0)
        self.assertLess(smoothstep(0.20, 0.94, 0.50), 0.5)

    def test_shadow_geometry_order(self):
        tint = (0.83, 0.14, 0.18)
        self.assertEqual(occlusion(0.70, 0.35, 0.28, tint), (1, 1, 1))
        self.assertEqual(occlusion(0.70, 0.35, 0.42, tint), tint)
        self.assertEqual(occlusion(0.70, 0.35, 0.92, tint), (0, 0, 0))

    def test_transmission_is_monotonic_energy(self):
        for coefficient in (0.26, 0.12, 0.065):
            ratios = [math.exp(-distance * coefficient) for distance in (0, 1, 3, 10, 28)]
            self.assertEqual(ratios[0], 1)
            self.assertTrue(all(a > b > 0 for a, b in zip(ratios, ratios[1:])))


class PackContract(unittest.TestCase):
    def test_quality_presets_change_real_paths(self):
        profiles = dict(presets())
        self.assertEqual(set(profiles), {"LOW", "CORE", "HIGH"})
        self.assertFalse(profiles["LOW"]["WL_SHADOWS"])
        self.assertFalse(profiles["CORE"]["WL_HISTORY"])
        self.assertTrue(profiles["HIGH"]["WL_HISTORY"])
        self.assertEqual([profiles[p]["WL_REFLECTIONS"] for p in profiles], ["0", "1", "2"])

    def test_separated_attachment_contract(self):
        deferred = (SHADERS / "deferred.fsh").read_text()
        water = (SHADERS / "lib/water.glsl").read_text()
        forward = (SHADERS / "lib/forward.fsh").read_text()
        self.assertIn("RENDERTARGETS: 0,4", deferred)
        self.assertIn("sampler2D colortex4", water)
        self.assertIn("sampler2D depthtex1", water)
        self.assertNotIn("sampler2D colortex0", forward + water)
        self.assertIn("RENDERTARGETS: 0", forward)

    def test_route_binds_the_same_camera_for_light_edit(self):
        with (FIXTURE / "route.csv").open() as stream:
            station = {row["station"]: row for row in csv.DictReader(stream)}
        self.assertEqual(len(station), 12)
        self.assertEqual(station["rain-courtyard"]["rain"], "true")
        self.assertEqual(station["moving-figure"]["action"], "move")
        edit, before = station["edited-light"], station["torch-cave"]
        self.assertEqual(edit["action"], "edit")
        self.assertEqual(tuple(edit[k] for k in ("x", "y", "z", "time", "rain")),
                         tuple(before[k] for k in ("x", "y", "z", "time", "rain")))
        self.assertIn("setblock -40 106 22", (FIXTURE / "world.mcfunction").read_text())

    def test_bevels_extend_beyond_cube_and_inherit_face_culling(self):
        for block in BLOCKS:
            elements = bevel_model(block)["elements"]
            self.assertEqual(len(elements), 31)
            self.assertEqual(elements[0]["from"], [0, 0, 0])
            self.assertEqual(elements[0]["to"], [16, 16, 16])
            for face, (axis, sign) in FACES.items():
                caps = [e for e in elements[1:] if face in e["faces"] and e["faces"][face]["cullface"] == face]
                self.assertEqual(len(caps), 5)
                plane = "to" if sign > 0 else "from"
                self.assertTrue(all(e[plane][axis] * sign > (16 if sign > 0 else 0) for e in caps))
                self.assertEqual(sum("rotation" in e for e in caps), 4)
                self.assertTrue(all(abs(e["rotation"]["angle"]) == 22.5 for e in caps if "rotation" in e))


if __name__ == "__main__":
    unittest.main()
