"""Build a clean, deterministic FrameCheck release ZIP from a strict allowlist.

No Git history, unrelated projects, external assets or repository-only secrets.
Uses the Python standard library.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "v0.1.0"
PREFIX = f"framecheck-{VERSION}/"
FILES = (
    ".github/workflows/ci.yml",
    "LICENSE",
    "README.md",
    "examples/clean.json",
    "examples/collision.json",
    "framecheck.py",
    "tests/test_framecheck.py",
    "tests/test_release_bundle.py",
    "tools/build_release.py",
)
MAX_FILE_SIZE = 2 * 1024 * 1024
FIXED_TIME = (2026, 1, 1, 0, 0, 0)


def _entry(name: str) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(PREFIX + name, date_time=FIXED_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o644 << 16
    return info


def make_bundle(output: Path) -> Path:
    """Build reproducible bundle, rejecting unlisted or missing source files."""
    output = Path(output)
    if output.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("output must be outside the source project")
    output.parent.mkdir(parents=True, exist_ok=True)
    sums = []
    with zipfile.ZipFile(output, mode="w") as archive:
        for relative in FILES:
            path = ROOT / relative
            if not path.is_file() or path.is_symlink():
                raise ValueError(f"missing or unsafe release source: {relative}")
            if path.stat().st_size > MAX_FILE_SIZE:
                raise ValueError(f"release file too large: {relative}")
            data = path.read_bytes()
            archive.writestr(_entry(relative), data)
            sums.append(f"{hashlib.sha256(data).hexdigest()}  {relative}")
        archive.writestr(_entry("SHA256SUMS"), ("\n".join(sums) + "\n").encode("utf-8"))
    with zipfile.ZipFile(output, "r") as archive:
        if archive.testzip() is not None:
            raise ValueError("archive integrity test failed")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("dist") / f"framecheck-{VERSION}.zip")
    args = parser.parse_args()
    path = make_bundle(args.output)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    print(f"{path} sha256={digest}")


if __name__ == "__main__":
    main()

