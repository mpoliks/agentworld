"""Post hoc B100 sensitivity from expiry. One claim per person, weighted draw."""

import json

from scripts.astra.duration.study import estimate, rng, simulate


def continuation(seed, cap):
    initial = rng(seed, 1, "draw").sample(range(8), 4)
    balances = [4 + 25 * (i in initial) for i in range(8)]
    receipts = 0
    for day in range(101, 201):
        lots = [i for i, b in enumerate(balances) for _ in range(int(b // 4))]
        draw = rng(seed, day, "draw")
        if cap:
            owners = []
            for _ in range(4):
                winner = draw.choice(lots)
                owners.append(winner)
                lots = [x for x in lots if x != winner]
            assert len(set(owners)) == 4
        else:
            owners = draw.sample(lots, 4)
        for i in owners:
            receipts += int(i in initial)
            balances[i] += 0.25
    assert sum(balances) == 232
    return receipts / 400


def run():
    paired = []
    for seed in range(1000, 1256):
        base = continuation(seed, False)
        assert base == simulate(seed, 100, "B")[0]["original"]
        paired.append((base, continuation(seed, True)))
    return {
        "standard": estimate([a for a, b in paired]),
        "cap": estimate([b for a, b in paired]),
        "difference": estimate([b - a for a, b in paired]),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
