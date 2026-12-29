"""Count RNG draws and compare initial endowments only for development maps 1–4.

Reference b6b8518, Regions.lay. No engine imports, actors, actions or outcomes.
The identity of a chosen tile does not affect the count of RNG draws.
"""
import json
from random import Random


def supplies(seed, pull):
    if seed not in range(1, 5) or pull not in (0, 0.7):
        raise ValueError("development conditions only")
    rng = Random(f"{seed}:ground")
    # Sampling three distinct centres from the inner 24 x 24 and shuffling
    # all 28 x 28 tiles consumes the same draws as sampling integer labels.
    for _ in range(200):
        rng.sample(range(24**2), 3)
    remaining = 28**2
    rng.shuffle(list(range(remaining)))

    def placement(regional):
        nonlocal remaining
        remaining -= 1
        if rng.random() < pull and regional:
            for _ in range(remaining):
                rng.random()
            rng.randrange(remaining)

    left = flow = deep = salt = metal = 0
    for i in range(45):
        # Python evaluates the assignment RHS before the indexed target.
        left += rng.randint(1500, 4500)
        flow += 3 * rng.randint(90, 330)
        if i % 2:
            deep += rng.randint(8000, 30000)
        placement(i % 2 == 1)
    for i in range(25):
        amount = rng.randint(2000, 5000)
        if i % 5 == 3:
            metal += 8 * amount
        if i % 5 == 4:
            salt += 8 * amount
        placement(i % 5 in (3, 4))
    return dict(surface=left, flow=flow, deep=deep, salt=salt, metal=metal)


def differences():
    result = {}
    for seed in range(1, 5):
        scattered, clustered = (supplies(seed, pull) for pull in (0, 0.7))
        result[seed] = {k: (clustered[k] - v) / 100 for k, v in scattered.items()}
    return result


if __name__ == "__main__":
    print(json.dumps(differences(), indent=2))
