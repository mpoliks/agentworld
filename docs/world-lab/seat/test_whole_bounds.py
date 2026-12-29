from fractions import Fraction as F
import unittest

from whole_bounds import bounds


def fixture():
    return dict.fromkeys(range(1201, 1209), (0, None, None))


class Bounds(unittest.TestCase):
    def test_empty_and_unknown(self):
        rows = fixture()
        self.assertIsNone(bounds(rows)["possible"])
        rows[1201] = None
        result = bounds(rows)
        self.assertTrue(result["undefined_possible"])
        self.assertIsNone(result["known"])
        self.assertEqual(result["possible"], (-1, 1))

    def test_equal_world_weights(self):
        rows = fixture()
        rows[1201] = 1, (0,0), (1,1)
        rows[1202] = 10, (6,6), (2,2)
        result = bounds(rows)
        self.assertEqual(result["known"], (F(3,10), F(3,10)))
        rows[1203] = None
        self.assertEqual(bounds(rows)["possible"], (F(-2,15), F(8,15)))

    def test_censoring(self):
        rows = fixture()
        rows[1201] = 4, (2,2), (0,1)
        self.assertEqual(bounds(rows)["known"], (F(-1,2), F(-1,4)))
        rows[1201] = 4, (2,2), None
        self.assertEqual(bounds(rows)["known"], (F(-1,2), F(1,2)))

    def test_reject(self):
        rows = fixture()
        for bad in [(0, None, (1,1)), (3, (2,1), None), (True, None, None)]:
            rows[1201] = bad
            with self.assertRaises(ValueError):
                bounds(rows)
        del rows[1201]
        with self.assertRaises(ValueError):
            bounds(rows)
