# FrameCheck — JSON AABB collision QA

A small, **dependency-free Python command-line tool** for checking collisions
between actors and obstacles in frame-by-frame axis-aligned bounding boxes
(AABBs), exported from 3D scenes.

FrameCheck is a standalone utility with a narrowly scoped source tree. It does not require or include any parent project.

## Requirements

Python 3.10 or newer. No Blender, plugins, cloud services, or paid API required.

## Try it

```bash
python3 framecheck.py examples/clean.json
# FrameCheck PASS: no AABB overlap exceeding tolerance

python3 framecheck.py examples/collision.json
# Reports overlap; exits with status 1

python3 framecheck.py examples/collision.json --json
```

The command expects a scene JSON file with a nonempty `frames` array.
Each frame has a unique positive `frame` integer and a list of `objects`.
Each object has a unique name within its frame, `kind` set to `actor` or
`obstacle`, plus `min` and `max` arrays of three finite numbers.

**Example input:**

```json
{
  "frames": [
    {"frame": 1, "objects": [
      {"name": "actor", "kind": "actor", "min": [0,0,0], "max": [2,2,2]},
      {"name": "wall", "kind": "obstacle", "min": [1,1,1], "max": [3,3,3]}
    ]}
  ]
}
```

Collision requires positive overlap in all three dimensions, strictly greater
than the `--tolerance` threshold (default: 0.001 units). Mere touching is
not flagged. Pairs of obstacles are skipped; every pair containing an actor is
checked. The tool reports every qualifying pair for every supplied frame.

## Exit codes

- `0` — no overlaps found;
- `1` — at least one overlap found;
- `2` — invalid JSON, invalid geometry, invalid tolerance, or file I/O error.

## Tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

The included GitHub Actions workflow runs the same standard-library tests.

## Honest limitations

- Bounding-box overlap is only a **conservative approximation** of mesh
  collision. Rotated objects and irregular shapes may produce false positives.
- No triangulated mesh intersection checks, Blender `.blend` parsing,
  physics simulation, or Android testing are included.
- Inputs must already contain world-space **axis-aligned** bounds using one
  consistent distance unit and coordinate system.
- FrameCheck does not check floor penetration, occlusion, material licenses, or
  whether a render looks correct.
- This tool does not collect user data or send any network requests.

## Integration

A future Blender exporter may feed world-space bounding boxes into this tool.
That exporter and end-to-end Blender test are **not yet implemented or verified**.

## Release and license

The files *inside this FrameCheck folder* are made available under the
[MIT License](LICENSE). This does **not** relicense any other material in the
parent repository. For a true public release, copy just this folder into a
**new, clean GitHub repository** with no private commit history, then review
the exact contents and test the installation independently.

Contributions are welcome when a public repository exists. Please report the
Python version, sample JSON (without private content), exact command, and
observed vs. expected result.

## Release archive`r`n`r`nThe maintainer can use `tools/build_release.py` to create a deterministic, checksummed source ZIP. The builder includes only its explicit allowlist of FrameCheck files. It does not include Git history or files outside this project.`r`n