"""A1. Run with Python 3, no dependencies."""
from random import Random
from statistics import mean, stdev


def launch(probability):
    return 3 * probability > 2


def settle(sailed, success, share):
    if not sailed:
        return 2, 2
    cargo = 6 * int(success)
    repayment = 3 if share and success else 0
    return cargo - repayment, repayment


def history(seed, rough):
    rng = Random(seed)
    rows = []
    for _ in range(64):
        clear = rng.random() < 0.5
        probability = 0.85 if clear and not rough else 0.35
        sailed = launch(probability)
        success = rng.random() < probability
        crew, owner = settle(sailed, success, True)
        gift = settle(sailed, success, False)
        assert crew + owner == sum(gift) == (6 * success if sailed else 4)
        rows.append((crew + owner - 4, crew - 2, owner - 2, crew < 2,
                     owner < 2, sailed, gift[0] - 2, gift[1] - 2))
    return tuple(map(mean, zip(*rows)))


if __name__ == "__main__":
    for rough in (False, True):
        sample = [history(seed, rough) for seed in range(51000, 51128)]
        if rough:
            assert all(not any(row) for row in sample)
        print("all rough" if rough else "mixed weather")
        for label, column in zip(("joint", "crew", "outfitter", "crew loss",
                                  "outfitter loss", "launch", "gift crew",
                                  "gift outfitter"), zip(*sample)):
            m = mean(column)
            half = 1.96 * stdev(column) / len(column)**0.5
            print(f"{label:16} {m: .5f}  [{m-half:.5f}, {m+half:.5f}]")
