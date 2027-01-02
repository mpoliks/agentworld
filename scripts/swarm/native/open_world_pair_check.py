"""Offline preflight assertions and exact paired design sensitivity. No model calls."""
import json
from itertools import product


def canonical(value):
    """Preserve key types, signed zero, container types and exact float values."""
    def typed(v):
        if isinstance(v, dict):
            body = sorted(((typed(k), typed(x)) for k, x in v.items()), key=lambda pair: json.dumps(pair[0]))
        elif isinstance(v, (list, tuple)):
            body = [typed(x) for x in v]
        elif isinstance(v, (set, frozenset)):
            body = sorted((typed(x) for x in v), key=json.dumps)
        elif isinstance(v, float):
            body = v.hex()
        else:
            body = v
        return type(v).__name__, body
    return json.dumps(typed(value), separators=(",", ":"), allow_nan=False).encode()


def fields(w):
    return {
        "grid": [w.biomes.at((x, y)) for x in range(w.size) for y in range(w.size)],
        "geography": (w.size, w.biomes.anchors, w.sites, w.of, w.stores, w.settlement_centers),
        "chemistry": (w.matter, w.world_recipes),
        "anomalies": [vars(a) for a in w.anomalies.values()],
        "relays": [vars(r) for r in w.relays.values()],
        "drift": w.regional_drifts,
        "people": [(k, p.at, p.has, p.memory, p.habit, w.temperaments[k]) for k, p in w.people.items()],
        "machines": [(z.by, z.at, z.has, z.body, z.does, z.lock) for z in w.programs.values()],
        "origin": (w.seed, w.initial_people, w.day),
    }


def check(a, b, seats_a, seats_b):
    if (getattr(a, "think_scale", 1.0), b.think_scale) != (1.0, 0.25):
        raise ValueError("arm order or exposure")
    if a.day != 1 or a.replace_dead or b.replace_dead or a.arrivals or b.arrivals:
        raise ValueError("initialization or replacement policy")
    if seats_a != seats_b or len(seats_a) != a.initial_people:
        raise ValueError("seats")
    left, right = fields(a), fields(b)
    for k in left:
        if canonical(left[k]) != canonical(right[k]):
            raise ValueError(k)


def check_arrivals(a, b):
    if a.day != b.day or canonical(a.arrivals) != canonical(b.arrivals):
        raise ValueError("arrival mismatch")


def power():
    import numpy as np

    for n in (4, 6, 8):
        k = int(0.025 * 2**n)
        if not k:
            print(n, "unattainable")
            continue
        masks = np.array(list(product([0, 1], repeat=n))[1:])
        weights = masks / masks.sum(axis=1, keepdims=True)
        draws = np.random.default_rng(571).normal(size=(40000, n))
        # A flip meets or exceeds the positive observed sum iff the flipped subset
        # has nonpositive total. Include the empty set and double for two tails.
        threshold = np.sort(-draws @ weights.T, axis=1)[:, -k]
        print(n, np.quantile(threshold, .8), [float((threshold < d).mean()) for d in (.5, 1, 1.5)])


if __name__ == "__main__":
    power()
