"""FrameCheck: dependency-free collision checks for exported 3D bounding boxes.

This tool checks axis-aligned bounding boxes supplied in JSON. It does not read
Blender .blend files or verify mesh-level triangle collisions.
"""
from __future__ import annotations

import argparse
from itertools import combinations
import json
import math
from pathlib import Path
import sys


def _vector(value: object, label: str) -> tuple[float, float, float]:
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError(f"{label}: expected an array of three numbers")
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in value):
        raise ValueError(f"{label}: coordinates must be finite numbers")
    return tuple(float(x) for x in value)


def validate_scene(data: object) -> list[dict]:
    """Validate the input fully before running any checks."""
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    frames = data.get("frames")
    if not isinstance(frames, list) or not frames:
        raise ValueError("'frames' must be a nonempty list")
    seen_frames = set()
    result = []
    for index, item in enumerate(frames):
        if not isinstance(item, dict):
            raise ValueError(f"frames[{index}] must be an object")
        number = item.get("frame")
        if type(number) is not int or number < 1 or number in seen_frames:
            raise ValueError(f"frames[{index}].frame must be a unique positive integer")
        seen_frames.add(number)
        raw_objects = item.get("objects")
        if not isinstance(raw_objects, list):
            raise ValueError(f"frame {number}: 'objects' must be a list")
        names = set()
        objects = []
        for oi, raw in enumerate(raw_objects):
            label = f"frame {number}, object {oi}"
            if not isinstance(raw, dict):
                raise ValueError(f"{label}: expected an object")
            name = raw.get("name")
            if not isinstance(name, str) or not name.strip() or name in names:
                raise ValueError(f"{label}: name must be nonempty and unique in a frame")
            names.add(name)
            kind = raw.get("kind")
            if kind not in ("actor", "obstacle"):
                raise ValueError(f"{label}: kind must be actor or obstacle")
            low = _vector(raw.get("min"), label + ".min")
            high = _vector(raw.get("max"), label + ".max")
            if any(a > b for a, b in zip(low, high)):
                raise ValueError(f"{label}: min exceeds max on an axis")
            objects.append({"name": name, "kind": kind, "min": low, "max": high})
        result.append({"frame": number, "objects": objects})
    return result


def check_scene(data: object, tolerance: float = 0.001) -> list[dict]:
    """Find AABB overlaps; touching faces are not collisions.

    Only pairs with at least one actor are checked. 'tolerance' is an
    overlap-depth threshold in the same distance units as the input.
    """
    if type(tolerance) not in (float, int) or not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be a finite nonnegative number")
    frames = validate_scene(data)
    findings = []
    for frame in frames:
        for a, b in combinations(frame["objects"], 2):
            if a["kind"] != "actor" and b["kind"] != "actor":
                continue
            depths = tuple(min(a["max"][i], b["max"][i]) -
                           max(a["min"][i], b["min"][i]) for i in range(3))
            if all(depth > tolerance for depth in depths):
                findings.append({
                    "frame": frame["frame"],
                    "objects": [a["name"], b["name"]],
                    "depths": [round(x, 6) for x in depths],
                })
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path, help="JSON file of frame bounding boxes")
    parser.add_argument("--tolerance", type=float, default=0.001,
                        help="minimum overlap along every axis (default: 0.001)")
    parser.add_argument("--json", action="store_true", help="emit JSON findings")
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.scene.read_text(encoding="utf-8"))
        findings = check_scene(data, tolerance=args.tolerance)
    except (OSError, ValueError) as exc:
        print(f"FrameCheck input error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"findings": findings}, ensure_ascii=False, indent=2))
    elif findings:
        for issue in findings:
            print(f"frame {issue['frame']}: {issue['objects'][0]} overlaps "
                  f"{issue['objects'][1]} (depths {issue['depths']})")
    else:
        print("FrameCheck PASS: no AABB overlap exceeding tolerance")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())

