import math
import unittest

from profileproof import cut_volume, regular_polygon


class ProfileTests(unittest.TestCase):
    def test_original_issue(self):
        result = cut_volume(regular_polygon(8, 50, 22.5), (0, 10),
                            (45.194, 47.194, -5, 5, -10, 20))
        self.assertAlmostEqual(result["original"], 70710.67811865476, places=7)
        self.assertAlmostEqual(result["remaining"], 70610.68045609833, places=7)

    def test_shallow_slots(self):
        for n in (16, 32):
            apothem = 50 * math.cos(math.pi / n)
            result = cut_volume(regular_polygon(n, 50, 180 / n), (0, 10),
                                (apothem - .2, apothem + .2, -1, 1, -10, 20))
            self.assertAlmostEqual(result["removed"], 4)

    def test_partial_height_disjoint_and_cover(self):
        square = [(0, 0), (0, 2), (2, 2), (2, 0)]
        for box, expected in [
            ((1, 3, .5, 1.5, 1, 3), 2),
            ((2, 4, 0, 2, 0, 4), 0),
            ((-1, 3, -1, 3, 8, 9), 0),
            ((-1, 3, -1, 3, -1, 5), 16),
            ((1, 1, 0, 2, 0, 4), 0),
        ]:
            self.assertAlmostEqual(cut_volume(square, (0, 4), box)["removed"], expected)

    def test_invalid_profiles(self):
        bad = [[(0, 0), (1, 1), (0, 1), (1, 0)],
               [(0, 0), (0, 1), (0, 2)], [(float("nan"), 0), (1, 0), (0, 1)]]
        for points in bad:
            with self.assertRaises(ValueError):
                cut_volume(points, (0, 1), (0, 1, 0, 1, 0, 1))
