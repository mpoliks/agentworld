"""Cross-check draw accounting against an explicit placement of labelled tiles."""
import random
import unittest

from regions_inputs import supplies


def explicit(seed, pull):
    rng = random.Random(f"{seed}:ground")
    tiles = [(x, y) for x in range(28) for y in range(28)]
    inside = [t for t in tiles if min(t) >= 2 and max(t) <= 25]

    def distance(a, b):
        return max(abs(a[0]-b[0]), abs(a[1]-b[1]))

    centres = max((rng.sample(inside, 3) for _ in range(200)),
                  key=lambda p: min(distance(p[i], p[i-1]) for i in range(3)))
    rng.shuffle(tiles)
    sites = {}
    for i in range(70):
        if i < 45:
            centre = centres[0] if i % 2 else None
            record = dict(surface=rng.randint(1500, 4500), flow=3*rng.randint(90, 330),
                          deep=rng.randint(8000, 30000) if centre else 0)
        else:
            centre = {3: centres[2], 4: centres[1]}.get(i % 5)
            kind = ("stone", "clay", "fibre", "metal", "salt")[i % 5]
            record = {kind: rng.randint(2000, 5000) * (8 if centre else 1)}
        tile = tiles.pop()
        if rng.random() < pull and centre:
            scores = [(distance(t, centre) + rng.random()*28/6, t) for t in tiles]
            near = min(scores)[1]
            tiles.remove(near)
            tiles.insert(rng.randrange(len(tiles)), tile)
            tile = near
        sites[tile] = record
    return {k: sum(site.get(k, 0) for site in sites.values())
            for k in ("surface", "flow", "deep", "salt", "metal")}


class DevelopmentInputs(unittest.TestCase):
    def test_draws(self):
        for seed in range(1, 5):
            for pull in (0, 0.7):
                self.assertEqual(explicit(seed, pull), supplies(seed, pull))

    def test_scope(self):
        with self.assertRaises(ValueError):
            supplies(101, 0)


if __name__ == "__main__":
    unittest.main()
