"""Can trade pay on uneven ground? Scripted beings only, no models, no cost.

python -m scripts.swarm.native.regions_check    # about a minute; writes outputs/native/regions_check_2.json

alone    each fetches its own salt, or does without, and goes where it finds the best ground. For every map the best of eight ways, chosen in hindsight
trading  a quarter only dig salt, 15 in 100 only carry, the rest only gather energy; salt costs 0.50 energy at the pit and 0.90 at the door
Both know the whole map. So this shows whether trade can pay, not whether anybody will find that out. The plan: docs/plans/regions.md
"""

import json
import math
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

from scripts.swarm.native import regions as R
from scripts.swarm.native.sandbox import FAR, FULL, E, dist

THINK, DAYS = 35, 60
ALONE = [(stock, days, tie) for stock in (0, 6, 15, 30) for days in (3, 8) for tie in (0,)]  # salt fetched at a time; days looked ahead; how much it wants to stay near salt


def worth(w, p, at, what, others, days=4):
    """What the next days bring there, the way included."""
    s, gain, L = w.sites[at], 0, w.sites[at]["left"] / (1 + others)
    pieces = days * 3 - math.ceil(dist(p.at, at) / w.stride)
    for i in range(max(0, pieces)):
        n = min(L, FULL * (0.25 + 0.75 * min(1, L / 3000)) * w.hands(p, what))
        gain, L = gain + n, L - n + s["flow"] / (1 + others) / 3
    return gain


def go(w, p, at):
    """As far as today allows; True if it is there."""
    while p.at != at and p.works > 0 and p.gone_today < FAR:
        d = dist(p.at, at)
        step = min(d, w.stride)
        to = [round(a + (z - a) * step / d) for a, z in zip(p.at, at, strict=True)]
        if not w.act(p.name, {"do": "move", "to": f"{to[0]} {to[1]}"}).startswith("You are"):
            break
    return p.at == at


def dig(w, p, what, goal, days=4, tie=0):
    taken = Counter(g for n, g in goal.items() if n != p.name)
    salt = [a for a, s in w.sites.items() if s["what"] == "salt"] if tie else []
    at = max((a for a, s in w.sites.items() if s["what"] == what), key=lambda a: (worth(w, p, a, what, taken[a], days) - tie * min((dist(a, s) for s in salt), default=0), a))
    goal[p.name] = at
    if go(w, p, at):
        while p.works > 0 and w.act(p.name, {"do": "gather"}).startswith("You gathered"):
            pass


def swap(w, a, b, what, n, price):
    """a gives n of what, b pays in energy. Both are awake and can do it, or neither does; what changed hands is read from what they hold."""
    pay = max(1, round(n * price))
    if n >= 10 and a.awake and b.awake and b.has[E] >= pay + 150 and a.has[what] >= n and dist(a.at, b.at) <= 2:
        before = b.has[what], a.has[E]
        w.act(a.name, {"do": "give", "to": b.name, "what": what, "units": n / 100})
        w.act(b.name, {"do": "give", "to": a.name, "what": E, "units": pay / 100})
        w.swaps["whole" if b.has[what] > before[0] and a.has[E] > before[1] else "one-sided"] += 1


def alone(w, m, plan):
    stock, days, tie = plan
    for p in w.awake():
        have, mode = p.has["salt"], m["mode"].get(p.name, "salt") if stock else E
        if mode == "salt" and have >= stock * 100:
            mode = E
        elif stock and mode == E and have < w.salt:
            mode = "salt"
        if mode == "salt" and p.has[E] < 300:
            mode = E  # first of all it has to live
        m["mode"][p.name] = mode
        dig(w, p, mode, m["goal"], days, tie)


def trading(w, m, plan):
    diggers, carriers, buy, sell, hold = plan
    if not m["role"]:
        salt = [a for a, s in w.sites.items() if s["what"] == "salt"]
        near = sorted(w.living(), key=lambda p: min(dist(p.at, a) for a in salt))
        n, c = round(len(near) * diggers), round(len(near) * carriers)
        m["role"] = {p.name: "salt" if i < n else "carry" if i < n + c else E for i, p in enumerate(near)}
    roles, up = m["role"], w.awake()
    for p in up:
        if roles[p.name] != "carry":
            dig(w, p, roles[p.name] if roles[p.name] != "salt" or p.has[E] > 200 else E, m["goal"])
    full = [q for q in up if roles[q.name] == "salt"]
    want = [q for q in up if roles[q.name] == E]
    told = {}
    for p in sorted((p for p in up if roles[p.name] == "carry"), key=lambda p: p.name):
        for _ in range(4):
            days = lambda q: 0.3 + math.ceil(dist(p.at, q.at) / w.stride) / 3  # noqa: B023
            short = [(min(hold * 100 - q.has["salt"], (q.has[E] - 200) / sell, p.has["salt"]) / days(q), q.name) for q in want if q.name not in told]
            stock = [(min(q.has["salt"], (p.has[E] - 200) / buy) / days(q), q.name) for q in full if q.name not in told]
            loaded = p.has["salt"] > 300 and (m["out"].get(p.name) or p.has["salt"] > 2500 or max(stock, default=(0,))[0] < 200)
            m["out"][p.name] = loaded
            best = max(short if loaded else stock, default=(0, None))
            if best[0] <= 5:
                break
            q = w.people[best[1]]
            told[q.name] = p.name
            if dist(p.at, q.at) > 2 and not go(w, p, q.at) and dist(p.at, q.at) > 2:
                break
            if loaded:
                swap(w, p, q, "salt", int(min(hold * 100 - q.has["salt"], (q.has[E] - 200) / sell, p.has["salt"])), sell)
            else:
                swap(w, q, p, "salt", int(min(q.has["salt"], (p.has[E] - 200) / buy)), buy)


def one(job):
    how, plan, seed, more = job
    w, m = R.Regions(seed, **more), {"mode": {}, "goal": {}, "role": {}, "out": {}}
    held, w.swaps = [], Counter()
    while w.day <= DAYS:
        for p in w.awake():
            if p.has[E] > THINK:
                w.spend(p, THINK, "thinking")
        (alone if how == "alone" else trading)(w, m, plan)
        w.end_day()
        held.append((len(w.awake()), sum(p.has[E] for p in w.living()) / 100))
    n = len(w.people)
    by = {r: round(mean([w.people[k].has[E] / 100 * (not w.people[k].gone) for k in w.people if m["role"].get(k) == r] or [0]), 1) for r in ("salt", "carry", E)} if how == "trading" else {}
    leak = sum(e["lost"] for e in w.log if e["kind"] == "gather") / max(1, sum(e["got"] + e["lost"] for e in w.log if e["kind"] == "gather" and e["what"] == E))
    got = sum(e["got"] for e in w.log if e["kind"] == "gather" and e["what"] == E) / 100
    return {"how": how, "plan": plan, "seed": seed, "awake": sum(a for a, _ in held) / DAYS / n, "last": held[-1][0] / n, "held": held[-1][1] / n, "gathered": got / n / DAYS, "leak": leak, "by": by, "one-sided": w.swaps["one-sided"], "swaps": w.swaps["whole"]}


PLAN = (0.25, 0.15, 0.5, 0.9, 12)  # shares who dig and who carry; the two prices; salt held at most
MAPS = range(117, 133)  # 101 to 116 were used by the first check, at b6b8518
WORLDS = {"regions": {"pull": 0.7}, "no regions": {"pull": 0}, "regions, hands always the same": {"pull": 0.7, "raw": 1}}


def flip(x, rounds=20000):
    """How often chance alone, by turning signs, brings a mean at least as far from 0."""
    rng = random.Random(1)
    return sum(abs(sum(v * rng.choice((-1, 1)) for v in x)) >= abs(sum(x)) for _ in range(rounds)) / rounds


def check(maps=MAPS):
    jobs = [(h, p, s, more) for more in WORLDS.values() for s in maps for h, p in [*(("alone", p) for p in ALONE), ("trading", PLAN)]]
    with ProcessPoolExecutor(4) as pool:
        got = list(pool.map(one, jobs, chunksize=4))
    out, gain = {}, {}
    for name, more in WORLDS.items():
        mine = [r for j, r in zip(jobs, got, strict=True) if j[3] == more]
        solo = [max((r for r in mine if r["seed"] == s and r["how"] == "alone"), key=lambda r: r["gathered"]) for s in maps]
        deal = [r for r in mine if r["how"] == "trading"]
        gain[name] = [d["gathered"] - a["gathered"] for d, a in zip(deal, solo, strict=True)]
        out[name] = {
            **{n: {k: round(mean(r[k] for r in v), 2) for k in ("gathered", "awake", "last", "held")} for n, v in (("alone", solo), ("trading", deal))},
            "held by role": {k: round(mean(r["by"][k] for r in deal), 1) for k in deal[0]["by"]},
            "trading better on": sum(g > 0 for g in gain[name]),
            "maps": len(solo),
            "p": flip(gain[name]),
            "swaps": sum(r["swaps"] for r in deal),
            "one-sided": sum(r["one-sided"] for r in deal),
        }
    more = [a - b for a, b in zip(gain["regions"], gain["no regions"], strict=True)]
    out["gain with regions minus gain without"] = {"mean": round(mean(more), 2), "larger on": sum(m > 0 for m in more), "p": flip(more)}
    return out


if __name__ == "__main__":
    out = check()
    Path(__file__).resolve().parents[3].joinpath("outputs/native/regions_check_2.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
