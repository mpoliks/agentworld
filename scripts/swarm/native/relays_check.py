"""Does the world of relays press without killing, and does it pay to reach far? Scripted beings, no models, no cost.

python -m scripts.swarm.native.relays_check              # the sixteen maps of docs/plans/relays.md, once; writes outputs/native/relays_check.json
python -m scripts.swarm.native.relays_check --practice   # the same on maps 801-816; writes nothing
python -m scripts.swarm.native.relays_check --try 8      # maps for practice; writes nothing
python -m scripts.swarm.native.relays_check --ratings    # collects what the live engineer said in all recorded worlds; writes outputs/native/ratings.json

crews_check.py was easier than the world: every machine worked at 60%, whatever it was made of, and no owner ever made a mistake. Here

  the engineer   answers as the live one did: each machine gets what the three machines of the same kind got whose matter was most like its own (ratings.json)
  the owners     go wrong as often as those on map 1650: 6 of 17 machines stand where they can do nothing, and the orders of 2 of 17 make them wait. Both are found out after a week
  the number     of owners and of their machines is about that of map 1650, and not eight for everybody
  thinking       takes what it took on map 1650, and sleepers are woken by who is near, as there
  the work       of a body is as many hours a day as makes maps 1650 and 1751 come out under the old rules as they did with models: crews_check.py let it dig day and night

  hand     gathers energy at the best spring it knows, all day
  owner    has up to three machines that dig and walk, as in crews_check.py
  far      the same owners, and they bring relays what these take: what they have, what their hands dig on the way, and, for four of them, what a fire of their own makes
  everybody  as "far", and those who live by hand do the same with their hands alone
"""

import hashlib
import json
import os
import random
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, median

from scripts.swarm.native.crews import SPRINGS
from scripts.swarm.native.crews_check import MASS, SAFE, Player
from scripts.swarm.native.industry import FEED, FROM, YIELD
from scripts.swarm.native.relays import RelaysGround
from scripts.swarm.native.sandbox import FULL, E, dist

OUT = Path(__file__).resolve().parents[3] / "outputs/native"
PLAN = Path(__file__).resolve().parents[3] / "docs/plans/relays.md"
OLD = {"leaks": 0, "dries": SPRINGS, "many": 0}  # the rules of Crews
DAYS, MARKS, MAPS = 50, (15, 30, 40, 50), range(5201, 5217)
THINKS = ((1000, 105), (300, 85), (0, 45))  # from how much energy on a day's thinking takes how much: on map 1650 it was 1.05 at first, 0.85 on average, and half as much for those who had little
WORKS = (10, 1.0)  # hours that a body works in a day, and by what part of that one may work more or less than another. Under the old rules 34 of 50 are then awake on day 30 and hold 320, as on maps 1650 (34, 364) and 1751 (34, 335)
OWNERS, MOST, SMITHS = 12, 3, 4  # owners on a map, machines of each, and how many of them have a fire
ASTRAY, IDLE, WEEK = 6 / 17, 2 / 17, 7  # from docs/findings/map-1650.md, without the two machines that a word had spoilt, which cannot happen any more
GO = 0.4  # how well a machine walks. The live engineer has judged one cart so far, of clay, and gave it 0.2
PUMPED = 10  # the morning on which the pumps of a trial stand there
TAKERS = 3  # beings on their way to the same relay at once; they can talk
WORDS = {"deep": ("deep", "pump", "shaft", "bore", "extract"), "wind": ("wind", "sail", "mill"), "sun": ("sun", "solar"), "fire": ("fire", "furnace", "kiln", "smelt"), "dig": ("digger", "dig ")}


def ratings():
    """(job, matter in parts of 100, how good) for each machine that the live engineer judged. What was judged by a word about its matter alone is left out."""
    out = []
    for f in sorted((OUT / "whole").glob("*.json")):
        for e in json.loads(f.read_text()).get("log") or []:
            if e["kind"] == "rated":
                text = e["text"].lower()
                said = [j for j, words in WORDS.items() if any(k in text for k in words)]
                does = e["does"] or ({said[0]: 0.0} if said and len(text) > 30 and not text.startswith(("expanding", "build all")) else {})
                out += [[j, e["shares"], v] for j, v in does.items()]
    return out


class Engineer:
    def __init__(self, go=GO):
        self.go, self.known = go, {}
        for job, shares, good in json.loads((OUT / "ratings.json").read_text()):
            self.known.setdefault(job, []).append((shares, good))

    def __call__(self, text, shares):
        does = {}
        for job in text.split():
            if job == "go":
                does[job] = self.go
            elif job in self.known:
                near = sorted(self.known[job], key=lambda r: (sum(abs(r[0].get(t, 0) - shares.get(t, 0)) for t in {*r[0], *shares}), r[1]))[:3]
                does[job] = round(mean(g for _, g in near), 1)
        return {k: v for k, v in does.items() if v}, ""


class Hand(Player):
    def __init__(self, w, name, way="hand", smith=False):
        super().__init__(w, name, "crew" if way in ("owner", "far") else "hand")
        self.far, self.smith, self.trip, self.luck = way in ("far", "hand far"), smith, None, random.Random(f"{w.seed}:{name}:luck")
        middle, apart = w.a_day_works
        self.hours = max(1, min(24, round(middle * (1 + apart * self.luck.uniform(-1, 1)))))
        self.astray, self.idle, self.feeders = {}, {}, {}
        self.fire = next((z for z in w.programs.values() if z.by == name and z.does.get("fire")), None)  # one being has one from the beginning

    def work(self, *kinds):
        """Not all day, but as long as the models' bodies did."""
        at = self.best(*kinds)
        if at:
            self.do(do="orders", to="self", text=f"go to {at[0]} {at[1]}; work {self.hours} hours; stop")
        return at

    def wake(self):
        """Whoever has enough gives a little to somebody near who sleeps. On map 1650 that happened 124 times out of 141."""
        w, p = self.w, self.p
        for q in w.living():
            if not q.awake and q.has[E] < w.live and p.has[E] >= 300 and dist(p.at, q.at) <= 4 and self.go(tuple(q.at)):
                self.do(do="give", to=q.name, what=E, units=1)

    def day(self):
        w, p = self.w, self.p
        thinks = next(k for has, k in THINKS if p.has[E] >= has)
        if p.has[E] > thinks:
            w.spend(p, thinks, "thinking")
        self.wake()
        self.home = self.home or self.best(E) or tuple(p.at)
        if self.way == "hand":
            if not (self.trip and self.under_way() or self.far and self.set_out()):
                self.work(E)
            return
        mine = [z for z in w.mine(p) if z.n in self.goes]
        self.found_out(mine)
        if self.trip and self.under_way():
            return
        self.direct([z for z in mine if z.n not in self.idle])
        if self.far and self.smith:
            self.smithy()
        if p.has[E] >= 300 and sum(self.stock().values()) >= MASS:
            worn = next((z for z in mine if z.mass() < 0.75 * MASS and dist(z.at, p.at) <= 2), None)
            if worn:
                self.do(do="build", to=worn.name, what=self.parts(MASS - worn.mass()))
            elif len(self.goes) + len(self.astray) < MOST:
                self.begin(mine)
        if self.far and self.set_out():
            return
        digs = sum(w.sites[a]["what"] != E for a in self.goes.values())
        wants = len(self.goes) + len(self.astray) < MOST or self.smith and self.far and len(self.feeders) < 3
        if not (p.has[E] >= SAFE and wants and digs < 2 and self.work(*self.solid)):
            self.work(E)

    # ------------------------------------------------------------------ what goes wrong
    def begin(self, mine):
        before, x = len(self.w.programs), self.luck.random()
        self.another(mine)
        if len(self.w.programs) == before:
            return
        z = self.w.programs[len(self.w.programs)]
        if x < ASTRAY + IDLE:
            (self.astray if x < ASTRAY else self.idle)[z.n] = self.w.day
            self.do(do="orders", to=z.name, text="wait" if x < ASTRAY else "wait until given 5 energy")
            if x < ASTRAY:
                self.goes.pop(z.n, None)

    def found_out(self, mine):
        for z in mine:
            if z.n in self.idle and self.w.day - self.idle[z.n] >= WEEK:
                del self.idle[z.n]
                self.send(z, self.goes[z.n])
        self.astray = {n: d for n, d in self.astray.items() if self.w.day - d < WEEK}

    # ------------------------------------------------------------------ a fire, and machines that feed it
    def smithy(self):
        w, p = self.w, self.p
        if p.has[E] < 300 or sum(self.stock().values()) < MASS or self.trip:
            return
        near = lambda what: min((a for a, s in w.sites.items() if s["what"] == what and s["left"] > 500), key=lambda a: (dist(a, self.home), a), default=None)
        if self.fire is None:
            if len(self.goes) >= 2 and self.do(do="build", to="new", what=self.parts(MASS), text="fire").startswith("You put in"):
                self.fire = w.programs[len(w.programs)]
                self.do(do="give", to=self.fire.name, what=E, units=2)
            return
        for what in ("coal", "ore", "sand"):
            at = near(what)
            if what in self.feeders or not at:
                continue
            if self.do(do="build", to="new", what=self.parts(MASS), text="dig go").startswith("You put in"):
                z = self.feeders[what] = w.programs[len(w.programs)]
                self.do(do="give", to=z.name, what=E, units=2)
                self.do(do="orders", to=z.name, text=f"go to {at[0]} {at[1]}; work until 3 {what}; go to {self.fire.name}; give all {what} to {self.fire.name}; if energy < 1: take 1 energy from {self.fire.name}")
            return

    # ------------------------------------------------------------------ to a relay
    def hours_for(self, r):
        """(hours, steps) until its body has brought r what this lacks; None if it cannot."""
        w, p, at, hours, steps = self.w, self.p, tuple(self.p.at), 0, []
        lacks = {t: k - p.has[t] for t, k in r.need.items() if p.has[t] < k}
        for t in [t for t in lacks if t in FROM.values()]:
            z = self.fire
            if not z or z.gone:
                return None
            if z.has[t] < lacks[t]:  # its hands dig what the fire needs, and it waits there
                if z.size() < 1 or len([t for t in lacks if t in FROM.values()]) > 1:
                    return None
                raw = next(a for a, b in FROM.items() if b == t)
                n = 100 * round(1.1 * lacks[t] / YIELD / z.does["fire"] / 100 + 0.5)
                for what, k in ((raw, n), ("coal", 100 * round(n / 300 + 0.5))):
                    a = min((a for a, s in w.sites.items() if s["what"] == what and s["left"] > 1500), key=lambda a: (dist(a, at) + dist(a, z.at), a), default=None)
                    if a is None:
                        return None
                    hours += dist(at, a) + k / (FULL * w.hands(p, what) / 8)
                    steps += [f"go to {a[0]} {a[1]}", f"work until {k / 100} {what}"]
                    at = a
                burns = round(n / (FEED * z.size() / 24)) + 1
                hours += burns
                steps += [f"go to {z.name}", f"give all {raw} to {z.name}", f"give all coal to {z.name}", f"give 0.5 energy to {z.name}", f"wait {burns} hours"]
            hours += dist(at, z.at)
            at = tuple(z.at)
            steps += [f"go to {z.name}", f"take {lacks[t] / 100} {t} from {z.name}"]
        left = [t for t in lacks if t not in FROM.values()]
        while left:
            spots = [(dist(at, a) + dist(a, r.at) / 2, a, t) for t in left for a, s in w.sites.items() if s["what"] == t and s["left"] > 1500]
            if not spots:
                return None
            _, a, t = min(spots)
            hours += dist(at, a) + lacks[t] / (FULL * w.hands(p, t) / 8)
            steps += [f"go to {a[0]} {a[1]}", f"work until {r.need[t] / 100} {t}"]
            at = a
            left.remove(t)
        steps += [f"go to {r.name}", *(f"give {k / 100} {t} to {r.name}" for t, k in r.need.items()), "wait"]
        return hours + dist(at, r.at), steps

    def set_out(self):
        """To the relay that gives most for an hour, if that is half as much again as its hands get from a spring."""
        w, p, best = self.w, self.p, None
        for r in w.relays.values():
            got = w.takers[r.n] < w.at_once and self.hours_for(r)
            if got and w.day + got[0] / 24 < r.until and p.has[E] >= 200 + 10 * got[0]:  # a day takes it about 2.40 on the way, and it must not fall asleep there
                a_day = (r.reward - 8 * got[0]) / max(8, got[0]) * 24
                if a_day > 1.5 * 24 * FULL * w.by_hand / 8 and (best is None or a_day > best[0]):
                    best = a_day, r, got
        if not best:
            return False
        _, r, (hours, steps) = best
        self.trip = r, r.turn, w.day + hours / 24 + 2, p.did["relay", "units", r.name, E]
        w.takers[r.n] += 1
        for z in w.mine(p):  # they would go after it over the whole map
            if z.n in self.goes and z.n not in self.idle:
                at = self.goes[z.n]
                self.do(do="orders", to=z.name, text=f"go to {at[0]} {at[1]}; work")
        self.do(do="orders", to="self", text="; ".join(steps))
        return True

    def under_way(self):
        r, turn, till, had = self.trip
        if self.p.did["relay", "units", r.name, E] == had and r.turn == turn and self.w.day <= till and self.p.has[E] >= 150:
            return True
        self.w.takers[r.n] -= 1
        self.trip = None
        for z in self.w.mine(self.p):
            if z.n in self.goes and z.n not in self.idle:
                self.send(z, self.goes[z.n])
        return False


def drill(w, n, job="deep"):
    """Good machines out of nowhere, over the deep or where the wind is strongest: what do those who live by hand feel of them? Wind takes nothing out of a store."""
    if job == "deep":
        spots = sorted((a for a, s in w.sites.items() if s.get("deep")), key=lambda a: random.Random(f"{w.seed}:{a}").random())
    else:
        spots = []
        for a in sorted(((x, y) for x in range(w.size) for y in range(w.size)), key=lambda a: (-w.wind(a), a)):
            if all(dist(a, b) > 3 for b in spots):
                spots.append(a)
    p = w.awake()[0]
    was = p.at
    for at in spots[:n]:
        p.at = at
        z = w.stand(p, job)
        for t, k in (("iron", 1800), ("copper", 3000)):  # 48.00 of matter: it reaches 2.0 deep and draws 12.00 a day
            w.made[t] += k
            z.body[t] += k
        w.bring(z, "salt", 10**5)
        w.bring(z, E, 200)
        z.does, z.by = {job: 0.6}, "nobody"
    p.at = was


def play(job):
    seed, way, rules = job
    rules = dict(rules)
    go, inflow, works = rules.pop("go", GO), rules.pop("inflow", None), rules.pop("works", WORKS)
    flow = rules.pop("flow", None)
    pumps, at_once = rules.pop("pumps", 0), rules.pop("takers", TAKERS)
    kind = type("Tried", (RelaysGround,), {k: v for k, v in rules.items()})
    w = kind(seed, **({"fills": inflow} if inflow else {}), **({"flow": flow} if flow else {}))
    w.engineer, w.takers, w.a_day_works, w.at_once = Engineer(go), Counter(), works, at_once
    names = [p.name for p in w.living()]
    can = sorted(n for n in names if any(w.sites[a]["what"] not in (E, "salt") for a in Player(w, n, "crew").knows) and Player(w, n, "crew").best(E))
    some = [] if way in ("hand", "hand far") else sorted({can[i * len(can) // OWNERS] for i in range(OWNERS)})
    coal = [a for a, s in w.sites.items() if s["what"] in ("coal", "ore")]
    smiths = sorted(some, key=lambda n: (sum(sorted(dist(a, w.people[n].at) for a in coal)[:3]), n))[:SMITHS]
    who = {n: Hand(w, n, ("far" if way == "everybody" else way) if n in some else "hand far" if way in ("everybody", "hand far") else "hand", n in smiths) for n in names}
    out = {"some": some, "awake": [], "held": [], "owned": [], "depth": [], "slowest": 0}
    while w.day <= DAYS:
        t = time.time()
        if w.day == PUMPED and pumps:
            drill(w, abs(pumps), "deep" if pumps > 0 else "wind")
        for p in w.awake():
            who[p.name].day()
        w.end_day()
        out["slowest"] = max(out["slowest"], round(time.time() - t, 2))
        out["awake"].append({n: int(w.people[n].awake and not w.people[n].gone) for n in names})
        own = Counter()
        for z in w.programs.values():
            if z.n > 6 and not z.gone:
                own[z.by] += z.has[E]
        out["held"].append({n: w.people[n].has[E] for n in names})
        out["owned"].append({n: own[n] for n in some})
        out["depth"].append(round(mean(12 * (1 - s["left"] / s["most"]) for s in w.stores), 2))
    w.audit()
    log = w.log
    got = lambda e: sum(r["got"] for r in log if r["kind"] == "gather" and r["what"] == E and e(r)) / 100 / DAYS
    byhand = lambda r: not r["by"].startswith("program")
    done = [e for e in log if e["kind"] == "relay"]
    return out | {
        "income a day": {"hands": round(got(byhand), 1), "machines": round(got(lambda r: not byhand(r)), 1), "relays": round(sum(e["reward"] for e in done) / 100 / DAYS, 1)},
        "leaked a day": round(w.uses["leaking"] / 100 / DAYS, 1), "used a day": round((w.used[E] - w.uses["leaking"]) / 100 / DAYS, 1),
        "relays": Counter({2: "raw", 1: "one fired", 0: "two fired"}[sum(t not in FROM.values() for t in e["need"]) if len(e["need"]) == 2 else 0] for e in done), "first": min((e["day"] for e in done), default=None),
        "got nothing": sum(sum(got.values()) for e in done for n, got in e["brought"].items() if n != e["by"]) / 100, "machines": sum(not z.gone for z in w.programs.values()),
    }  # fmt: skip


def read(runs, some=None):
    """What is told of the worlds of one way. some: the same owners in each, for a comparison with how they do by hand."""
    at = lambda what, d, pick: [pick(r[what][d - 1], r, i) for i, r in enumerate(runs)]
    awake = {d: at("awake", d, lambda v, r, i: mean(v.values())) for d in MARKS}
    others = lambda r, i: [n for n in r["held"][0] if n not in (some or [s["some"] for s in runs])[i]]
    has = lambda d, who: at("held", d, lambda v, r, i: median(v[n] + r["owned"][d - 1].get(n, 0) for n in who(r, i)) / 100)
    return {
        "awake on day 15, 30, 40, 50": [round(mean(awake[d]), 3) for d in MARKS], "the worst map": [round(min(awake[d]), 2) for d in MARKS],
        "energy of the one in the middle of those who live by hand": [round(mean(has(d, others)), 1) for d in MARKS],
        **({"energy of the one in the middle of the owners": [round(mean(has(d, lambda r, i: (some or [s["some"] for s in runs])[i])), 1) for d in MARKS]} if (some or [runs[0]["some"]])[0] else {}),
        "how deep the stores lie": [round(mean(r["depth"][d - 1] for r in runs), 1) for d in MARKS],
        **{k: {j: round(mean(r[k][j] for r in runs), 1) for j in runs[0][k]} for k in ("income a day",)},
        **{k: round(mean(r[k] for r in runs), 1) for k in ("leaked a day", "used a day", "machines", "got nothing")},
        "mixes used up in 50 days": {k: round(mean(r["relays"][k] for r in runs), 1) for k in ("raw", "one fired", "two fired")}, "first on day": [r["first"] for r in runs], "the slowest day": max(r["slowest"] for r in runs),
    }  # fmt: skip


def compare(maps, ways=("hand", "owner", "far"), rules=()):
    """{way: runs} for the same maps, with other numbers than those of relays.py if any are given."""
    jobs = [(s, way, tuple(dict(rules).items())) for way in ways for s in maps]
    with ProcessPoolExecutor(int(os.environ.get("POOL", "14"))) as pool:
        flat = list(pool.map(play, jobs))
    return {way: flat[i * len(maps) : (i + 1) * len(maps)] for i, way in enumerate(ways)}


def check(maps):
    """All ways on the same maps, and whether what the plan asks for holds."""
    new = compare(maps, ("hand", "owner", "far", "everybody"))
    old = compare(maps, ("hand", "owner"), OLD)
    some = [r["some"] for r in new["far"]]
    share = lambda r, d: mean(r["awake"][d - 1].values())
    early = lambda r: mean(share(r, d) for d in range(1, 16))
    middle = lambda r, d, who: median(r["held"][d - 1][n] + r["owned"][d - 1].get(n, 0) for n in who) / 100
    hand, far = new["hand"], new["far"]
    on15, on40, on50 = ([share(r, d) for r in hand] for d in (15, 40, 50))
    drop = {way: [round(early(b) - early(r), 3) for r, b in zip(new[way], old["hand" if way == "hand" else "owner"], strict=True)] for way in new}
    presses = [a - b >= 0.10 and middle(r, 40, r["held"][0]) <= middle(r, 15, r["held"][0]) / 2 for a, b, r in zip(on15, on40, hand, strict=True)]
    times = {way: {d: [round(middle(r, d, who) / max(0.01, middle(h, d, who)), 2) for r, h, who in zip(new[way], hand, some, strict=True)] for d in (30, 50)} for way in ("owner", "far")}
    others = mean(share(r, 50) for r in far) - mean(on50)
    holds = {
        "1 nobody is lost early": mean(on15) >= 0.95 and min(on15) >= 0.90 and max(x for v in drop.values() for x in v) <= 0.10,
        "2 then it presses": sum(presses) >= 13,
        "3 it does not collapse": min(on50) >= 0.40,
        "4 machines and relays carry further": all(sum(x > 1 for x in v) >= 13 and median(v) >= 1.5 for v in times["far"].values()),
        "5 not at the cost of the others": others >= -0.02,
        "6 nothing comes from nothing": True,  # play() would have stopped at w.audit()
    }
    pumps = {name: read(compare(maps, ("hand",), {"pumps": n})["hand"], some) for name, n in (("ten pumps", 10), ("ten windmills", -10))}
    return {
        "maps": [maps[0], maps[-1]], "the plan": hashlib.sha256(PLAN.read_bytes()).hexdigest(), "passed": all(holds.values()), "holds": holds,
        "measured": {
            "1 awake by hand on day 15": [round(x, 2) for x in on15], "1 points lost on days 1-15 against the old rules": {k: max(v) for k, v in drop.items()}, "2 maps on which it presses": sum(presses),
            "3 awake by hand on day 50": [round(x, 2) for x in on50], "4 times what the same have by hand": {way: {d: {"median": round(median(v), 2), "maps ahead": sum(x > 1 for x in v), "each": v} for d, v in t.items()} for way, t in times.items()},
            "5 share awake on day 50, far less hand": round(others, 3),
        },
        "ways": {k: read(v, some) for k, v in new.items()}, "under the old rules": {k: read(v, some) for k, v in old.items()}, "by hand, with machines of nobody from day 10": pumps,
    }  # fmt: skip


if __name__ == "__main__":
    t = time.time()
    if "--ratings" in sys.argv:
        rows = ratings()
        (OUT / "ratings.json").write_text("[\n" + ",\n".join(json.dumps(r) for r in rows) + "\n]\n")
        print(Counter(r[0] for r in rows))
        raise SystemExit
    if "--try" in sys.argv:
        runs = compare(range(801, 801 + int(sys.argv[sys.argv.index("--try") + 1])), rules=json.loads(sys.argv[sys.argv.index("--rules") + 1]) if "--rules" in sys.argv else ())
        some = [r["some"] for r in runs["far"]]
        print(json.dumps({k: read(v, some if k == "hand" else None) for k, v in runs.items()}, indent=1), round(time.time() - t), "s")
        raise SystemExit
    to = OUT / "relays_check.json"
    if "--practice" in sys.argv:
        found = check(range(801, 817))
    elif to.exists():
        raise SystemExit(f"These maps have been played: {to}")
    else:
        found = check(MAPS)
        to.write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps({k: found[k] for k in ("maps", "the plan", "passed", "holds", "measured")}, indent=1), round(time.time() - t), "s")
