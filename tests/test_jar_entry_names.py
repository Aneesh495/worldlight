"""Detached JAR validation rejects noncanonical member names."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from demo_pack import pack as demo_pack
from geometry import pack as relief_pack
from shaders import package as shader_pack


class JarNames(unittest.TestCase):
    def test_jar_rejects_ambiguous_or_unsafe_entry_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shader_pack(root / "Worldlight-Shader.zip")
            demo_pack(root / "Worldlight-Demo.zip")
            relief_pack(root / "Worldlight-Relief.zip")
            for extra in ("dev/worldlight/", "../outside", "/absolute", "dev//odd",
                          "dev/./odd", "dev/back\\slash", "C:/drive"):
                with self.subTest(extra=extra):
                    with zipfile.ZipFile(root / "worldlight-client.jar", "w") as archive:
                        archive.writestr("fabric.mod.json", json.dumps({
                            "id": "worldlight", "environment": "client",
                            "mixins": ["worldlight.mixins.json"],
                            "entrypoints": {"client": ["dev.worldlight.Client"]}}))
                        archive.writestr("worldlight.mixins.json", json.dumps({
                            "package": "dev.worldlight.mixin", "client": ["CaptureFrame"]}))
                        for name in ("dev/worldlight/Client.class", "dev/worldlight/mixin/CaptureFrame.class",
                                     "worldlight/demo/route.csv", "worldlight/demo/world.mcfunction", "LICENSE"):
                            archive.writestr(name, b"fixture")
                        archive.writestr(extra, b"" if extra.endswith("/") else b"extra")
                    p = subprocess.run([sys.executable, str(ROOT / "tools/release_check.py"), str(root)],
                                       capture_output=True, text=True, timeout=25)
                    if extra.endswith("/"):
                        self.assertEqual(p.returncode, 0, p.stderr)
                    else:
                        self.assertNotEqual(p.returncode, 0, "accepted " + extra)
                        self.assertIn("Invalid JAR entry", p.stderr)
