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
            corrupt_entry = archive.testzip()
            if corrupt_entry is not None:
                raise ValueError(f"{jar.name} is corrupt: {corrupt_entry}")
            spec = json.loads(archive.read("fabric.mod.json"))
            if spec["id"] != "worldlight" or spec["environment"] != "client":
                raise ValueError("Incorrect mod identity")
            files = set(archive.namelist())
            entry = spec["entrypoints"]["client"][0].replace(".", "/") + ".class"
            needed = {entry, "dev/worldlight/mixin/CaptureFrame.class", "worldlight.mixins.json",
                      "worldlight/demo/route.csv", "worldlight/demo/world.mcfunction", "LICENSE"}
            if not needed <= files or any(name.startswith(("net/minecraft/", "net/irisshaders/")) for name in files):
                raise ValueError("Incorrect original-code package boundary")
        print("Standalone shader, relief, demo and Fabric JAR layouts verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    main(parser.parse_args().directory)
