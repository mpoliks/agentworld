import unittest

from debt_allocate import allocate
from debt_index import index


def flow(i, a, b, amount, asset="energy"):
    return index(dict(day=1+i, kind="give", by=a, to=b, what=asset, units=amount), i)


MOVES = [flow(0, "A", "B", 500), flow(1, "B", "A", 1500),
         flow(2, "A", "B", 800), flow(3, "A", "B", 300),
         flow(4, "A", "B", 300, "metal")]
OLD = ("old", 0, 500, [(1, 500)])


class Slices(unittest.TestCase):
    def test_partial(self):
        claims, left = allocate(MOVES, [OLD, ("new", 1, 1000, [(2, 800)])])
        self.assertEqual(claims["new"]["outstanding"], 200)
        self.assertIsNone(claims["new"]["cleared_at"])
        self.assertEqual(left[1], 0)
        self.assertEqual(left[3], 300)

    def test_later(self):
        claims, left = allocate(MOVES, [OLD, ("new", 1, 1000, [(2, 800), (3, 200)])])
        self.assertEqual(claims["new"]["cleared_at"], 3)
        self.assertEqual(left[3], 100)

    def test_invalid(self):
        for other in [OLD, ("a", 1, 1001, []), ("a", 1, 1000, [(0, 1)]),
                      ("a", 1, 1000, [(4, 1)]), ("a", 1, 1000, [(2, 800), (3, 201)]),
                      ("a", 1, 1000, [(2, 801)]), ("a", 2, 1, [(3, 1)]),
                      ("a", 1, True, []), ("a", 8, 1, [])]:
            with self.assertRaises(ValueError):
                allocate(MOVES, [OLD, other])
