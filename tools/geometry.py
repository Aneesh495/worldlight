#!/usr/bin/env python3
"""Build the optional relief pack from original face geometry and pixels."""
import argparse
import json
import math
import struct
import zlib
from pathlib import Path

from packaging_util import write_archive

ROOT = Path(__file__).resolve().parents[1]
PACK_VERSION = 34
FACES = {"east": (0, 1), "west": (0, -1), "up": (1, 1), "down": (1, -1),
         "south": (2, 1), "north": (2, -1)}
BLOCKS = {
    "chiseled_stone_bricks": ((106, 105, 102), "carved"),
    "polished_andesite": ((141, 142, 140), "dressed"),
    "tuff_bricks": ((100, 109, 98), "dressed"),
}


def serialized(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def masonry_texture(rgb, style):
    rows = []
    for y in range(32):
        row = bytearray([0])
        for x in range(32):
            edge = min(x, y, 31 - x, 31 - y)
            diamond = abs(x - 15.5) + abs(y - 15.5)
            grit = ((x * 3137 + y * 2027 + x * y * 21943) ^ (x << (y % 6))) % 15 - 7
            layers = 4 if edge == 1 else -15 if edge < 1 else 0
            if style == "carved":
                layers += -13 if 12 < diamond < 15 else 8 if 8 < diamond <= 12 else 0
                layers -= 9 if (x in (7, 24) or y in (7, 24)) and edge > 6 else 0
            else:
                layers += int(2.4 * math.sin(y * 1.5 + x * 0.4))
            row.extend(max(0, min(255, c + grit + layers)) for c in rgb)
        rows.append(bytes(row))
    header = struct.pack(">2I5B", 32, 32, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(b"".join(rows), 0)) + chunk(b"IEND", b"")


def geometric_element(face, tangent, low, high, normal_axis, normal_sign, bevel=None):
    bounds = [[3.8, 12.2], [3.8, 12.2], [3.8, 12.2]]
    bounds[normal_axis] = [15.91, 16.52] if normal_sign > 0 else [-0.52, 0.09]
    if tangent is not None:
        bounds[tangent] = [low, high]
    material = "#panel" if bevel is None else "#rim"
    face_data = {axis: {"texture": material, "cullface": face, "uv": [0, 0, 16, 16]}
                 for axis in FACES if FACES[axis][0] != normal_axis or axis == face}
    element = {"from": [v[0] for v in bounds], "to": [v[1] for v in bounds], "faces": face_data}
    if bevel:
        element["rotation"] = bevel
    return element


def bevel_model(block):
    base = f"minecraft:block/{block}"
    texture = f"worldlight:block/{block}_relief"
    elements = [{
        "from": [0, 0, 0], "to": [16, 16, 16],
        "faces": {face: {"texture": "#base", "cullface": face, "uv": [0, 0, 16, 16]} for face in FACES},
    }]
    for face, (n, normal_sign) in FACES.items():
        elements.append(geometric_element(face, None, 0, 0, n, normal_sign))
        tangents = [axis for axis in range(3) if axis != n]
        for tangent, rotation_axis in (tangents, tangents[::-1]):
            for sign, anchor in ((-1, 3.91), (1, 12.09)):
                outward = anchor + sign * 1.45
                rotation_orientation = 1 if (rotation_axis + 1) % 3 == tangent else -1
                angle = -22.5 * sign * normal_sign * rotation_orientation
                origin = [8, 8, 8]
                origin[n] = 16.52 if normal_sign > 0 else -0.52
                origin[tangent] = anchor
                bevel = {"origin": origin, "axis": "xyz"[rotation_axis], "angle": angle, "rescale": False}
                elements.append(geometric_element(face, tangent, min(anchor, outward), max(anchor, outward),
                                                   n, normal_sign, bevel))
    return {"parent": "minecraft:block/block",
            "textures": {"base": base, "particle": base, "panel": texture, "rim": base},
            "elements": elements}


def pack(target):
    files = {
        "LICENSE": (ROOT / "LICENSE").read_bytes(),
        "pack.mcmeta": serialized({"pack": {"pack_format": PACK_VERSION, "description": "Worldlight masonry relief"}}),
    }
    for block, (rgb, style) in BLOCKS.items():
        files[f"assets/minecraft/models/block/{block}.json"] = serialized(bevel_model(block))
        files[f"assets/worldlight/textures/block/{block}_relief.png"] = masonry_texture(rgb, style)
    write_archive(target, files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    try:
        pack(output)
    except OSError as error:
        raise SystemExit(f"Cannot write relief pack {output}: {error.strerror or error}")
