#!/usr/bin/env python3
"""Run the pinned graphics client and retain independent process measurements."""
import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

from geometry import pack as relief_pack
from shaders import ROOT, package, presets


def terminate_group(process):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def run(profile, output, pilot, width, height, dev=False, assets=None, soak=0):
    output = output.resolve()
    if output.exists():
        raise ValueError(f"Capture path already exists: {output}")
    if width < 320 or width > 1920 or height < 240 or height > 1080:
        raise ValueError("Window dimensions exceed the bounded capture profile")
    if soak != 0 and (soak < 20 or soak > 7200 or profile == "baseline"):
        raise ValueError("Soak requires 20 to 7200 seconds with a shader profile")
    status = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)
    if status and not pilot:
        raise ValueError("Commit the complete source before collecting release evidence")
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if assets is not None:
        jar = assets / "worldlight-client.jar"
        with jar.open("rb") as stream:
            jar_digest = hashlib.file_digest(stream, "sha256").hexdigest()
    output.parent.mkdir(parents=True, exist_ok=True)
    runtime = ROOT / "run"
    runtime.mkdir(exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix="capture-", dir=runtime))
    config = stage / "config"
    config.mkdir()
    shaders = stage / "shaderpacks"
    shaders.mkdir()
    pack = shaders / "Worldlight.zip"
    if assets is None:
        package(pack)
    else:
        shutil.copyfile(assets / "Worldlight-Shader.zip", pack)
    with pack.open("rb") as file:
        pack_digest = hashlib.file_digest(file, "sha256").hexdigest()
    relief = stage / "resourcepacks" / "Worldlight-Relief.zip"
    if assets is None:
        relief_pack(relief)
    else:
        relief.parent.mkdir()
        shutil.copyfile(assets / "Worldlight-Relief.zip", relief)
    with relief.open("rb") as file:
        relief_digest = hashlib.file_digest(file, "sha256").hexdigest()
    config.joinpath("iris.properties").write_text(
        f"enableShaders={str(profile != 'baseline').lower()}\nshaderPack=Worldlight.zip\nmaxShadowRenderDistance=8\n"
    )
    options = dict(presets()).get(profile.upper(), {})
    shaders.joinpath("Worldlight.zip.txt").write_text("".join(
        f"{key}={str(value).lower()}\n" for key, value in sorted(options.items())
    ))
    stage.joinpath("options.txt").write_text(
        "renderDistance:8\nsimulationDistance:5\nenableVsync:false\nmaxFps:260\n"
        f"overrideWidth:{width}\noverrideHeight:{height}\nfullscreen:false\npauseOnLostFocus:false\n"
        'fov:0.0\nresourcePacks:["file/Worldlight-Relief.zip"]\nsoundCategory_master:0.0\n'
    )
    log_path = output.parent / (output.name + ".client.log")
    rss_path = output.parent / (output.name + ".rss.csv")
    if log_path.exists() or rss_path.exists():
        raise ValueError("Existing capture sidecars must be retained. Choose a fresh output path.")
    env = os.environ | {
        "WORLDLIGHT_CAPTURE_DIRECTORY": str(output),
        "WORLDLIGHT_CAPTURE_PROFILE": profile,
        "WORLDLIGHT_CAPTURE_SOURCE": sha,
        "WORLDLIGHT_CAPTURE_PACK": pack_digest,
        "WORLDLIGHT_CAPTURE_RELIEF": relief_digest,
        "WORLDLIGHT_CAPTURE_SOAK": str(soak),
    }
    command = ["./gradlew", "--console=plain", f"-PinstanceDir={stage.relative_to(ROOT)}"]
    if dev:
        command.extend(["-PwithIris", "runClient"])
    else:
        command.extend(["-PproductionCapture", "captureProduction"])
        if assets is not None:
            command.append(f"-PreleaseJar={jar}")
            env["WORLDLIGHT_CAPTURE_JAR"] = jar_digest
    deadline = time.monotonic() + 570 + soak
    run_started = time.monotonic_ns()
    with log_path.open("x") as log, rss_path.open("x") as rss:
        rss.write("elapsed_ns,rss_bytes,phase\n")
        process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        try:
            while process.poll() is None:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Pinned client exceeded the {570 + soak} second build and capture deadline")
                pid_file = output / "pid.txt"
                if pid_file.is_file() and not (output / "run.json").exists():
                    pid = pid_file.read_text().strip()
                    if not pid.isdecimal():
                        raise ValueError("Invalid child process identifier")
                    result = subprocess.run(["ps", "-o", "rss=", "-p", pid], text=True,
                                            capture_output=True, timeout=3)
                    if result.returncode == 0 and result.stdout.strip().isdecimal() and int(result.stdout) > 0:
                        phase = "churn" if (output / "churn.csv").is_file() else "route"
                        rss.write(f"{time.monotonic_ns() - run_started},{int(result.stdout.strip()) * 1024},{phase}\n")
                        rss.flush()
                time.sleep(1.0)
        finally:
            terminate_group(process)
    if process.returncode or not (output / "run.json").is_file():
        raise RuntimeError(f"Client did not complete capture (exit {process.returncode}). See {log_path} and {stage}.")
    log = log_path.read_text()
    live = [line for line in log.splitlines() if "WORLDLIGHT_" in line and "FAILED" not in line]
    graphics = [line for line in log.splitlines() if re.search(r"\bOpenGL (Vendor|Renderer|Version):|\bUsing shaderpack:|\bProfile:", line)]
    (output / "client-events.log").write_text("\n".join(graphics + live) + "\n")
    if assets is not None:
        capture = json.loads((output / "run.json").read_text())
        if capture.get("worldlight_jar_sha256") != jar_digest:
            raise RuntimeError(f"Loaded Worldlight JAR was not confirmed by the game. See {log_path}.")
    shutil.copyfile(rss_path, output / "rss.csv")
    (output / "pid.txt").unlink()
    shutil.rmtree(stage)
    if pilot:
        (output / "PILOT").write_text("Diagnostic capture. Working tree may differ from the recorded commit.\n")
    print(f"{profile}: capture written to {output}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=["baseline", "low", "core", "high"])
    parser.add_argument("output", type=Path)
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=540)
    parser.add_argument("--dev", action="store_true")
    parser.add_argument("--soak-seconds", type=int, default=0)
    parser.add_argument("--assets", type=Path)
    args = parser.parse_args()
    if args.assets and args.dev:
        parser.error("--assets requires the production launcher")
    run(args.profile, args.output, args.pilot, args.width, args.height, args.dev,
        args.assets.resolve() if args.assets else None, args.soak_seconds)
