#!/usr/bin/env python3
"""Report build dependencies and storage for the Worldlight source checkout."""
import platform
import shutil
import subprocess
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    for program in ("java", "make", "git", "glslangValidator", "dot", "gh"):
        print(f"{program}: {shutil.which(program) or 'unavailable'}")
    result = subprocess.run(["java", "-version"], capture_output=True, text=True, timeout=15)
    print(result.stderr.splitlines()[0])
    print(f"platform: {platform.platform()} {platform.machine()}")
    volume = Path("/System/Volumes/Data") if platform.system() == "Darwin" else root
    disk = shutil.disk_usage(volume)
    print(f"volume_used_bytes: {disk.used}")
    print(f"volume_free_bytes: {disk.free}")
    if platform.system() == "Darwin" and disk.used >= 400_000_000_000:
        raise SystemExit("Mac storage limit reached")


if __name__ == "__main__":
    main()
