"""Isolated copy of invention.play changing only production threshold and excess measure."""

import numpy as np


def play(pop, scene, arm, cut="intact", need=1):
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
    earnings = 100 * (units[:, None] >= need) - charges
    net = earnings.sum(axis=1)
    score = (
        np.broadcast_to(net[:, None], earnings.shape)
        if arm in ("team", "team_local", "dear")
        else earnings
    )
    # Sum rather than divide by three for team selection. Rankings are unchanged.
    scores = np.bincount(ids.ravel(), weights=score.ravel(), minlength=n * 24).reshape(n, 24)
    metrics = [
        net / 50,
        units >= need,
        np.maximum(0, units - need),
        info / 50,
        foreign,
        ones,
        writes,
    ]
    return scores, np.stack([v.reshape(n, m).mean(axis=1) for v in metrics], axis=1)
