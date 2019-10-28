#!/usr/bin/env python3
"""Stage a new developer profile and enter the normal Minecraft title screen."""
import argparse
import subprocess

from capture import ROOT, presets, package, relief_pack


def main(profile):
    stage = ROOT / "run" / "showcase"
    shaders = stage / "shaderpacks"
    shaders.mkdir(parents=True, exist_ok=True)
    package(shaders / "Worldlight.zip")
    relief_pack(stage / "resourcepacks" / "Worldlight-Relief.zip")
    config = stage / "config"
    config.mkdir(exist_ok=True)
    iris = config / "iris.properties"
    if not iris.exists():
        iris.write_text(f"enableShaders={str(profile != 'baseline').lower()}\nshaderPack=Worldlight.zip\n")
    settings = shaders / "Worldlight.zip.txt"
    if not settings.exists():
        options = dict(presets()).get(profile.upper(), {})
        settings.write_text("".join(f"{k}={str(v).lower()}\n" for k, v in sorted(options.items())))
    options = stage / "options.txt"
    if not options.exists():
        options.write_text('resourcePacks:["file/Worldlight-Relief.zip"]\nrenderDistance:8\nsimulationDistance:5\n')
    subprocess.run(["./gradlew", "--console=plain", "-PwithIris", "-PinstanceDir=run/showcase", "runClient"],
                   cwd=ROOT, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=["core", "low", "high", "baseline"])
    main(parser.parse_args().profile)
