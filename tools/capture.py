#!/usr/bin/env python3
"""Run the pinned graphics client and retain independent process measurements."""
import argparse
import hashlib
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

from shaders import ROOT, package, presets


def terminate_group(process):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def run(profile, output, pilot, width, height):
    output = output.resolve()
    if output.exists():
        raise ValueError(f"Capture path already exists: {output}")
    if width < 320 or width > 1920 or height < 240 or height > 1080:
        raise ValueError("Window dimensions exceed the bounded capture profile")
    status = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)
    if status and not pilot:
        raise ValueError("Commit the complete source before collecting release evidence")
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    output.parent.mkdir(parents=True, exist_ok=True)
    runtime = ROOT / "run"
    runtime.mkdir(exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix="capture-", dir=runtime))
    config = stage / "config"
    config.mkdir()
    shaders = stage / "shaderpacks"
    shaders.mkdir()
    pack = shaders / "Worldlight.zip"
    package(pack)
    pack_digest = hashlib.file_digest(pack.open("rb"), "sha256").hexdigest()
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
        'fov:0.0\nresourcePacks:[]\nsoundCategory_master:0.0\n'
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
    }
    command = ["./gradlew", "--console=plain", "-PwithIris",
               f"-PinstanceDir={stage.relative_to(ROOT)}", "runClient"]
    deadline = time.monotonic() + 570
    run_started = time.monotonic_ns()
    with log_path.open("x") as log, rss_path.open("x") as rss:
        rss.write("elapsed_ns,rss_bytes\n")
        process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        try:
            while process.poll() is None:
                if time.monotonic() >= deadline:
                    raise TimeoutError("Pinned client exceeded the 570 second build and capture deadline")
                pid_file = output / "pid.txt"
                if pid_file.is_file():
                    pid = pid_file.read_text().strip()
                    if not pid.isdecimal():
                        raise ValueError("Invalid child process identifier")
                    result = subprocess.run(["ps", "-o", "rss=", "-p", pid], text=True,
                                            capture_output=True, timeout=3)
                    if result.returncode == 0 and result.stdout.strip().isdecimal():
                        rss.write(f"{time.monotonic_ns() - run_started},{int(result.stdout.strip()) * 1024}\n")
                        rss.flush()
                time.sleep(1.0)
        finally:
            terminate_group(process)
    if process.returncode or not (output / "run.json").is_file():
        raise RuntimeError(f"Client did not complete capture (exit {process.returncode}). See {log_path} and {stage}.")
    log = log_path.read_text()
    live = [line for line in log.splitlines() if "WORLDLIGHT_" in line and "FAILED" not in line]
    graphics = [line for line in log.splitlines() if re.search(r"\bOpenGL (Vendor|Renderer|Version):|\bUsing shaderpack:", line)]
    (output / "client-events.log").write_text("\n".join(graphics + live) + "\n")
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
    args = parser.parse_args()
    run(args.profile, args.output, args.pilot, args.width, args.height)
