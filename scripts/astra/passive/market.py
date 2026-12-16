"""Passive route market. Policies see current offers and links, never future interventions."""

import hashlib
from dataclasses import dataclass
from functools import lru_cache
from math import comb

BUYERS = 8
N = 6
VALUE = 18
PRICE = 2
MAKE = 4
DIRECT = 3
POLICIES = ("rational", "bounded", "rule")
ARMS = (
    "never",
    "continuous",
    "retain",
    "remove",
    "port",
    "replace",
    "shock",
    "parity",
    "parity_remove",
    "ramp",
)
# price is a transfer to the seller, embodied work is a separate resource cost.


@dataclass(frozen=True)
class Rules:
    fee: int = 1
    maintain: int = 1
    setup: int = 5
    budget: int = 10
    lapse: float = 0.15
    ready: float = 0.65


def uniform(seed, t, kind, i, j):
    key = f"passive-v1/{seed}/{t}/{kind}/{i}/{j}".encode()
    return int.from_bytes(hashlib.blake2b(key, digest_size=8).digest(), "big") / 2**64


def binom(n, p):
    return [comb(n, j) * p**j * (1 - p) ** (n - j) for j in range(n + 1)]


def options(c, h, k, direct, service):
    # A direct transaction renews that one contact by use.
    for route in ("idle", "direct", "broker"):
        if route == "direct" and not direct or route == "broker" and not service:
            continue
        trade = route != "idle"
        effort = {"idle": 0, "direct": MAKE + DIRECT, "broker": MAKE + h}[route]
        used = int(route == "direct")
        for keep in range(used, k + 1):
            for build in range(int(k < N) + 1):
                cost = effort + (keep - used) * c.maintain + build * c.setup
                if cost > c.budget:
                    continue
                reward = int(trade) * (VALUE - PRICE) - cost - int(route == "broker") * c.fee
                probs = binom(k - keep, 1 - c.lapse)
                yield (
                    (route, keep, build, cost),
                    reward,
                    [(keep + build + j, p) for j, p in enumerate(probs)],
                )


@lru_cache(None)
def policy(c, h, kind):
    # h=-1 means no service. Belief: today's environment persists.
    tables = {}
    for k in range(N + 1):
        none = (1 - c.ready) ** k
        all_off = (1 - c.ready) ** N
        states = [
            (False, False, all_off),
            (False, h >= 0, none - all_off),
            (True, h >= 0, 1 - none),
        ]
        tables[k] = [(d, b, p, list(options(c, h, k, d, b))) for d, b, p in states if p > 0]
    v = [0.0] * (N + 1)
    choice = {}
    for _ in range(500):
        v2 = []
        for k, states in tables.items():
            total = 0.0
            for d, b, p, acts in states:

                def rank(a, v=v):
                    (route, keep, build, _), reward, trans = a
                    q = reward + 0.93 * sum(prob * v[j] for j, prob in trans)
                    # Break ties by maintaining existing links then favor direct exchange.
                    return (round(q, 9), keep, route == "direct", -build, q)

                if kind == "rule":

                    def preference(a, k=k):
                        route, keep, build, _ = a[0]
                        return (
                            route != "idle",
                            a[1] + (keep - int(route == "direct")) * c.maintain + build * c.setup,
                            route == "direct",
                            keep > 0,
                            build if not k else -build,
                            -keep,
                        )

                    best = max(acts, key=preference)
                else:
                    best = max(acts, key=rank)
                total += p * rank(best)[-1]
                choice[k, d, b] = best[0]
            v2.append(total)
        if (
            kind == "rule"
            or kind == "bounded"
            and _ == 1
            or max(abs(a - b) for a, b in zip(v, v2, strict=True)) < 1e-10
        ):
            return choice
        v = v2
    raise RuntimeError("Bellman iteration failed")


def offer(arm, t):
    if t < 21 or arm == "never" or (t >= 101 and arm in ("remove", "port", "parity_remove")):
        return -1
    if arm == "ramp":
        return DIRECT if t <= 40 or t > 100 else (1 if t <= 60 or t > 80 else 0)
    return DIRECT if arm.startswith("parity") or (t > 80 and arm != "continuous") else 0


@lru_cache(1024)
def tape(seed, t):
    def order(kind, i):
        return sorted(range(N), key=lambda j: uniform(seed, t, kind, i, j))

    return (
        [uniform(seed, t, "supply", 0, j) for j in range(N)],
        sorted(range(BUYERS), key=lambda i: uniform(seed, t, "shock", i, 0)),
        [
            (order("order", i), [uniform(seed, t, "lapse", i, j) for j in range(N)])
            for i in range(BUYERS)
        ],
    )


def simulate(seed, c, kind, arm):
    if arm not in ARMS or kind not in POLICIES:
        raise ValueError("Unknown arm or policy")
    links = [set(order[:2]) for order, _ in tape(seed, 0)[2]]
    history = [set() for i in links]
    previous = 0
    for t in range(1, 161):
        h = offer(arm, t)
        supply, order, events = tape(seed, t)
        available = {j for j, u in enumerate(supply) if u < c.ready}
        # One-period unrelated production outage, matched to previous routed count.
        outage = set(order[:previous]) if t == 101 and arm == "shock" else set()
        if arm == "port" and t == 101:
            for i, seen in enumerate(history):
                links[i].update(seen)
        rows = []
        for i, (priority, risks) in enumerate(events):
            start = links[i]
            live = start & available
            service = bool(available) and h >= 0
            if i in outage:
                route, keep, build, cost = policy(c, -1, kind)[len(start), False, False]
            else:
                route, keep, build, cost = policy(c, h, kind)[len(start), bool(live), service]
            pool = live if route == "direct" else available
            seller = next(j for j in priority if j in pool) if route != "idle" else None
            if route == "broker":
                history[i].add(seller)
            saved = sorted(
                start, key=lambda j: (j != seller or route != "direct", priority.index(j))
            )[:keep]
            new = next(j for j in priority if j not in start) if build else None
            lost = [j for j in sorted(start) if j not in saved and risks[j] < c.lapse]
            end = start.difference(lost)
            if build:
                end.add(new)
            links[i] = end
            made = int(seller is not None)
            fee = c.fee * int(route == "broker")
            sale = made * PRICE
            work = made * (MAKE + (DIRECT if route == "direct" else h))
            assert (
                cost
                == work + c.setup * build + c.maintain * (keep - int(route == "direct"))
                <= c.budget
            )
            assert not made or seller in available
            # Transfers balance. No credit limits or inter-period borrowing.
            welfare = VALUE * made - cost
            assert welfare == (welfare - sale - fee) + sale + fee
            rows.append(
                [
                    route,
                    seller,
                    sorted(start),
                    saved,
                    new,
                    lost,
                    sorted(end),
                    cost,
                    sale,
                    fee,
                    welfare,
                    sorted(history[i]),
                    int(bool(live)),
                ]
            )
        previous = sum(a[0] == "broker" for a in rows)
        yield {
            "t": t,
            "operator": None if h < 0 else int(t >= 101 and arm == "replace"),
            "handling": h,
            "available": sorted(available),
            "outage": sorted(outage),
            "agents": rows,
        }


FIELDS = [
    "route",
    "seller",
    "before",
    "protected",
    "new",
    "lapsed",
    "after",
    "effort",
    "sale",
    "fee",
    "welfare",
    "service_history",
    "direct_ready",
]
