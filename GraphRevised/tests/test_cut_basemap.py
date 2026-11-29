"""The Map tab's land cut (explorer/wireframes/cut_basemap.py): offline, on tiny made-up shapes."""

import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "cut_basemap", Path(__file__).resolve().parents[1] / "explorer" / "wireframes" / "cut_basemap.py")
cb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cb)

BOX = (0.0, 0.0, 10.0, 10.0)


def feature(*rings):
    return {"geometry": {"type": "Polygon", "coordinates": [list(r) for r in rings]}}


class CutTests(unittest.TestCase):
    def test_a_ring_outside_the_box_is_dropped_and_one_crossing_it_is_clamped_to_its_edge(self):
        outside = [[20, 20], [21, 20], [21, 21], [20, 21], [20, 20]]
        crossing = [[5, 5], [15, 5], [15, 8], [5, 8], [5, 5]]
        rings = cb.cut({"features": [feature(outside), feature(crossing)]}, 0.001, BOX)
        self.assertEqual(len(rings), 1)
        self.assertEqual(max(x for x, _ in rings[0]), 10.0)  # the part beyond the box lies on its edge

    def test_simplify_keeps_the_corners_and_drops_points_on_a_straight_line(self):
        line = [(0, 0), (1, 0.0001), (2, 0), (2, 2), (0, 2), (0, 0)]
        kept = cb.simplify(line, 0.01)
        self.assertNotIn((1, 0.0001), kept)
        self.assertIn((2, 2), kept)

    def test_rings_smaller_than_the_tolerance_are_dropped(self):
        islet = [[1, 1], [1.001, 1], [1.001, 1.001], [1, 1.001], [1, 1]]
        self.assertEqual(cb.cut({"features": [feature(islet)]}, 0.01, BOX), [])


if __name__ == "__main__":
    unittest.main()
