#!/usr/bin/env python3
"""Verify an existing Worldlight campaign against independent source contracts."""
import argparse
import csv
import hashlib
import json
import math
import re
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

from demo_pack import DEMO
from geometry import pack as relief_pack
from shaders import ROOT, package

PROFILES = ("baseline", "core")
PNGSIG = b"\x89PNG\r\n\x1a\n"
MAX_FILE = 16_000_000
MAX_BUNDLE = 420_000_000


class InvalidEvidence(ValueError):
    pass


def need(condition, reason):
    if not condition:
        raise InvalidEvidence(reason)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def git_sha():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def route():
    with (DEMO / "route.csv").open(newline="") as stream:
        return list(csv.DictReader(stream))


def paths_for(root, profile):
    ordinary = ["client-events.log", "rss.csv", "run.json"]
    captures = [row["station"] + "." + extension for row in route() for extension in ("csv", "png")]
    if (root / profile / "churn.csv").exists():
        ordinary.append("churn.csv")
    return [f"{profile}/{name}" for name in ordinary + captures]


def manifests(root):
    result = {}
    total = 0
    for profile in PROFILES:
        need(not (root / profile / "PILOT").exists(), f"{profile}: diagnostic pilot")
        for relative in paths_for(root, profile):
            path = root / relative
            need(path.is_file() and not path.is_symlink() and not path.parent.is_symlink(),
                 f"missing or unsafe file {relative}")
            size = path.stat().st_size
            need(0 < size <= MAX_FILE, f"invalid file size {relative}")
            total += size
            need(total <= MAX_BUNDLE, "evidence bundle exceeds size limit")
            result[relative] = sha(path)
    return result


def seal(root):
    manifest = json.dumps(manifests(root), indent=2, sort_keys=True) + "\n"
    with tempfile.NamedTemporaryFile(mode="w", dir=root, prefix=".evidence-", delete=False) as temporary:
        path = Path(temporary.name)
        temporary.write(manifest)
    path.replace(root / "manifest.json")


def inspect_png(path, region=None, *, fractional=False):
    data = path.read_bytes()
    need(data.startswith(PNGSIG), f"{path.name}: PNG signature")
    offset = len(PNGSIG)
    width = height = channels = 0
    image = bytearray()
    end = False
    seen_idat = idat_closed = seen_palette = False
    while offset + 12 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, offset)
        stop = offset + 12 + length
        need(stop <= len(data), f"{path.name}: truncated PNG chunk")
        body = data[offset + 8:stop - 4]
        crc = struct.unpack_from(">I", data, stop - 4)[0]
        need(zlib.crc32(kind + body) == crc, f"{path.name}: PNG CRC")
        need(all(65 <= value <= 90 or 97 <= value <= 122 for value in kind) and
             65 <= kind[2] <= 90, f"{path.name}: PNG chunk type")
        need(kind in (b"IHDR", b"PLTE", b"IDAT", b"IEND") or kind[0] & 32,
             f"{path.name}: unsupported critical PNG chunk")
        if seen_idat and kind != b"IDAT":
            idat_closed = True
        if kind == b"IHDR":
            need(offset == len(PNGSIG) and length == 13, f"{path.name}: PNG header")
            width, height, depth, color, compress, filter_method, interlace = struct.unpack(">2I5B", body)
            need(1 <= width <= 3840 and 1 <= height <= 2160 and depth == 8 and color in (2, 6) and
                 compress == filter_method == interlace == 0, f"{path.name}: PNG format")
            channels = 3 if color == 2 else 4
        if kind == b"PLTE":
            need(channels and not seen_idat and not seen_palette and 0 < length <= 768 and length % 3 == 0,
                 f"{path.name}: PNG palette order or size")
            seen_palette = True
        if kind == b"IDAT":
            need(channels and not idat_closed, f"{path.name}: noncontiguous PNG image chunks")
            seen_idat = True
            image.extend(body)
        if kind == b"IEND":
            need(length == 0 and stop == len(data), f"{path.name}: PNG end")
            end = True
            break
        offset = stop
    need(end and channels and image, f"{path.name}: missing image chunks")
    stride = width * channels + 1
    decoder = zlib.decompressobj()
    raw = decoder.decompress(image, (stride * height) + 1)
    need(decoder.eof and not decoder.unused_data and len(raw) == stride * height and
         all(f <= 4 for f in raw[::stride]), f"{path.name}: bad PNG scanlines")
    need(len(set(raw[1:])) >= 32, f"{path.name}: degenerate capture")
    method = fractional_patch_luma if fractional else mean_patch_luma
    luma = method(raw, width, height, channels, region) if region is not None else None
    return (width, height), hashlib.sha256(raw).hexdigest(), luma


def paeth(left, above, corner):
    estimate = left + above - corner
    left_error, above_error, corner_error = abs(estimate - left), abs(estimate - above), abs(estimate - corner)
    if left_error <= above_error and left_error <= corner_error:
        return left
    return above if above_error <= corner_error else corner


def validate_patch(raw, width, height, channels, region):
    need(isinstance(region, (tuple, list)) and len(region) == 4 and all(type(value) in (int, float) and
                                  math.isfinite(value) and 0 <= value <= 1
                                  for value in region), "PNG normalized patch bounds")
    need(type(width) is int and type(height) is int and type(channels) is int and
         width > 0 and height > 0 and channels in (3, 4) and
         len(raw) == (width * channels + 1) * height, "PNG patch image shape")
    need(all(value <= 4 for value in raw[::width * channels + 1]),
         "PNG patch scanline filters")
    return tuple(scale * coordinate for scale, coordinate in
                 zip((width, height, width, height), region, strict=True))


def decoded_patch_rows(raw, width, channels, right, bottom):
    """Decode the required scanline prefix, preserving PNG predictor context."""
    stride = width * channels + 1
    prefix = right * channels
    previous = bytearray(prefix)
    for y in range(bottom):
        offset = y * stride
        row = bytearray(raw[offset + 1:offset + 1 + prefix])
        filter_type = raw[offset]
        if filter_type == 1:
            for i in range(channels, prefix):
                row[i] = (row[i] + row[i - channels]) & 255
        elif filter_type == 2:
            for i, above in enumerate(previous):
                row[i] = (row[i] + above) & 255
        elif filter_type in (3, 4):
            for i, above in enumerate(previous):
                a = row[i - channels] if i >= channels else 0
                if filter_type == 3:
                    predictor = (a + above) // 2
                else:
                    corner = previous[i - channels] if i >= channels else 0
                    predictor = paeth(a, above, corner)
                row[i] = (row[i] + predictor) & 255
        yield y, row
        previous = row


def mean_patch_luma(raw, width, height, channels, region):
    left, top, right, bottom = (int(value) for value in
                                validate_patch(raw, width, height, channels, region))
    need(0 <= left < right <= width and 0 <= top < bottom <= height, "PNG patch bounds")
    weighted_sum = 0
    for y, row in decoded_patch_rows(raw, width, channels, right, bottom):
        if y >= top:
            for i in range(left * channels, right * channels, channels):
                weighted_sum += 2126 * row[i] + 7152 * row[i + 1] + 722 * row[i + 2]
    return weighted_sum / (10_000 * (right - left) * (bottom - top))


def fractional_patch_luma(raw, width, height, channels, region):
    """Integrate the piecewise-constant decoded pixel image over a rectangle.

    Fractional pixel areas, not a rounded integer selection, supply weights.
    This diagnostic is not subpixel reconstruction or a replacement for the
    existing campaign evidence gate.
    """
    left, top, right, bottom = validate_patch(raw, width, height, channels, region)
    dx, dy = right - left, bottom - top
    need(dx > 0 and dy > 0 and dx * dy > 0, "PNG fractional patch has no measurable area")
    x0, x1 = math.floor(left), math.ceil(right)
    y0, y1 = math.floor(top), math.ceil(bottom)
    columns = [(min(right, x+1) - max(left, x))/dx for x in range(x0, x1)]
    rows = []
    for y, row in decoded_patch_rows(raw, width, channels, x1, y1):
        if y < y0:
            continue
        yweight = (min(bottom, y+1) - max(top, y))/dy
        rows.append(yweight * math.fsum(
            xweight*(2126*row[i] + 7152*row[i+1] + 722*row[i+2])/10_000
            for i, xweight in zip(range(x0*channels, x1*channels, channels), columns, strict=True)))
    return {"mean_luma": math.fsum(rows), "coverage_pixels": dx*dy,
            "touched_pixels": (x1-x0)*(y1-y0)}


def csv_rows(path, header):
    with path.open(newline="") as stream:
        reader = csv.reader(stream, strict=True)
        need(next(reader, []) == header, f"{path.name}: CSV header")
        rows = list(reader)
    need(all(len(row) == len(header) for row in rows), f"{path.name}: malformed CSV row")
    return rows


def nearest_rank(values, percent):
    need(type(percent) in (int, float) and 0 < percent <= 100,
         "invalid nearest-rank percentile")
    need(bool(values) and all(type(value) in (int, float) and
                              (type(value) is int or math.isfinite(value)) for value in values),
         "nearest-rank samples must be finite and nonempty")
    return sorted(values)[max(1, math.ceil(len(values) * percent / 100)) - 1]


def check_churn(context, planned_seconds, events, gate, rss):
    plan = context / "churn.csv"
    if planned_seconds == 0:
        need(not plan.exists(), "unexpected churn series")
        return None
    need(20 <= planned_seconds <= 7200 and plan.is_file(), "missing churn series")
    rows = csv_rows(plan, ["cycle", "elapsed_ns", "block", "shader_reloaded", "frames", "heap_used_bytes"])
    need(2 <= len(rows) <= 260, "churn cycle count")
    completion = re.search(r"WORLDLIGHT_CHURN_COMPLETE cycles=([0-9]+) elapsed_ns=([0-9]+)", events)
    need(bool(completion), "missing churn completion event")
    completed, elapsed = (int(v) for v in completion.groups())
    need(completed == len(rows) and planned_seconds * 10**9 <= elapsed <= (planned_seconds + 60) * 10**9,
         "unmet churn duration")
    prior = 0
    longest_gap = 0
    for index, row in enumerate(rows, 1):
        cycle, timestamp, block, reloaded, frames, heap = row
        need(int(cycle) == index and prior <= int(timestamp) <= elapsed, "churn clock replay")
        longest_gap = max(longest_gap, int(timestamp) - prior)
        prior = int(timestamp)
        expected = "minecraft:chiseled_stone_bricks" if index % 2 else "minecraft:sea_lantern"
        need(block == expected and reloaded == str(index % 2 == 0).lower() and int(frames) >= 2 and int(heap) > 0,
             "churn edit or reload replay")
        need("WORLDLIGHT_CHURN_CYCLE " + ",".join(row) in events, "churn cycle event")
    longest_gap = max(longest_gap, elapsed - prior)
    result = {"planned_seconds": planned_seconds, "elapsed_ns": elapsed, "cycles": completed,
              "shader_reloads": completed // 2, "max_cycle_gap_ns": longest_gap, "status": "diagnostic"}
    if planned_seconds != gate["seconds"]:
        return result
    churn_rss = [(int(t), int(b)) for t, b, phase in rss if phase == "churn"]
    need(len(churn_rss) >= 2, "missing durability RSS")
    t0, t1 = churn_rss[0][0], churn_rss[-1][0]
    second = 10**9
    warm = gate["warmup_seconds"] * second
    window = gate["window_seconds"] * second
    first = [b for t, b in churn_rss if t0 + warm <= t < t0 + warm + window]
    final = [b for t, b in churn_rss if t > t1 - window]
    max_sample_gap = max(b[0] - a[0] for a, b in zip(churn_rss, churn_rss[1:]))
    adequate = (min(len(first), len(final)) >= gate["minimum_samples_in_window"]
                and t1 - t0 >= elapsed - 15 * second and max_sample_gap <= 15 * second)
    if not adequate:
        return result | {"status": "unverified", "reason": "RSS cadence or coverage"}
    first_p90, final_p90 = nearest_rank(first, 90), nearest_rank(final, 90)
    growth = final_p90 - first_p90
    passed = (completed >= gate["minimum_cycles"]
              and longest_gap <= gate["maximum_cycle_gap_seconds"] * second
              and growth <= gate["max_rss_p90_growth_bytes"])
    return result | {"status": "passed" if passed else "failed", "rss_p90_growth_bytes": growth,
                     "startup_window_rss_p90_bytes": first_p90, "final_window_rss_p90_bytes": final_p90,
                     "rss_samples": len(churn_rss)}


def check_run(root, profile, source, shader, relief, experiment, pngs, jar=None):
    context = root / profile
    run = json.loads((context / "run.json").read_text())
    need(run["schema"] == 1 and run["profile"] == profile, f"{profile}: run identity")
    need(run["source"] == source, f"{profile}: source identity")
    need(run["shader_pack_sha256"] == shader and run["relief_pack_sha256"] == relief, f"{profile}: package identity")
    jar_digest = run.get("worldlight_jar_sha256", "")
    need(re.fullmatch(r"[0-9a-f]{64}", jar_digest) and (jar is None or jar_digest == jar),
         f"{profile}: loaded Worldlight JAR digest")
    need(run["seed"] == experiment["seed"], f"{profile}: world seed")
    need(run["route_sha256"] == sha(DEMO / "route.csv"), f"{profile}: route identity")
    need(run["fixture_sha256"] == sha(DEMO / "world.mcfunction"), f"{profile}: fixture identity")
    need(run["relief_enabled"] is True, f"{profile}: relief resource pack missing")
    expected_versions = {"minecraft": "1.21.1", "fabricloader": "0.16.14", "fabric-api": "0.116.19+1.21.1",
                         "iris": "1.8.8+mc1.21.1", "sodium": "0.6.13+mc1.21.1"}
    need(all(run[key] == value for key, value in expected_versions.items()), f"{profile}: game tuple")
    need(run["java"].startswith("21.") and all(run[key] for key in ("gl_renderer", "gl_vendor", "gl_version")),
         f"{profile}: graphics environment")
    events = (context / "client-events.log").read_text()
    need(f"OpenGL Renderer: {run['gl_renderer']}" in events, f"{profile}: graphics event")
    need(f"WORLDLIGHT_JAR sha256={jar_digest}" in events, f"{profile}: loaded JAR event")
    if profile != "baseline":
        need(f"Profile: {profile.upper()} (+0 options changed by user)" in events and
             "Using shaderpack: Worldlight.zip" in events, f"{profile}: shader load or profile event")
    else:
        need("Using shaderpack:" not in events, "baseline: shader load event")
    rows = route()
    need(isinstance(run["stages"], list) and len(run["stages"]) == len(rows), f"{profile}: route cardinality")
    need(f"WORLDLIGHT_COMPLETE profile={profile} stages={len(rows)} shader_sha256={shader}" in events,
         f"{profile}: capture completion event")
    need(f"WORLDLIGHT_FIXTURE seed={experiment['seed']} digest={run['fixture_sha256']}" in events,
         f"{profile}: fixture event")
    gate = experiment["core_gate"]
    combined = []
    stage_outcomes = []
    cave_metrics = {}
    cave_gate = experiment["cave_light_gate"]
    for index, (expected, observed) in enumerate(zip(rows, run["stages"], strict=True)):
        station = expected["station"]
        label = f"{profile}/{station}"
        need(observed["station"] == station and
             f"WORLDLIGHT_STATION profile={profile} name={station} index={index}" in events, f"{label}: route order")
        need(observed["time"] == int(expected["time"]), f"{label}: world time")
        rain = observed["rain"]
        need(math.isfinite(rain) and (0.90 <= rain <= 1 if expected["rain"] == "true" else 0 <= rain <= 0.02),
             f"{label}: weather")
        for axis in ("x", "y", "z", "yaw", "pitch"):
            delta = observed[axis] - float(expected[axis])
            if axis == "yaw":
                delta = math.remainder(delta, 360)
            need(math.isfinite(delta) and abs(delta) <= 0.20, f"{label}: camera {axis}")
        need(observed["iris_active"] is (profile != "baseline"), f"{label}: Iris active state")
        if station in ("torch-cave", "edited-light"):
            expected_edit = "sea_lantern" if station == "edited-light" else "chiseled_stone_bricks"
            need(observed["edit_block"] == f"minecraft:{expected_edit}", f"{label}: live edit")
        data = csv_rows(context / (station + ".csv"), ["frame", "interval_ns"])
        need(15 <= len(data) <= gate["max_frame_count_per_station"], f"{label}: frame cardinality")
        need(all(int(row[0]) == step for step, row in enumerate(data, 1)), f"{label}: frame sequence")
        samples = [int(row[1]) for row in data]
        need(all(0 < interval < 2_000_000_000 for interval in samples), f"{label}: frame interval")
        elapsed = observed["sample_elapsed_ns"]
        need(sum(samples) == elapsed and elapsed >= gate["minimum_sample_ns"] and
             len(samples) == observed["samples"], f"{label}: frame clock replay")
        ranks = {f"p{q}_ns": nearest_rank(samples, q) for q in (50, 95, 99)}
        need(all(observed[key] == value for key, value in ranks.items()), f"{label}: percentile replay")
        region = cave_gate["region"] if profile == "core" and station in ("torch-cave", "edited-light") else None
        dimensions, png, luma = inspect_png(context / (station + ".png"), region)
        if luma is not None:
            cave_metrics[station] = luma
        need(dimensions == (observed["width"], observed["height"]), f"{label}: framebuffer width and height")
        need(png not in pngs, f"{label}: screenshot reuse")
        pngs.add(png)
        need(f"WORLDLIGHT_CAPTURE profile={profile} station={station} frames={len(samples)} "
             f"framebuffer={dimensions[0]}x{dimensions[1]} p95_ns={ranks['p95_ns']}" in events,
             f"{label}: capture event")
        combined.extend(samples)
        stage_outcomes.append({"station": station, "frames": len(samples), "framebuffer": list(dimensions), **ranks})
    rss = csv_rows(context / "rss.csv", ["elapsed_ns", "rss_bytes", "phase"])
    ticks = [int(row[0]) for row in rss]
    memory = [int(row[1]) for row in rss]
    need(len(memory) >= 10 and all(0 < byte_count <= 8_000_000_000 for byte_count in memory) and
         ticks == sorted(set(ticks)) and [row[2] for row in rss] ==
         sorted((row[2] for row in rss), reverse=True) and all(row[2] in ("route", "churn") for row in rss),
         f"{profile}: process RSS series")
    cave_result = None
    if cave_metrics:
        before, after = cave_metrics["torch-cave"], cave_metrics["edited-light"]
        passed = (before <= cave_gate["maximum_unedited_mean_display_luma"] and
                  after - before >= cave_gate["minimum_edit_mean_display_luma_gain"])
        cave_result = {"status": "passed" if passed else "failed", "reference_luma": before,
                       "edited_luma": after, "gain": after - before, "region": cave_gate["region"]}
    return run, {
        "profile": profile,
        "frames": len(combined),
        **{f"p{q}_ns": nearest_rank(combined, q) for q in (50, 95, 99)},
        "peak_rss_bytes": max(memory),
        "peak_sampled_java_heap_bytes": max(s["heap_used_bytes"] for s in run["stages"]),
        "rss_samples": len(memory),
        "gpu_memory_bytes": None,
        "cave_light": cave_result,
        "worldlight_jar_sha256": jar_digest,
        "churn": check_churn(context, run.get("soak_seconds", 0), events, experiment["churn_gate"], rss),
        "stations": stage_outcomes,
    }


def expected_inputs():
    experiment = json.loads((ROOT / "docs/experiment.json").read_text())
    source = git_sha()
    with tempfile.TemporaryDirectory(prefix="worldlight-verify-") as scratch:
        shader = Path(scratch) / "shader.zip"
        relief = Path(scratch) / "relief.zip"
        package(shader)
        relief_pack(relief)
        shader_hash, relief_hash = sha(shader), sha(relief)
    return source, shader_hash, relief_hash, experiment


def verify(root, jar=None):
    recorded = json.loads((root / "manifest.json").read_text())
    need(recorded == manifests(root), "evidence file integrity")
    source, shader_hash, relief_hash, experiment = expected_inputs()
    pngs = set()
    runs, report = zip(*(check_run(root, profile, source, shader_hash, relief_hash, experiment, pngs, jar)
                         for profile in PROFILES), strict=True)
    match_on = ("minecraft", "fabricloader", "fabric-api", "iris", "sodium", "java", "os", "arch", "gl_vendor",
                "gl_renderer", "gl_version", "view_distance", "simulation_distance", "max_fps_setting", "vsync", "fov",
                "worldlight_jar_sha256")
    need(all(runs[0][key] == runs[1][key] for key in match_on), "unmatched comparison configuration")
    need(all(a["framebuffer"] == b["framebuffer"] for a, b in zip(report[0]["stations"], report[1]["stations"], strict=True)),
         "unmatched comparison resolution")
    gate = experiment["core_gate"]
    qualified = all(runs[1][key] == value for key, value in {
        "gl_renderer": gate["hardware"], "view_distance": gate["view_distance"],
        "simulation_distance": gate["simulation_distance"], "vsync": gate["vsync"]}.items())
    qualified = qualified and all(s["framebuffer"] == gate["framebuffer"] for s in report[1]["stations"])
    passed = all(s["p50_ns"] <= gate["p50_max_ns"] and s["p95_ns"] <= gate["p95_max_ns"] for s in report[1]["stations"])
    return {"source": source, "shader_pack_sha256": shader_hash, "geometry_pack_sha256": relief_hash,
            "hardware": {key: runs[1][key] for key in match_on},
            "core_gate": ("passed" if passed else "failed") if qualified else "unverified",
            "comparisons": list(report)}


def mutate_json(path, mutation):
    document = json.loads(path.read_text())
    mutation(document)
    path.write_text(json.dumps(document))


def negative(root, jar=None):
    verify(root, jar)
    scenarios = [
        ("false world seed", "world seed", lambda p: mutate_json(p / "core/run.json", lambda d: d.update(seed=1))),
        ("changed loaded JAR", "loaded " + ("Worldlight JAR digest" if jar else "JAR event"),
         lambda p: mutate_json(p / "core/run.json", lambda d: d.update(worldlight_jar_sha256="0" * 64))),
        ("changed camera", "camera z", lambda p: mutate_json(p / "core/run.json", lambda d: d["stages"][0].update(z=0))),
        ("fabricated percentile", "percentile replay", lambda p: mutate_json(p / "core/run.json", lambda d: d["stages"][0].update(p95_ns=1))),
        ("false dry weather", "weather", lambda p: mutate_json(p / "core/run.json", lambda d: d["stages"][5].update(rain=0))),
        ("relabelled screenshot", "screenshot reuse",
         lambda p: shutil.copyfile(p / "core/harbor-sunrise.png", p / "core/alpine-snow.png")),
        ("invalid sample replay", "frame sequence", lambda p: (p / "core/harbor-sunrise.csv").write_text(
            (p / "core/harbor-sunrise.csv").read_text().replace("\n1,", "\n0,", 1))),
        ("file corruption", "file integrity", lambda p: (p / "core/rain-courtyard.csv").write_text("changed\n")),
        ("missing input", "missing or unsafe", lambda p: (p / "core/underwater.csv").unlink()),
    ]
    for title, expected, mutation in scenarios:
        with tempfile.TemporaryDirectory(prefix="worldlight-negative-") as temp:
            trial = Path(temp) / "evidence"
            shutil.copytree(root, trial, ignore=shutil.ignore_patterns("*.client.log", "*.rss.csv", "report.json"))
            mutation(trial)
            if title not in ("file corruption", "missing input"):
                seal(trial)
            try:
                verify(trial, jar)
            except InvalidEvidence as error:
                need(expected in str(error), f"{title}: unexpected rejection {error}")
                print(f"rejected {title} ({error})")
            else:
                raise InvalidEvidence(f"accepted {title}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["seal", "verify", "report", "negative", "profile", "patch"])
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--jar", type=Path)
    parser.add_argument("--region", nargs=4, type=float, metavar=("LEFT","TOP","RIGHT","BOTTOM"),
                        help="normalized rectangle for the fractional diagnostic patch command")
    args = parser.parse_args()
    try:
        if args.command == "patch":
            need(args.region is not None and args.jar is None, "patch requires --region and no --jar")
            dimensions, digest, metric = inspect_png(args.bundle, args.region, fractional=True)
            print(json.dumps({"dimensions": dimensions, "scanline_sha256": digest,
                              "fractional_patch": metric}, indent=2))
            return
        need(args.region is None, "--region applies only to patch")
        jar = sha(args.jar) if args.jar else None
        if args.command == "seal":
            seal(args.bundle)
        elif args.command == "negative":
            negative(args.bundle, jar)
        elif args.command == "profile":
            source, shader_hash, relief_hash, experiment = expected_inputs()
            name = args.bundle.name
            need(name in ("baseline", "core", "low", "high"), "name the capture directory for its preset")
            need(not (args.bundle / "PILOT").exists(), "diagnostic pilot")
            run, result = check_run(args.bundle.parent, name, source, shader_hash, relief_hash,
                                    experiment, set(), jar)
            print(json.dumps({"source": source, "shader_pack_sha256": shader_hash,
                              "os": run["os"], "gl_renderer": run["gl_renderer"], "gl_version": run["gl_version"],
                              "capture": result}, indent=2))
        else:
            result = verify(args.bundle, jar)
            if args.command == "report":
                print(json.dumps(result, indent=2))
            else:
                print(f"verified {len(route())} matched stations, Core timing gate {result['core_gate']}")
    except (ValueError, OSError, KeyError, TypeError, zlib.error) as error:
        raise SystemExit(f"evidence rejected: {error}") from error


if __name__ == "__main__":
    main()
