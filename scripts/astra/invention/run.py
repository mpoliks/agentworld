"""Finite instruction tables only. Internal prices in fiftieths."""

import json
import sys
from pathlib import Path

import numpy as np

ARMS = ("individual", "team", "individual_local", "team_local", "dear", "drift", "frozen")
CUTS = ("intact", "board", "inbox", "both", "all", "foreign")
LIMITS = np.array([4, 4, 4, 16, 16])
START = np.array([0, 3, 0, 0, 0])
METRICS = ("net", "productive", "excess", "cost", "foreign_reads", "foreign_ones", "writes")


def tape(streams, n):
    # Every partition is independent. Local actor IDs 0,1,2 index the shuffled team.
    def draw(r):
        members = r.permuted(np.broadcast_to(np.arange(24), (n, 24)), axis=1).reshape(-1, 3)
        order = r.permuted(np.broadcast_to(np.arange(6) % 3, (n * 8, 6)), axis=1)
        return members, order, r.random((n * 8, 6)) < 0.75

    return tuple(np.stack(x) for x in zip(*(draw(r) for r in streams), strict=True))


def mutations(streams):
    return np.stack([r.random((5, 24)) for r in streams]).transpose(1, 0, 2)


def play(pop, scene, arm, cut="intact"):
    members, order, success = scene
    if arm.endswith("_local") and cut != "all":
        cut = "both"
    price = 10 if arm == "dear" else 1
    n, m, _ = members.shape
    size = n * m
    ids = (members + 24 * np.arange(n)[:, None, None]).reshape(size, 3)
    rules = pop.reshape(-1, 5)[ids]
    order = order.reshape(size, 6)
    success = success.reshape(size, 6)
    x = np.arange(size)
    own = np.zeros((size, 3), dtype=int)
    charges = np.zeros_like(own)
    letters = np.zeros(size, dtype=int)
    board = letters.copy()
    author = np.full(size, -1)
    sender = author.copy()
    units = letters.copy()
    info = letters.copy()
    foreign = letters.copy()
    ones = letters.copy()
    writes = letters.copy()
    for t in range(6):
        a = order[:, t]
        src, act, dst, out, enable = rules[x, a].T
        other = ((src == 2) & (sender >= 0) & (sender != a)) | (
            (src == 3) & (author >= 0) & (author != a)
        )
        bit = np.where(
            src == 1, own[x, a], np.where(src == 2, letters, np.where(src == 3, board, 0))
        )
        if cut == "foreign":
            bit[other] = 0
        if cut in ("board", "both", "all"):
            bit[src == 3] = 0
        if cut in ("inbox", "both", "all"):
            bit[src == 2] = 0
        if cut == "all":
            bit[:] = 0
        foreign += other
        ones += other & (bit == 1)
        done = (((act >> bit) & 1) == 1) & success[:, t]
        idx = 2 * bit + done
        value = (out >> idx) & 1
        write = (((enable >> idx) & 1) == 1) & (dst != 0)
        own[x, a] = np.where(write & (dst == 1), value, own[x, a])
        letters = np.where(write & (dst == 2), value, 0)
        sender = np.where(write & (dst == 2), a, -1)
        board = np.where(write & (dst == 3), value, board)
        author = np.where(write & (dst == 3), a, author)
        work = price * ((src != 0).astype(int) + write)
        charges[x, a] += 50 * done + work
        units += done
        info += work
        writes += write
    earnings = 100 * (units[:, None] > 0) - charges
    net = earnings.sum(axis=1)
    score = (
        np.broadcast_to(net[:, None], earnings.shape)
        if arm in ("team", "team_local", "dear")
        else earnings
    )
    # Sum rather than divide by three for team selection. Rankings are unchanged.
    scores = np.bincount(ids.ravel(), weights=score.ravel(), minlength=n * 24).reshape(n, 24)
    metrics = [net / 50, units > 0, np.maximum(0, units - 1), info / 50, foreign, ones, writes]
    return scores, np.stack([v.reshape(n, m).mean(axis=1) for v in metrics], axis=1)


def update(pop, score, shocks, arm):
    if arm == "frozen":
        return pop
    peer, coin, change, field, value = shocks
    peer = (peer * 24).astype(int)
    i = np.arange(len(pop))[:, None]
    copy = coin < 0.5 if arm == "drift" else score[i, peer] > score
    new = np.where(copy[:, :, None], pop[i, peer], pop)
    f = (field * 5).astype(int)
    j = np.arange(24)
    new[i, j, f] = np.where(change < 0.15, (value * LIMITS[f]).astype(int), new[i, j, f])
    return new


def run(seeds, folder):
    streams = [np.random.default_rng(s) for s in seeds]
    pops = {a: np.broadcast_to(START, (len(seeds), 24, 5)).copy() for a in ARMS}
    for g in range(1, 161):
        scene = tape(streams, 6)
        changes = mutations(streams)
        for arm, pop in pops.items():
            score, _ = play(pop, scene, arm)
            pops[arm] = update(pop, score, changes, arm)
        if g % 40 == 0:
            checks = tape(streams, 24)
            results = {a: {c: play(pop, checks, a, c)[1] for c in CUTS} for a, pop in pops.items()}
            for a, r in results.items():
                assert np.allclose(
                    r["intact"][:, 0], 5 * r["intact"][:, 1] - r["intact"][:, 2] - r["intact"][:, 3]
                )
                if a.endswith("_local") or a == "frozen":
                    assert np.array_equal(r["intact"], r["foreign"])
            with (folder / f"{g}.npz").open("xb") as f:
                np.savez(
                    f, seeds=seeds, **{a: np.stack(list(r.values())) for a, r in results.items()}
                )
            with (folder / f"rules-{g}.json").open("x") as f:
                json.dump({a: p[0].tolist() for a, p in pops.items()}, f)
            print(g, flush=True)


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    folder.mkdir()
    run(list({"dev": range(923000, 923002), "held": range(923100, 923228)}[sys.argv[1]]), folder)
