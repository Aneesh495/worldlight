#!/usr/bin/env python3
"""Package the source-authored route as an optional local-world datapack."""
import argparse
import csv
import io
import json
from pathlib import Path

from packaging_util import write_archive

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "src/main/resources/worldlight/demo"


def pack(target):
    fixture = (DEMO / "world.mcfunction").read_text().rstrip()
    route = (DEMO / "route.csv").read_bytes()
    files = {
        "LICENSE": (ROOT / "LICENSE").read_bytes(),
        "pack.mcmeta": (json.dumps({"pack": {"pack_format": 48, "description": "Worldlight showcase route"}}) + "\n").encode(),
        "worldlight-route.csv": route,
        "data/worldlight/function/install.mcfunction": (fixture + "\n").encode(),
    }
    seen = set()
    for row in csv.DictReader(io.StringIO(route.decode())):
        station = row["station"]
        if station in seen:
            raise ValueError(f"Duplicate station: {station}")
        seen.add(station)
        rain = "rain" if row["rain"] == "true" else "clear"
        edit = "sea_lantern" if row["action"] == "edit" else "chiseled_stone_bricks"
        location = " ".join(row[k] for k in ("x", "y", "z", "yaw", "pitch"))
        commands = [f"time set {row['time']}", f"weather {rain} 1000000",
                    f"setblock -40 106 22 minecraft:{edit}", "gamemode spectator @s", f"tp @s {location}"]
        files[f"data/worldlight/function/station/{row['station']}.mcfunction"] = ("\n".join(commands) + "\n").encode()
    write_archive(target, files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    try:
        pack(output)
    except OSError as error:
        raise SystemExit(f"Cannot write demo pack {output}: {error.strerror or error}")
    except ValueError as error:
        raise SystemExit(f"Cannot write demo pack {output}: {error}")
