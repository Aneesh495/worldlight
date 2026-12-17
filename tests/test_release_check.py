"""Check the same detached distribution validation used before release."""
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from demo_pack import pack as demo_pack
from geometry import pack as relief_pack
from shaders import package as shader_pack


class ReleaseCheck(unittest.TestCase):
    def test_detects_a_damaged_jar_entry_not_read_for_metadata(self):
        with tempfile.TemporaryDirectory() as root:
            distribution = Path(root)
            shader_pack(distribution / "Worldlight-Shader.zip")
            demo_pack(distribution / "Worldlight-Demo.zip")
            relief_pack(distribution / "Worldlight-Relief.zip")
            jar = distribution / "worldlight-client.jar"
            license_fixture = b"Unique stored release fixture bytes."
            with zipfile.ZipFile(jar, "w", compression=zipfile.ZIP_STORED) as archive:
                archive.writestr("fabric.mod.json", json.dumps({
                    "id": "worldlight", "environment": "client",
                    "entrypoints": {"client": ["dev.worldlight.Client"]},
                }))
                archive.writestr("LICENSE", license_fixture)
                for path in (
                    "dev/worldlight/Client.class", "dev/worldlight/mixin/CaptureFrame.class",
                    "worldlight.mixins.json", "worldlight/demo/route.csv",
                    "worldlight/demo/world.mcfunction",
                ):
                    archive.writestr(path, b"fixture")

            command = [sys.executable, str(ROOT / "tools" / "release_check.py"), str(distribution)]
            clean = subprocess.run(command, cwd=distribution, capture_output=True, text=True, timeout=25)
            self.assertEqual(clean.returncode, 0, clean.stderr)
            stored = bytearray(jar.read_bytes())
            stored[stored.index(license_fixture)] ^= 1
            jar.write_bytes(stored)

            damaged = subprocess.run(command, cwd=distribution, capture_output=True, text=True, timeout=25)
            self.assertNotEqual(damaged.returncode, 0, "accepted a JAR with a broken entry checksum")
            self.assertIn("worldlight-client.jar is corrupt: LICENSE", damaged.stderr)

    def test_checks_every_declared_fabric_client_entrypoint(self):
        with tempfile.TemporaryDirectory() as root:
            distribution = Path(root)
            shader_pack(distribution / "Worldlight-Shader.zip")
            demo_pack(distribution / "Worldlight-Demo.zip")
            relief_pack(distribution / "Worldlight-Relief.zip")
            jar = distribution / "worldlight-client.jar"
            command = [sys.executable, str(ROOT / "tools" / "release_check.py"), str(distribution)]

            for include_second in (False, True):
                with self.subTest(include_second=include_second):
                    with zipfile.ZipFile(jar, "w") as archive:
                        archive.writestr("fabric.mod.json", json.dumps({
                            "id": "worldlight", "environment": "client",
                            "entrypoints": {"client": [
                                "dev.worldlight.Client",
                                {"adapter": "default", "value": "dev.worldlight.ExtraClient"},
                            ]},
                        }))
                        for path in (
                            "dev/worldlight/Client.class", "dev/worldlight/mixin/CaptureFrame.class",
                            "worldlight.mixins.json", "worldlight/demo/route.csv",
                            "worldlight/demo/world.mcfunction", "LICENSE",
                        ):
                            archive.writestr(path, b"fixture")
                        if include_second:
                            archive.writestr("dev/worldlight/ExtraClient.class", b"fixture")
                    result = subprocess.run(command, cwd=distribution, capture_output=True, text=True, timeout=25)
                    if include_second:
                        self.assertEqual(result.returncode, 0, result.stderr)
                    else:
                        self.assertNotEqual(result.returncode, 0, "accepted a JAR missing its second entrypoint")
                        self.assertIn("dev/worldlight/ExtraClient.class", result.stderr)
