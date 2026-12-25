"""One liquid lot = six units. Work costs are in units, kept separate."""

import csv
import sys
from pathlib import Path

import numpy as np

ARMS = (
    "free",
    "local",
    "full",
    "no_specialist",
    "no_coop",
    "reverse",
    "expensive",
    "good_receipt",
    "common",
    "perfect",
    "constant",
    "no_outage",
)
OPTIONS = ("unaided", "private", "receipt", "coop", "specialist")
PHASES = ("low", "medium", "high", "outage", "restored", "low_again")
RISK = (0.01, 0.08, 0.20, 0.20, 0.20, 0.01)


def offer(arm, phase):
    price = np.array([0, 0.06, 0.14, 0.18, 0.22])
    residual = np.array([1, 0.60, 0.25, 0.12, 0.04])
    risk = RISK[phase]
    if arm == "constant":
        risk = 0.2
    if arm == "perfect":
        risk = 0
    if arm == "expensive":
        price[3:] *= 2
    if arm == "good_receipt":
        residual[2] = 0.04
    if arm == "common":
        residual[:] = 1
    allowed = np.ones(5, dtype=bool)
    if arm == "free":
        allowed[1:] = False
    if arm == "local":
        allowed[3:] = False
    if arm == "no_coop":
        allowed[3] = False
    if arm == "no_specialist" or (phase == 3 and arm not in ("constant", "no_outage")):
        allowed[4] = False
    return price, risk * residual, allowed


def ranks(price, q, allowed):
    losses = np.stack(
        [price, price + 6 * 0.84375 * q, price + 6 * (0.84375 * q + 0.421875 * q * q)]
    )
    winners = []
    for mask in range(4):
        ok = allowed.copy()
        ok[3] &= not (mask & 1)
        ok[4] &= not (mask & 2)
        winners.append(np.argmin(np.where(ok, losses, np.inf), axis=1))
    return np.array(winners)


def choose(funded, cash, rank, reverse=False):
    tier = np.minimum(cash, 2)
    mask = np.zeros((len(funded), 1), dtype=int)
    for _ in range(2):
        pick = rank[mask, tier]
        c = ((pick == 3) & funded).sum(axis=1, keepdims=True) < 6
        s = ((pick == 4) & funded).sum(axis=1, keepdims=True) < 4
        c &= (mask & 1) == 0
        s &= (mask & 2) == 0
        if reverse:
            mask |= np.where(s, 2, c.astype(int))
        else:
            mask |= np.where(c, 1, 2 * s)
    return np.where(funded, rank[mask, tier], 0)


def schedules(seeds):
    pairs = []
    draws = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        pairs.append([rng.permutation(24) for _ in range(240)])
        draws.append(rng.random((240, 6, 12)))
    return np.asarray(pairs), np.asarray(draws)


def simulate(arm, pairs, draws):
    n = len(pairs)
    ix = np.arange(n)[:, None]
    bal = np.full((n, 24), 2, dtype=int)
    last = np.zeros((n, 2), dtype=bool)
    for t in range(240):
        if t % 40 == 0:
            price, q, allowed = offer(arm, t // 40)
            ranking = ranks(price, q, allowed)
            totals = {}
        a, b = pairs[:, t, :12], pairs[:, t, 12:]
        cash = bal[ix, b]
        funded = bal[ix, a] > 0
        pick = choose(funded, cash, ranking, arm == "reverse")
        paid = np.zeros_like(cash)
        owed = funded.copy()
        for j in range(3):
            done = owed & (draws[:, t, 2 * j] < 0.75) & (paid < cash + 1)
            paid += done
            owed &= ~done | (draws[:, t, 2 * j + 1] < q[pick])
        diff = paid - funded
        bal[ix, a] += diff
        bal[ix, b] -= diff
        assert bal.min() >= 0 and np.all(bal.sum(axis=1) == 48)
        counts = np.stack([((pick == i) & funded).sum(axis=1) for i in range(5)], axis=1)
        assert np.all(counts.sum(axis=1) == funded.sum(axis=1))
        active = counts[:, 3:] > 0
        assert np.all(~active | (counts[:, 3:] >= np.array([6, 4])))
        stats = {k: counts[:, j] for j, k in enumerate(OPTIONS)}
        stats.update(
            unfunded=(~funded).sum(axis=1),
            excess=6 * np.maximum(0, diff).sum(axis=1),
            unpaid=(diff < 0).sum(axis=1),
            cost=price[pick].sum(axis=1),
        )
        for k, v in stats.items():
            totals[k] = totals.get(k, 0) + v
        for j, name in enumerate(OPTIONS[3:]):
            for label, flag in [
                ("starts", active & ~last),
                ("exits", last & ~active),
                ("active", active),
            ]:
                key = name + "_" + label
                totals[key] = totals.get(key, 0) + flag[:, j]
        last = active
        yield t, stats, bal, totals


def summarize(totals, bal):
    result = {k: v / 4.8 for k, v in totals.items() if "_" not in k}
    for k, v in totals.items():
        if "_" in k:
            result[k] = v / 40 if k.endswith("active") else v
    result["shared"] = result["coop"] + result["specialist"]
    funded = 480 - totals["unfunded"]
    assert funded.min() > 0
    result["share_funded"] = 100 * (totals["coop"] + totals["specialist"]) / funded
    result["gini"] = (np.sort(bal, axis=1) * (2 * np.arange(24) - 23)).sum(axis=1) / (24 * 48)
    return result


def run(folder):
    pairs, draws = schedules(range(922100, 922612))
    outcomes = {}
    with (folder / "path.csv").open("x", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        for arm in ARMS:
            for t, stats, bal, totals in simulate(arm, pairs, draws):
                if arm == "full":
                    if not t:
                        writer.writerow(["round", *stats, *[f"cash{i}" for i in range(24)]])
                    writer.writerow([t + 1, *[v[0] for v in stats.values()], *(6 * bal[0])])
                if t % 40 == 39:
                    outcomes[arm, t // 40] = summarize(totals, bal)
    with (folder / "effects.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["arm", "phase", "metric", "mean", "se", "low", "high"])
        for i, phase in enumerate(PHASES):
            for arm in (*ARMS, "full-local", "full-no_outage", "full-free"):
                target, _, control = arm.partition("-")
                for k, v in outcomes[target, i].items():
                    d = v - outcomes[control, i][k] if control else v
                    m = d.mean()
                    se = d.std(ddof=1) / np.sqrt(len(d))
                    w.writerow(
                        [
                            arm,
                            phase,
                            k,
                            *[round(x, 8) for x in (m, se, m - 1.964617 * se, m + 1.964617 * se)],
                        ]
                    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
