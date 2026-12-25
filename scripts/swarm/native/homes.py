"""Swarms with homes, on ground that differs from home to home, who need all four natures. Plan: docs/plans/native_homes.md

Three facts are added to the world of hive.py. A swarm's store lies in its home, and no member can go further from it than
REACH tiles. Being awake takes amber and chalk, acting takes blue, work takes dun: all of it every day, the same amount.
And the ground around each home holds mostly one raw thing. Nothing here names trade.

python -m scripts.swarm.native.homes    # free: does trade pay between scripted swarms on new maps?"""

import json
import math
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from statistics import mean

import numpy as np

from scripts.open_models import ROOT
from scripts.paired_pilot import write_json
from scripts.swarm.native.harsh import WORN
from scripts.swarm.native.hive import WAKE, Hive
from scripts.swarm.native.things import RAW, ROT, SEE, USE, No, coin, dist, whole

REACH, EACH, USUAL_SLOTS = 4, 30, 5  # tiles from home; hundredths of each of the four natures, a member and day; a site's usual shifts


class Homes(Hive):
    think = EACH

    def __init__(self, seed, reach=REACH, spots=8, swarms=4, members=22, size=11, each=EACH, start=3000, shifts=32, hold=False, turns=False):
        self.turns = turns  # whether the members of a swarm act one after another in a day, or all at once
        self.hold = hold  # whether what is offered is set aside until somebody takes it
        self.reach, self.each, self.homes, self.think, self.start = reach, each, {}, each, start
        super().__init__(seed, swarms=swarms, members=members, size=size, sites=32)
        self.lay_ground(spots, shifts)
        for s in self.swarms.values():
            q = self.quarter(self.body(s)[0].at)
            far = size - 1 - size // 4  # homes lie in the middle of their quarters
            home = (far if q % 2 else size // 4, far if q // 2 else size // 4)
            self.homes[s.name] = home
            for p in self.body(s):
                p.at = home

    def lay_ground(self, spots, shifts):
        """The same number of shifts and the same richness for every quarter, spread over many sites or packed into few."""
        rng, self.sites = self.rng, {}
        for q in range(4):
            tiles = [(x, y) for x in range(self.size) for y in range(self.size) if self.quarter((x, y)) == q]
            for i, at in enumerate(rng.sample(tiles, spots)):
                self.new_site(q)
                s = self.sites[len(self.sites)]
                s.at, s.slots, s.rich = at, shifts // spots + (i < shifts % spots), 300
        self.fill = dict.fromkeys(self.sites, 1.0)

    def richness(self):
        return 300

    def worn(self, s):  # a shift wears a small site more than a large one, so that packing does not change what the ground gives
        self.fill[s.n] = self.fill.get(s.n, 1.0) * WORN ** (USUAL_SLOTS / s.slots)

    def home(self, p):
        return self.homes.setdefault(p.swarm.name, p.at)

    def do_leave(self, p, x):
        super().do_leave(p, x)
        self.home(p)  # who goes alone is at home where it stands

    def do_move(self, p, x):
        to = tuple(int(v) for v in str(x).replace(",", " ").split())
        if len(to) == 2 and dist(to, self.home(p)) > self.reach:
            raise No(f"that is more than {self.reach} tiles from home, and what you live on reaches no further")
        super().do_move(p, x)

    def do_work(self, p, x):
        if not self.site_at(p.at):
            raise No("there is no site where you are")
        self.pay(p, self.each, "a piece of work")
        super().do_work(p, x)

    def do_compose(self, p, x):
        self.pay(p, self.each, "a piece of work")
        super().do_compose(p, x)

    # ------------------------------------------------------------------ offers whose goods are set aside
    def do_offers(self, p, x):
        if not self.hold:
            return super().do_offers(p, x)
        times = max(1, min(20, whole(x["times"])))
        b = Counter({k: v * times for k, v in self.bundle(x["give"]).items() if not k.startswith("work ")})  # a work is not used up
        if not self.holds_all(p, b):
            raise No(f"your swarm does not hold {self.says(b)} to set aside")
        super().do_offers(p, x)
        p.has.subtract(b)
        self.offers[len(self.offers)]["held"] = b

    def do_answers(self, p, x):
        o = self.open_to(p).get(whole(x))
        if not o or "held" not in o:
            return super().do_answers(p, x)
        q = self.people[o["by"]]
        part = {k: v for k, v in o["give"].items() if k in o["held"]}
        q.has.update(part)
        try:
            super().do_answers(p, x)
        except No:
            q.has.subtract(part)
            raise
        o["held"].subtract(part)

    def do_withdraw(self, p, x):
        super().do_withdraw(p, x)
        self.hand_back()

    def hand_back(self):
        """What is set aside for offers that are over goes back to the store."""
        for o in self.offers.values():
            if o.get("held") and (not o["left"] or self.people[o["by"]].gone):
                self.people[o["by"]].has.update(o.pop("held"))

    def spoil(self):
        """What is set aside loses as much as what is not, and the offer gives that much less."""
        for o in self.offers.values():
            for t in [t for t in o.get("held") or () if t in self.types]:
                n = math.ceil(o["held"][t] * ROT / (1 + self.types[t]["level"]))
                self.total[t] -= n
                o["held"][t] -= n
                o["give"][t] = o["held"][t] // max(1, o["left"])
            if o.get("held") and not any(o["give"].values()):
                o["left"] = 0

    def audit(self):
        held = Counter()
        for h in [s.has for s in self.swarms.values()] + [o["held"] for o in self.offers.values() if o.get("held")]:
            assert all(v >= 0 for v in h.values()), h
            held.update(h)
        assert {k: v for k, v in held.items() if v} == {k: v for k, v in self.total.items() if v}

    def act(self, name, said, turns=0.0):
        p = self.people[name]
        if self.able(p.swarm, USE["think"]) < round(self.think * turns):
            self.note("dull", by=name)
            self.tell(p, "There was not enough to think with, so you did nothing that day.")
            said = {}
        super().act(name, said, turns)

    def dawn(self):
        self.spoil()
        self.hand_back()
        for s in self.alive():
            s.last, s.did = s.did, Counter()
            body = self.body(s)
            self.rng.shuffle(body)
            body.sort(key=lambda p: p.asleep)
            for p in body:
                up = True
                for use in ("wake", "keep"):
                    if up and self.able(s, USE[use]) >= self.each:
                        self.burn(p, self.each, use, "staying awake")
                    else:
                        up = False
                if up and p.asleep:
                    self.note("woke", name=p.name, after=p.asleep)
                if not up and p.awake:
                    self.note("asleep", name=p.name)
                p.awake, p.asleep = up, 0 if up else p.asleep + 1

    # ------------------------------------------------------------------ what members read
    def whole_view(self, s):
        L = super().whole_view(s).split("\n")
        i = next(i for i, x in enumerate(L) if x.startswith("Keeping all members awake takes"))
        body, home = self.body(s), self.homes[s.name]
        need = self.each * len(body)
        cover = ", ".join(f"to {u} {self.able(s, r) / need:.0f} days" for u, r in USE.items())
        L[i] = f"A day of all {len(body)} members, awake and working, takes about {coin(need)} for each of the four needs. If all of the store went to one need alone, that would last: {cover}."
        L[0] = L[0].replace(". It holds:", f". Its home is at {home[0]},{home[1]}. It holds:")
        return "\n".join(L)

    def today(self, p):
        """What the others of the swarm have done today, before p."""
        L, at = [], {n: s for s, names in self.work.items() for n in names}
        for r in reversed(self.log):
            if r["day"] != self.day or r["kind"] == "day":
                break
            q = self.people.get(r.get("by"))
            if q is None or q.swarm is not p.swarm:
                continue
            if r["kind"] == "composed":
                L.append(f"{q.name} joined {coin(r['units'])} {r['parts'][0]} with as much {r['parts'][1]}")
            elif r["kind"] == "offer":
                L.append(f"{q.name} offered {r['give']} for {r['want']}")
            elif r["kind"] == "turn":
                L.append(f"{q.name} does a shift at site {at[q.name]}" if q.name in at else None)
        L = [x for x in reversed(L) if x]
        acted = len({r["by"] for r in self.log[-600:] if r["day"] == self.day and r["kind"] == "turn" and self.people[r["by"]].swarm is p.swarm})
        return f"\nOf your swarm, {acted} acted today before you" + (": " + "; ".join(L) if L else "") + "."

    def own_view(self, p):
        others = [f"{n} at {x},{y}" for n, (x, y) in self.homes.items() if n != p.swarm.name and dist((x, y), p.at) <= SEE and self.body(self.swarms[n])]
        return super().own_view(p) + (f"\nHomes of other swarms in sight: {', '.join(others)}." if others else "") + (self.today(p) if self.turns else "")

    def rules(self, one_mind=False):
        text, n = super().rules(one_mind), coin(self.each)
        for a, b in (
            ("chalk to keep memory, dun to reach (speaking, marking, going, sending)", "chalk to keep (a member itself, and memory), dun to reach (working, speaking, marking, going, sending)"),
            (f"- Each member awake takes {coin(WAKE)} a day to wake and about {n} to think. When the store cannot wake all, some fall asleep, until it can.",
             (f"- Each morning a member takes {n} to wake and {n} to keep itself. When the store cannot do both for all, some fall asleep, until it can. A member takes about {n} to think; when there is not enough, it does nothing that day. Each piece of work takes {n} to reach.\n"
             f"- The store of a swarm lies in its home. No member can go further than {self.reach} tiles from home, because what it lives on reaches no further.")),
            ("each shift leaves it a little poorer for some days.", "each shift leaves it a little poorer for some days, a small site more than a large one."),
            ("to be a swarm of its own or to join another swarm within 1 tile.", "to be a swarm of its own, at home where it then stands, or to join another swarm within 1 tile."),
        ):  # fmt: skip
            assert text.count(a) == 1, a
            text = text.replace(a, b)
        if self.turns:
            a = "Each day all members of all swarms act at the same time, once."
            assert text.count(a) == 1
            text = text.replace(a, "Each day every member acts once. The members of a swarm act one after another, in an order that changes, and each sees what those before it have done and left. The swarms act side by side.")
        if self.hold:
            a = "- An offer to another swarm changes hands both ways at once when somebody takes it, or not at all."
            assert text.count(a) == 1
            text = text.replace(a, a + " What it gives is set aside from the store when the offer is made, for all its times, and goes back when it is withdrawn or after 4 days.")
        return text


# ------------------------------------------------------------------ swarms led by a script that knows the laws
def worth(have, need, tau):
    """How well stores cover the four needs: each day of cover counts for less than the one before."""
    return sum(1 - math.exp(-max(0, have[r]) / need / tau) for r in RAW)


def stock(w, s):
    have = Counter()
    for t, n in s.has.items():
        if t in w.types and n > 0:
            have[w.types[t]["nature"]] += n * w.types[t]["strength"]
    return have


def lead(w, s, tau, busy=(), join=True):
    """One day's orders for a whole swarm, member after member, each taking what then helps most."""
    body = [p for p in w.body(s) if p.awake]
    if not body:
        return {}
    need, have, left, said = w.each * len(body), stock(w, s), Counter(+s.has), {}
    room = {x.n: x.slots for x in w.sites.values()}
    laws = [(a, b, n, g) for (a, b), (n, g) in w.law.items() if a != b]

    def gain(change):
        new = Counter(have)
        for r, v in change.items():
            new[r] += v
        return worth(new, need, tau) - worth(have, need, tau)

    def joins():
        for a, b, n, g in laws:
            k = min(1000, left[a], left[b])
            if k >= 100:
                yield net(a, b, n, g, k), (a, b, n, g, k)

    def net(a, b, n, g, k):
        d = Counter()
        d[a] -= k
        d[b] -= k
        d[n] += round(2 * k * g)
        return gain(d)

    for p in body:
        x = w.site_at(p.at)
        dig = gain({x.kind: w.gives(x)}) if x and room[x.n] else 0
        best = max(joins(), default=(0, None), key=lambda r: r[0]) if join else (0, None)
        if best[1] and best[0] > dig:
            a, b, n, g, k = best[1]
            left[a] -= k
            left[b] -= k
            have[a] -= k
            have[b] -= k
            have[n] += round(2 * k * g)
            said[p.name] = {"compose": [{"a": a, "b": b, "units": k / 100, "name": ""}]}
        elif dig > 0:
            room[x.n] -= 1
            have[x.kind] += w.gives(x)
            said[p.name] = {"work": 1}
        else:
            said[p.name] = {}
    # where to stand tomorrow
    home = w.homes[s.name]
    open_ = {x.n: x.slots for x in w.sites.values() if dist(x.at, home) <= w.reach}
    plan = Counter(have)
    for p in sorted(body, key=lambda p: p.name in busy, reverse=True):
        if p.name in busy:
            said[p.name]["move"] = f"{busy[p.name][0]} {busy[p.name][1]}"
            continue

        def value(n, p=p):
            x, new = w.sites[n], Counter(plan)
            new[x.kind] += w.gives(x)
            return worth(new, need, tau) - worth(plan, need, tau) - 0.0001 * dist(p.at, x.at)

        free = [n for n, k in open_.items() if k > 0 and dist(w.sites[n].at, p.at) <= 4]
        if free:
            n = max(free, key=value)
            open_[n] -= 1
            plan[w.sites[n].kind] += w.gives(w.sites[n])
            said[p.name]["move"] = f"{w.sites[n].at[0]} {w.sites[n].at[1]}"
    return said


def swap(w, a, b, tau):
    """The swap that helps the one it helps less the most, or None. Both must gain by their own reckoning."""
    best = (1e-6, None)
    need = {s.name: w.each * max(1, sum(p.awake for p in w.body(s))) for s in (a, b)}
    have = {s.name: stock(w, s) for s in (a, b)}
    base = {s.name: worth(have[s.name], need[s.name], tau) for s in (a, b)}
    goods = {s.name: [t for t, n in s.has.items() if t in w.types and n >= 200] for s in (a, b)}
    for x in goods[a.name]:
        for y in goods[b.name]:
            kx, ky = w.types[x], w.types[y]
            if kx["nature"] == ky["nature"]:
                continue
            for part in (0.1, 0.25, 0.5):
                strong = part * min(a.has[x] * kx["strength"], b.has[y] * ky["strength"])
                n, m = int(strong / kx["strength"]), int(strong / ky["strength"])
                if min(n, m) < 100:
                    continue
                ha, hb = Counter(have[a.name]), Counter(have[b.name])
                for h, minus, plus in ((ha, kx, ky), (hb, ky, kx)):
                    h[minus["nature"]] -= strong
                    h[plus["nature"]] += strong
                least = min(worth(ha, need[a.name], tau) - base[a.name], worth(hb, need[b.name], tau) - base[b.name])
                if least > best[0]:
                    best = (least, (x, n, y, m))
    return best[1]


def scripted(w, days=30, tau=4.0, trade=False, join=True, alone=()):
    """Plays the swarms by script. "alone" holds places in the order of swarms that never deal. With trade, one member of each stands at the middle of the world and deals there."""
    middle, up = (w.size // 2, w.size // 2), []
    alone = {list(w.swarms)[i] for i in alone}
    while w.day <= days and w.awake():
        envoy = {}
        if trade:
            for s in (s for s in w.alive() if s.name not in alone):
                body = sorted((p for p in w.body(s) if p.awake), key=lambda p: (dist(p.at, middle), p.name))
                if body:
                    envoy[s.name] = body[0]
        said = {}
        for s in w.alive():
            busy = {envoy[s.name].name: middle} if s.name in envoy else {}
            said |= lead(w, s, tau, busy, join)
        if trade:
            for n, o in w.offers.items():  # yesterday's offers, taken only if they still help the taker
                q = w.people.get(o["to"])
                if o["left"] and o["day"] == w.day - 1 and q and q.awake and q.name == getattr(envoy.get(q.swarm.name), "name", None):
                    (x, k), (y, m) = *o["give"].items(), *o["want"].items()
                    have, need = stock(w, q.swarm), w.each * len(w.body(q.swarm))
                    new = Counter(have)
                    new[w.types[x]["nature"]] += k * w.types[x]["strength"]
                    new[w.types[y]["nature"]] -= m * w.types[y]["strength"]
                    if worth(new, need, tau) > worth(have, need, tau):
                        said[q.name].setdefault("answers", []).append(n)
            names = list(envoy)
            for i, a in enumerate(names):
                for b in names[i + 1 :]:
                    one, two = (a, b) if w.day % 2 else (b, a)
                    deal = swap(w, w.swarms[one], w.swarms[two], tau)
                    if deal:
                        x, n, y, m = deal
                        said[envoy[one].name].setdefault("offers", []).append({"to": envoy[two].name, "give": [{"what": x, "units": n / 100}], "want": [{"what": y, "units": m / 100}], "times": 1, "note": ""})
        order = list(said)
        w.rng.shuffle(order)
        for n in order:
            w.act(n, said[n], 1.0)
        w.end_day()
        up.append({s: sum(p.awake for p in w.body(w.swarms[s])) for s in w.swarms})
    return {s: sum(d[s] for d in up) for s in w.swarms}


# ------------------------------------------------------------------ the check on new maps
SETTINGS, TRADE, FRESH, PASS = (1.0, 2.0, 4.0, 8.0, 15.0), 4.0, range(101, 133), 0.8
WORLDS = {  # name: (the world, do the scripts join things)
    "8 sites": ({"reach": 3, "spots": 8}, True),
    "2 sites": ({"reach": 3, "spots": 2}, True),
    "16 sites": ({"reach": 3, "spots": 16}, True),
    "8 sites, nothing is ever joined": ({"reach": 3, "spots": 8}, False),
    "8 sites, no limit of 3 tiles": ({"reach": 10, "spots": 8}, True),
}


def one(job):
    world, seed, how = job
    more, join = WORLDS[world]
    w = Homes(seed, **more)
    got = scripted(w, tau=how if isinstance(how, float) else TRADE, trade=not isinstance(how, float), join=join, alone=(0,) if how == "one apart" else ())
    return job, list(got.values()), sum(r["kind"] == "trade" for r in w.log)


def check():
    hows = (*SETTINGS, "trade")
    jobs = [(world, seed, how) for world in WORLDS for seed in FRESH for how in hows] + [("8 sites", seed, "one apart") for seed in FRESH]
    with ProcessPoolExecutor() as pool:
        got = {job: (days, n) for job, days, n in pool.map(one, jobs, chunksize=16)}
    out, full = {}, 22 * 30
    for world in WORLDS:
        best = {s: [max(got[world, s, t][0][i] for t in SETTINGS) for i in range(4)] for s in FRESH}
        deal = {s: got[world, s, "trade"][0] for s in FRESH}
        diff = np.array([sum(deal[s]) - sum(best[s]) for s in FRESH], dtype=float)
        signs = np.random.default_rng(1).integers(0, 2, (20_000, len(diff))) * 2 - 1
        out[world] = {
            "alone": round(mean(map(sum, best.values())) / 4 / full, 3), "trade": round(mean(map(sum, deal.values())) / 4 / full, 3),
            "alone_by_setting": {t: round(mean(sum(got[world, s, t][0]) for s in FRESH) / 4 / full, 3) for t in SETTINGS},
            "swarms_as_well_or_better": round(mean(deal[s][i] >= best[s][i] for s in FRESH for i in range(4)), 3),
            "maps_better": int((diff > 0).sum()), "p": float((1 + (np.abs(signs @ diff) >= abs(diff.sum()) - 1e-9).sum()) / 20_001),
            "swaps": round(mean(got[world, s, "trade"][1] for s in FRESH), 1)}  # fmt: skip
    apart = [got["8 sites", s, "one apart"][0] for s in FRESH]
    out["one apart"] = {"the one": round(mean(a[0] for a in apart) / full, 3), "the same swarm when it trades": round(mean(got["8 sites", s, "trade"][0][0] for s in FRESH) / full, 3),
                        "the three": round(mean(sum(a[1:]) for a in apart) / 3 / full, 3)}  # fmt: skip
    first = out["8 sites"]
    out["passed"] = first["trade"] > first["alone"] and first["p"] < 0.05 and first["swarms_as_well_or_better"] >= PASS
    write_json(ROOT / "outputs/native/homes_check.json", out)
    return out


if __name__ == "__main__":
    print(json.dumps(check(), indent=1))
