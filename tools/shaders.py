#!/usr/bin/env python3
"""Validate shader source and produce an Iris package from regular source files."""
import argparse
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHADERS = ROOT / "shaderpack" / "shaders"
INCLUDE = re.compile(r'^\s*#include\s+"(/[^"]+)"\s*$')
OPTION = re.compile(r"^(?://)?#define (WL_[A-Z0-9_]+)(?: [^/]+)?(?://.*)?$")


def expanded(path, overrides, parents=()):
    path = path.resolve(strict=True)
    if not path.is_relative_to(SHADERS) or path in parents:
        raise ValueError(f"Unsafe or recursive shader include {path}")
    lines = []
    for line in path.read_text().splitlines():
        match = INCLUDE.fullmatch(line)
        option = OPTION.fullmatch(line)
        if match:
            lines.extend(expanded(SHADERS / match[1][1:], overrides, (*parents, path)))
        elif path.name == "options.glsl" and option and option[1] in overrides:
            value = overrides[option[1]]
            if value is not False:
                lines.append(f"#define {option[1]}" + (f" {value}" if value is not True else ""))
        else:
            lines.append(line)
    return lines


def presets():
    for line in (SHADERS / "shaders.properties").read_text().splitlines():
        if not line.startswith("profile."):
            continue
        name, settings = line[8:].split("=", 1)
        overrides = {}
        for setting in settings.split():
            key, colon, value = setting.partition(":")
            overrides[key.removeprefix("!")] = value if colon else not key.startswith("!")
        yield name, overrides


def validate():
    validator = shutil.which("glslangValidator")
    if not validator:
        raise SystemExit("Install glslangValidator (glslang or glslang-tools) to verify shaders")
    stages = {path.with_suffix("") for path in SHADERS.rglob("*")
              if path.is_file() and path.suffix in {".vsh", ".fsh"} and path.parent.name != "lib"}
    if not stages:
        raise ValueError("No program stages")
    for name, overrides in presets():
        with tempfile.TemporaryDirectory(prefix="worldlight-glsl-") as directory:
            for program in sorted(stages):
                output = []
                for old, new in (("vsh", "vert"), ("fsh", "frag")):
                    stage = program.with_suffix(f".{old}")
                    target = Path(directory, f"{program.name}.{new}")
                    target.write_text("\n".join(expanded(stage, overrides)) + "\n")
                    output.append(str(target))
                result = subprocess.run([validator, "-l", *output], capture_output=True, text=True, timeout=20)
                if result.returncode:
                    raise ValueError(f"{name} {program.relative_to(SHADERS)}\n{result.stdout}{result.stderr}")
        print(f"{name}: linked {len(stages)} source program pairs")


def package(target):
    target.parent.mkdir(parents=True, exist_ok=True)
    files = {f"shaders/{path.relative_to(SHADERS).as_posix()}": path for path in SHADERS.rglob("*")
             if path.is_file() and not path.is_symlink()}
    files["LICENSE"] = ROOT / "LICENSE"
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".worldlight-", delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name, file in sorted(files.items()):
                info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                info.external_attr = 0o100644 << 16
                archive.writestr(info, file.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pack", type=Path)
    arguments = parser.parse_args()
    if arguments.pack:
        package(arguments.pack)
    else:
        validate()
