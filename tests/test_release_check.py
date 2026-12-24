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

CAPTURE_CONFIG = json.dumps({"package": "dev.worldlight.mixin", "client": ["CaptureFrame"]})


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
                    "mixins": ["worldlight.mixins.json"],
                    "entrypoints": {"client": ["dev.worldlight.Client"]},
                }))
                archive.writestr("LICENSE", license_fixture)
                for path in (
                    "dev/worldlight/Client.class", "dev/worldlight/mixin/CaptureFrame.class",
                    "worldlight.mixins.json", "worldlight/demo/route.csv",
                    "worldlight/demo/world.mcfunction",
                ):
                    archive.writestr(path, CAPTURE_CONFIG if path == "worldlight.mixins.json" else b"fixture")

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
                            "mixins": ["worldlight.mixins.json"],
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
                            archive.writestr(path, CAPTURE_CONFIG if path == "worldlight.mixins.json" else b"fixture")
                        if include_second:
                            archive.writestr("dev/worldlight/ExtraClient.class", b"fixture")
                    result = subprocess.run(command, cwd=distribution, capture_output=True, text=True, timeout=25)
                    if include_second:
                        self.assertEqual(result.returncode, 0, result.stderr)
                    else:
                        self.assertNotEqual(result.returncode, 0, "accepted a JAR missing its second entrypoint")
                        self.assertIn("dev/worldlight/ExtraClient.class", result.stderr)


    def test_packaged_capture_config_must_be_registered_for_the_client(self):
        with tempfile.TemporaryDirectory() as root:
            distribution = Path(root)
            shader_pack(distribution / "Worldlight-Shader.zip")
            demo_pack(distribution / "Worldlight-Demo.zip")
            relief_pack(distribution / "Worldlight-Relief.zip")
            config = "worldlight.mixins.json"
            command = [sys.executable, str(ROOT / "tools" / "release_check.py"), str(distribution)]
            for registration, valid in (
                ([], False),
                ([{"config": config, "environment": "server"}], False),
                ([{"config": config, "environment": "client"}], True),
            ):
                with self.subTest(registration=registration):
                    with zipfile.ZipFile(distribution / "worldlight-client.jar", "w") as archive:
                        archive.writestr("fabric.mod.json", json.dumps({
                            "id": "worldlight", "environment": "client", "mixins": registration,
                            "entrypoints": {"client": ["dev.worldlight.Client"]},
                        }))
                        for path in ("dev/worldlight/Client.class", "dev/worldlight/mixin/CaptureFrame.class",
                                     config, "worldlight/demo/route.csv", "worldlight/demo/world.mcfunction", "LICENSE"):
                            archive.writestr(path, CAPTURE_CONFIG if path == "worldlight.mixins.json" else b"fixture")
                    result = subprocess.run(command, cwd=distribution, capture_output=True, text=True, timeout=25)
                    if valid:
                        self.assertEqual(result.returncode, 0, result.stderr)
                    else:
                        self.assertNotEqual(result.returncode, 0, "detached capture config accepted")
                        self.assertIn("Capture mixin must be registered for the client", result.stderr)

    def test_registered_config_must_enable_the_capture_class(self):
        with tempfile.TemporaryDirectory() as root:
            distribution = Path(root)
            shader_pack(distribution / "Worldlight-Shader.zip")
            demo_pack(distribution / "Worldlight-Demo.zip")
            relief_pack(distribution / "Worldlight-Relief.zip")
            config = "worldlight.mixins.json"
            command = [sys.executable, str(ROOT / "tools" / "release_check.py"), str(distribution)]
            for client_classes in ([], ["CaptureFrame"]):
                with self.subTest(client_classes=client_classes):
                    with zipfile.ZipFile(distribution / "worldlight-client.jar", "w") as archive:
                        archive.writestr("fabric.mod.json", json.dumps({
                            "id": "worldlight", "environment": "client", "mixins": [config],
                            "entrypoints": {"client": ["dev.worldlight.Client"]},
                        }))
                        archive.writestr(config, json.dumps({
                            "package": "dev.worldlight.mixin", "client": client_classes,
                        }))
                        for path in ("dev/worldlight/Client.class", "dev/worldlight/mixin/CaptureFrame.class",
                                     "worldlight/demo/route.csv", "worldlight/demo/world.mcfunction", "LICENSE"):
                            archive.writestr(path, b"fixture")
                    result = subprocess.run(command, cwd=distribution, capture_output=True, text=True, timeout=25)
                    if client_classes:
                        self.assertEqual(result.returncode, 0, result.stderr)
                    else:
                        self.assertNotEqual(result.returncode, 0, "accepted a disabled capture mixin")
                        self.assertIn("CaptureFrame must be enabled in worldlight.mixins.json", result.stderr)

    def test_malformed_fabric_metadata_names_the_invalid_file(self):
        with tempfile.TemporaryDirectory() as root:
            distribution = Path(root)
            shader_pack(distribution / "Worldlight-Shader.zip")
            demo_pack(distribution / "Worldlight-Demo.zip")
            relief_pack(distribution / "Worldlight-Relief.zip")
            command = [sys.executable, str(ROOT / "tools" / "release_check.py"), str(distribution)]
            for metadata in ("[]", "{}", None):
                with self.subTest(metadata=metadata):
                    with zipfile.ZipFile(distribution / "worldlight-client.jar", "w") as archive:
                        if metadata is not None:
                            archive.writestr("fabric.mod.json", metadata)
                    result = subprocess.run(command, cwd=distribution, capture_output=True,
                                            text=True, timeout=25)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("fabric.mod.json", result.stderr)
                    self.assertIn("Release check failed", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)

    def test_rejects_ambiguous_fabric_metadata_keys(self):
        with tempfile.TemporaryDirectory() as root:
            distribution = Path(root)
            shader_pack(distribution / "Worldlight-Shader.zip")
            demo_pack(distribution / "Worldlight-Demo.zip")
            relief_pack(distribution / "Worldlight-Relief.zip")
            metadata = json.dumps({"id": "worldlight", "environment": "client",
                "mixins": ["worldlight.mixins.json"],
                "entrypoints": {"client": ["dev.worldlight.Client"]}})
            for duplicated, valid in (("", True), ('"id":"not-worldlight",', False)):
                with self.subTest(valid=valid):
                    with zipfile.ZipFile(distribution / "worldlight-client.jar", "w") as archive:
                        archive.writestr("fabric.mod.json", "{" + duplicated + metadata[1:])
                        for name in ("dev/worldlight/Client.class", "dev/worldlight/mixin/CaptureFrame.class",
                                     "worldlight.mixins.json", "worldlight/demo/route.csv",
                                     "worldlight/demo/world.mcfunction", "LICENSE"):
                            archive.writestr(name, CAPTURE_CONFIG if name.endswith("mixins.json") else "fixture")
                    result = subprocess.run([sys.executable, str(ROOT / "tools" / "release_check.py"),
                        str(distribution)], capture_output=True, text=True, timeout=25)
                    self.assertEqual(result.returncode == 0, valid, result.stderr)

    def test_rejects_duplicate_jar_entries(self):
        import warnings
        with tempfile.TemporaryDirectory() as root:
            distribution = Path(root)
            shader_pack(distribution / "Worldlight-Shader.zip")
            demo_pack(distribution / "Worldlight-Demo.zip")
            relief_pack(distribution / "Worldlight-Relief.zip")
            command = [sys.executable, str(ROOT / "tools" / "release_check.py"), str(distribution)]
            jar = distribution / "worldlight-client.jar"
            for duplicate in (False, True):
                with self.subTest(duplicate=duplicate):
                    with zipfile.ZipFile(jar, "w") as archive:
                        archive.writestr("fabric.mod.json", json.dumps({
                            "id": "worldlight", "environment": "client",
                            "mixins": ["worldlight.mixins.json"],
                            "entrypoints": {"client": ["dev.worldlight.Client"]},
                        }))
                        for name in ("dev/worldlight/Client.class", "dev/worldlight/mixin/CaptureFrame.class",
                                     "worldlight.mixins.json", "worldlight/demo/route.csv",
                                     "worldlight/demo/world.mcfunction", "LICENSE"):
                            archive.writestr(name, CAPTURE_CONFIG if name == "worldlight.mixins.json" else b"fixture")
                        if duplicate:
                            with warnings.catch_warnings():
                                warnings.simplefilter("ignore", UserWarning)
                                archive.writestr("dev/worldlight/Client.class", b"other bytes")
                    result = subprocess.run(command, cwd=distribution, capture_output=True, text=True, timeout=25)
                    if duplicate:
                        self.assertEqual(result.returncode, 1, result.stdout)
                        self.assertIn("duplicate JAR entry", result.stderr)
                    else:
                        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_empty_required_jar_entries(self):
        with tempfile.TemporaryDirectory() as root:
            distribution = Path(root)
            shader_pack(distribution / "Worldlight-Shader.zip")
            demo_pack(distribution / "Worldlight-Demo.zip")
            relief_pack(distribution / "Worldlight-Relief.zip")
            jar = distribution / "worldlight-client.jar"
            command = [sys.executable, str(ROOT / "tools" / "release_check.py"), str(distribution)]
            for empty in ("dev/worldlight/Client.class", "worldlight/demo/route.csv", None):
                with self.subTest(empty=empty):
                    with zipfile.ZipFile(jar, "w") as archive:
                        archive.writestr("fabric.mod.json", json.dumps({
                            "id": "worldlight", "environment": "client",
                            "mixins": ["worldlight.mixins.json"],
                            "entrypoints": {"client": ["dev.worldlight.Client"]},
                        }))
                        for name in ("dev/worldlight/Client.class", "dev/worldlight/mixin/CaptureFrame.class",
                                     "worldlight.mixins.json", "worldlight/demo/route.csv",
                                     "worldlight/demo/world.mcfunction", "LICENSE"):
                            content = CAPTURE_CONFIG if name == "worldlight.mixins.json" else b"fixture"
                            archive.writestr(name, b"" if name == empty else content)
                    result = subprocess.run(command, cwd=distribution, capture_output=True,
                                            text=True, timeout=25)
                    self.assertEqual(result.returncode, 1 if empty else 0, result.stderr)
                    if empty:
                        self.assertIn(empty, result.stderr)
