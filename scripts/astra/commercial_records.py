"""Private handovers in scripted Orders. All fees are in coin per handover."""

import random
import sys
from collections import Counter, deque
from fractions import Fraction
from pathlib import Path

from scripts.astra.hiring_retry import base, game, order_for, run, schedule
from scripts.astra.hiring_turnover import ROLES, Participant

START = 1100000
T = 200
RULES = (
    "never",
    "voluntary",
    "withdraw",
    "mandatory",
    "triple",
    "placebo",
    "never_target",
    "voluntary_target",
)


def changes(i):
    roles = list(ROLES)
    random.Random(f"h6:records:roles:{i}").shuffle(roles)
    return {t: roles[j % 4] for j, t in enumerate(range(31, T + 1, 10))}


def commission(rule, t, rows):
    if not rows or rule == "never" or (rule == "withdraw" and t >= 101):
        return 0
    counts = Counter(r[1] for r in rows)
    value = sum(Fraction(9 * n, 10 * (n + 5)) for n in counts.values())
    cost = Fraction((30 + 3 * len(rows)) * (3 if rule == "triple" else 1), 100)
    return float(cost) if rule == "mandatory" or value > cost else 0


def handover(i, old, rows, t, rule):
    new = Participant(old.role, old.generation + 1, t)
    recent = [r for r in rows if t - 30 <= r[0] < t]
    fee = commission(rule, t, recent)
    delivered = 0
    if fee and rule != "placebo":
        for date, style, total, n in recent:
            if random.Random(f"h6:file:{i}:{old.role}:{date}").random() < 0.90:
                new.successes[style] += total
                new.observations[style] += n
                delivered += 1
    return new, len(recent), fee, delivered


def path(i, head, arm, simulate):
    rule = arm.removesuffix("_target")
    forced_dates = schedule(i, "records") if arm.endswith("_target") else set()
    people = {role: Participant(role) for role in ROLES}
    books = {role: deque(maxlen=30) for role in ROLES}
    entries = changes(i)
    for t in range(1, T + 1):
        seed = START + i * T + t - 1
        role = entries.get(t, "")
        n = fee = delivered = 0
        if role:
            people[role], n, fee, delivered = handover(i, people[role], books[role], t, rule)
            books[role].clear()
        buyer = people[game.BUYER]
        order = order_for(i, "records", buyer.generation)
        style = (
            "one"
            if t in forced_dates
            else base.strategy(order, buyer.successes, buyer.observations, seed)
        )
        helpers = [people[h] for h in game.HELPERS]
        prior = tuple(
            tuple(getattr(p, k)[style] for p in helpers) for k in ("successes", "observations")
        )
        row, (wins, bids) = simulate(head, seed, style, prior)
        buyer.successes[style] += row["buyer"]
        buyer.observations[style] += 1
        books[buyer.role].append((t, style, row["buyer"], 1))
        for p, w, k in zip(helpers, wins, bids, strict=True):
            if k:
                p.successes[style] += w
                p.observations[style] += k
                books[p.role].append((t, style, w, k))
        yield {
            "history": i,
            "head": head,
            "arm": arm,
            "t": t,
            "entrant": role,
            "available": n,
            "fee": fee,
            "delivered": delivered,
            "targeted": int(style == "one"),
            **row,
        }


if __name__ == "__main__":
    run(Path(sys.argv[1]), RULES, path)
