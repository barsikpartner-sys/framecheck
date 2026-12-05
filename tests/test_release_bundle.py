"""Tests for the isolated, deterministic FrameCheck distribution."""

import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.build_release import FILES, PREFIX, make_bundle  # noqa: E402


class ReleaseBundleTests(unittest.TestCase):
    def test_allowlist_and_checksums(self):
        with tempfile.TemporaryDirectory() as tmp:
            bundle = make_bundle(Path(tmp) / "framecheck.zip")
            with zipfile.ZipFile(bundle) as archive:
                expected = {PREFIX + path for path in FILES} | {PREFIX + "SHA256SUMS"}
                self.assertEqual(set(archive.namelist()), expected)
                sums = archive.read(PREFIX + "SHA256SUMS").decode("utf-8").splitlines()
                self.assertEqual(len(sums), len(FILES))
                for relative, line in zip(FILES, sums):
                    digest, path = line.split("  ", 1)
                    self.assertEqual(path, relative)
                    self.assertEqual(hashlib.sha256(archive.read(PREFIX + relative)).hexdigest(), digest)
                self.assertIsNone(archive.testzip())

    def test_deterministic_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = make_bundle(Path(tmp) / "a.zip")
            second = make_bundle(Path(tmp) / "b.zip")
            self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_reject_output_inside_source(self):
        with self.assertRaises(ValueError):
            make_bundle(Path(__file__).resolve().parents[1] / "forbidden.zip")


if __name__ == "__main__":
    unittest.main()

