#!/usr/bin/env python3
"""Verify installation layouts and source-authored artifacts outside their checkout."""
import argparse
import json
import shutil
import tempfile
import zipfile
from pathlib import Path

from demo_pack import pack as demo_pack
from geometry import pack as relief_pack
from shaders import package as shader_pack


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def main(distribution):
    with tempfile.TemporaryDirectory(prefix="worldlight-release-check-") as directory:
        target = Path(directory)
        for filename, generate in (("Worldlight-Shader.zip", shader_pack), ("Worldlight-Demo.zip", demo_pack),
                                   ("Worldlight-Relief.zip", relief_pack)):
            shipped = distribution / filename
            copy = target / filename
            shutil.copyfile(shipped, copy)
            scratch = target / "rebuilt.zip"
            generate(scratch)
            if copy.read_bytes() != scratch.read_bytes():
                raise ValueError(f"{filename} does not match the trusted source")
            with zipfile.ZipFile(copy) as archive:
                if archive.testzip() is not None:
                    raise ValueError(f"{filename} is corrupt")
        jar = target / "worldlight-client.jar"
        shutil.copyfile(distribution / jar.name, jar)
        with zipfile.ZipFile(jar) as archive:
            seen = set()
            for name in archive.namelist():
                # JAR names are slash-separated relative paths. Check the
                # exact spelling rather than normalizing ambiguous members.
                parts = name.removesuffix("/").split("/")
                if ("\\" in name or any(part in ("", ".", "..") or ":" in part
                                        for part in parts)):
                    raise ValueError(f"Invalid JAR entry: {name}")
                if name in seen:
                    raise ValueError(f"duplicate JAR entry: {name}")
                seen.add(name)
            corrupt_entry = archive.testzip()
            if corrupt_entry is not None:
                raise ValueError(f"{jar.name} is corrupt: {corrupt_entry}")
            try:
                spec = json.loads(archive.read("fabric.mod.json"), object_pairs_hook=unique_fields)
            except (KeyError, ValueError) as error:
                raise ValueError("Missing or unreadable fabric.mod.json") from error
            if not isinstance(spec, dict) or spec.get("id") != "worldlight" or spec.get("environment") != "client":
                raise ValueError("Incorrect mod identity in fabric.mod.json")
            mixin_config = "worldlight.mixins.json"
            mixins = spec.get("mixins")
            if not isinstance(mixins, list) or not any(
                item == mixin_config or (
                    isinstance(item, dict) and item.get("config") == mixin_config
                    and item.get("environment", "*") in ("*", "client")
                )
                for item in mixins
            ):
                raise ValueError("Capture mixin must be registered for the client in fabric.mod.json")
            files = set(archive.namelist())
            entrypoints = spec.get("entrypoints", {})
            client_entries = entrypoints.get("client") if isinstance(entrypoints, dict) else None
            if not isinstance(client_entries, list) or not client_entries:
                raise ValueError("Fabric client entrypoints must be a nonempty list")
            needed = {"dev/worldlight/mixin/CaptureFrame.class", mixin_config,
                      "worldlight/demo/route.csv", "worldlight/demo/world.mcfunction", "LICENSE"}
            for entry in client_entries:
                if isinstance(entry, dict):
                    if entry.get("adapter", "default") != "default":
                        raise ValueError("Worldlight uses only the default Fabric language adapter")
                    entry = entry.get("value")
                if not isinstance(entry, str) or not entry.split("::", 1)[0]:
                    raise ValueError("Invalid Fabric client entrypoint")
                needed.add(entry.split("::", 1)[0].replace(".", "/") + ".class")
            missing = sorted(needed - files)
            if missing:
                raise ValueError(f"Missing Worldlight JAR entries: {', '.join(missing)}")
            empty = sorted(name for name in needed if archive.getinfo(name).file_size == 0)
            if empty:
                raise ValueError(f"Empty Worldlight JAR entries: {', '.join(empty)}")
            capture = json.loads(archive.read(mixin_config), object_pairs_hook=unique_fields)
            if not isinstance(capture, dict) or capture.get("package") != "dev.worldlight.mixin" or not any(
                isinstance(capture.get(section), list) and "CaptureFrame" in capture[section]
                for section in ("mixins", "client")
            ):
                raise ValueError("CaptureFrame must be enabled in worldlight.mixins.json")
            if any(name.startswith(("net/minecraft/", "net/irisshaders/")) for name in files):
                raise ValueError("Incorrect original-code package boundary")
        print("Standalone shader, relief, demo and Fabric JAR layouts verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    try:
        main(directory)
    except OSError as error:
        name = error.filename or directory
        raise SystemExit(f"Cannot check release distribution {directory}: {name}: {error.strerror or error}")
    except (ValueError, zipfile.BadZipFile) as error:
        raise SystemExit(f"Release check failed for {directory}: {error}")
