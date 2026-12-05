"""FrameCheck tests, independent of Blender and external packages."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from framecheck import check_scene, validate_scene  # noqa: E402


def scene(*objects):
    return {"frames": [{"frame": 1, "objects": list(objects)}]}


def box(name, kind, minimum=(0, 0, 0), maximum=(1, 1, 1)):
    return {"name": name, "kind": kind, "min": list(minimum), "max": list(maximum)}


class ValidationTests(unittest.TestCase):
    def test_empty_frames_rejected(self):
        with self.assertRaises(ValueError):
            validate_scene({"frames": []})

    def test_duplicate_frames_rejected(self):
        with self.assertRaises(ValueError):
            validate_scene({"frames": [{"frame": 1, "objects": []}, {"frame": 1, "objects": []}]})

    def test_duplicate_names_rejected(self):
        with self.assertRaises(ValueError):
            validate_scene(scene(box("a", "actor"), box("a", "actor")))

    def test_invalid_bounds_rejected(self):
        with self.assertRaises(ValueError):
            validate_scene(scene(box("a", "actor", (2, 0, 0), (1, 1, 1))))

    def test_invalid_coordinate_rejected(self):
        with self.assertRaises(ValueError):
            validate_scene(scene(box("a", "actor", (True, 0, 0))))

    def test_invalid_kind_rejected(self):
        with self.assertRaises(ValueError):
            validate_scene(scene(box("a", "camera")))

    def test_bad_tolerance_rejected(self):
        with self.assertRaises(ValueError):
            check_scene(scene(box("a", "actor")), float("nan"))

    def test_empty_objects_valid(self):
        self.assertEqual(check_scene({"frames": [{"frame": 1, "objects": []}]}), [])


class DetectionTests(unittest.TestCase):
    def test_actor_overlaps_obstacle(self):
        data = scene(box("character", "actor", (0, 0, 0), (2, 2, 2)),
                     box("wall", "obstacle", (1, 1, 1), (3, 3, 3)))
        findings = check_scene(data)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["frame"], 1)
        self.assertEqual(findings[0]["objects"], ["character", "wall"])
        self.assertEqual(findings[0]["depths"], [1.0, 1.0, 1.0])

    def test_touching_faces_not_collision(self):
        data = scene(box("character", "actor"), box("wall", "obstacle", (1, 0, 0), (2, 1, 1)))
        self.assertEqual(check_scene(data, tolerance=0), [])

    def test_disjoint_objects(self):
        data = scene(box("character", "actor"), box("wall", "obstacle", (2, 0, 0), (3, 1, 1)))
        self.assertEqual(check_scene(data), [])

    def test_obstacle_pairs_skipped(self):
        data = scene(box("a", "obstacle"), box("b", "obstacle"))
        self.assertEqual(check_scene(data), [])

    def test_actor_pairs_checked(self):
        data = scene(box("a", "actor"), box("b", "actor"))
        self.assertEqual(len(check_scene(data)), 1)

    def test_tolerance_threshold(self):
        data = scene(box("a", "actor"), box("b", "obstacle", (0.9995, 0, 0), (2, 1, 1)))
        self.assertEqual(check_scene(data, tolerance=0.001), [])
        self.assertEqual(len(check_scene(data, tolerance=0.0001)), 1)

    def test_reports_only_colliding_frames(self):
        data = {"frames": [
            {"frame": 1, "objects": [box("a", "actor"), box("b", "obstacle", (2, 0, 0), (3, 1, 1))]},
            {"frame": 2, "objects": [box("a", "actor"), box("b", "obstacle")]}
        ]}
        self.assertEqual([x["frame"] for x in check_scene(data)], [2])


class CLITests(unittest.TestCase):
    def run_cli(self, payload):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scene.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            return subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "framecheck.py"),
                                   str(path), "--json"], capture_output=True, text=True, check=False)

    def test_cli_pass(self):
        outcome = self.run_cli(scene(box("a", "actor")))
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        self.assertEqual(json.loads(outcome.stdout)["findings"], [])

    def test_cli_fails_on_overlap(self):
        outcome = self.run_cli(scene(box("a", "actor"), box("b", "obstacle")))
        self.assertEqual(outcome.returncode, 1, outcome.stderr)
        self.assertEqual(len(json.loads(outcome.stdout)["findings"]), 1)

    def test_cli_invalid_input(self):
        outcome = self.run_cli({"frames": []})
        self.assertEqual(outcome.returncode, 2)
        self.assertIn("input error", outcome.stderr)


if __name__ == "__main__":
    unittest.main()

