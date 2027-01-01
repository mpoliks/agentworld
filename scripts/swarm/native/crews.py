"""A world that moves: every body does one thing an hour, machines can walk, and one being can direct many of them with a few words.

On map 1600 an agent did six things in a day and mostly stood where it had stood the day before. A day held three pieces of work, and a machine did one thing a night, where it stood.
Here the hour is the unit for everybody. A machine goes through the orders that it was given (orders.py), hour by hour, until it is told otherwise, and so does a being's own
body while its mind rests. What hands and machines bring in a day is about what it was. Nothing depends on how many beings take part. The plan: docs/plans/crews.md
"""

import math
import random
import re
from collections import Counter

from scripts.swarm.native import engineer as eng
from scripts.swarm.native.anything import BY_ITSELF, DIG, HELPS, HOLDS, NEW
from scripts.swarm.native.bare_hands import BareGround, BareHands
from scripts.swarm.native.industry import DEEP, FEED, FROM, HEAT, LOOK, YIELD
from scripts.swarm.native.live import CHOICE, DAY, MOMENT
from scripts.swarm.native.orders import STEPS, read, told
from scripts.swarm.native.regions import KEEPS
from scripts.swarm.native.sandbox import (
    BODY,
    FULL,
    GATHER,
    REACH,
    RUB,
    SEE,
    STEP,
    TEXT,
    WEAR,
    E,
    Ground,
    No,
    Sandbox,
    coin,
    dist,
    units,
)
from scripts.swarm.native.weapons import HAND, TARGETS
from scripts.swarm.native.written import Softer

JOBS = {**{k: v for k, v in eng.JOBS.items() if k != "remember"}, "go": "gets itself from place to place over the ground, with what it carries"}
SHIFT = 8  # hours of a being's body that do what a piece of work did
FITS, TIRES = 400, 5  # matter that practised hands fit into a machine in an hour, and the energy it takes
PACE, WEIGHT = 3, 6000  # tiles in an hour for a machine that could not be better and carries nothing; what a being weighs, who goes one tile in an hour
AT_ONCE, LONG = 6, 12  # tiles that one act of moving goes at most, and hours that one act of work takes at most
FREE_STEPS = 12  # steps that take no time, in one hour
SCRAP = 50  # a machine with less matter falls to pieces
NO_WORK = "it is not made for work of its own"
LEAKS = "most of what it brings up leaks away"
ALIKE = 10  # machines that one act can build alike
BY_HAND = 0.3  # what part of the most hands get of energy. Springs are richer here, and hands work all day; with this they lay by about what they did in the last world
SPRINGS, FILLS = 8, 90000  # how deep a store lies when its springs are dry; what would flow into all stores in a day if they were empty, for 50 beings
RELAY_TIER1 = (
    ({"ore": 400, "salt": 400}, 2400),
    ({"copper": 400, "sand": 400}, 2400),
    ({"coal": 400, "clay": 400}, 2400),
    ({"copper": 400, "fibre": 400}, 2400),
    ({"ore": 400, "stone": 400}, 2400),
    ({"sand": 400, "salt": 400}, 2400),
)
RELAY_TIER2 = (
    ({"iron": 300, "salt": 400}, 4800),
    ({"glass": 300, "copper": 400}, 4800),
    ({"iron": 300, "coal": 400}, 4800),
    ({"glass": 300, "clay": 400}, 4800),
)
V2_DEFAULTS = {
    "leak_rate": 0.03,
    "being_buffer": 1000,
    "machine_buffer": 500,
    "ground_buffer": 0,
    "spring_depth": 6,
    "fills": 90000,
    "n_relays": 4,
    "relay_rotate_days": 10,
    "relay_payout_scale": 1.0,
}
STRUCK = CHOICE.replace("to you by name while you were thinking.", "to you by name while you were thinking, or somebody uses force against you.")


class Relay:
    """A fixed world intake station (Agentic Economy v2). Accepts matter mixes and pays energy directly to the finisher (P3-Direct)."""

    kind, gone, guard, mail = "relay", False, 0, ()

    def __init__(self, rid, at, schedule, rotate_days=10, payout_scale=1.0):
        self.id, self.name, self.at = rid, f"relay {rid}", tuple(at)
        self.has = Counter()
        self.schedule = list(schedule)
        self.rotate_days = max(1, int(rotate_days))
        self.payout_scale = max(0.0, float(payout_scale))
        self.need, self.reward, self.rotates_day = {}, 0, self.rotate_days + 1
        self.sync(1)

    def sync(self, day):
        period = max(0, (day - 1) // self.rotate_days)
        need, base_reward = self.schedule[period % len(self.schedule)]
        self.need = dict(need)
        self.reward = round(base_reward * self.payout_scale)
        self.rotates_day = (period + 1) * self.rotate_days + 1

    def snapshot(self):
        return {
            "id": self.id,
            "x": self.at[0],
            "y": self.at[1],
            "need": dict(self.need),
            "store": {t: n for t, n in self.has.items() if n > 0},
            "reward": self.reward,
            "rotates_day": self.rotates_day,
        }

DEEDS = {"gather": (0, 2), "take": (0, 1), "give": (0, 1), "picked up": (0,), "build": (0, 1), "smelt": (0,), "burn": ()}  # which parts of the key of a count are told to whoever a body listens to

class Idle(Exception):
    """Nothing more can be done in this hour, and the step stays as it is."""


class Mover(Softer):
    """A machine of any size. What it gets done is in proportion to its matter."""

    orders, step, count, pace, todo, giver, given, trouble, later, lent_on, boss = None, 0, 0, 0.0, None, None, None, "", (), (0, 0), None
    wrong_at = -1  # the step at which the trouble was
    did = None  # Counter: what it has done on orders since it was built

    def powers(self):
        return dict(self.does) if self.body else {}

    def power(self, kind):
        return self.does.get(kind, 0) * self.fill() if self.body else 0

    def mass(self):
        return sum(self.body.values())

    def size(self):
        return min(10, self.mass() / BODY)

    def strength(self):
        return min(10, math.ceil(self.mass() / BODY))


class Crew:
    works, jobs, ahead, by_hand = Mover, JOBS, 4, BY_HAND
    fit, weary, helping = FITS, TIRES, DAY  # what was counted in pieces of work is counted in hours
    blows_land = True  # force takes effect when it is used, and not in the night
    weapon = None  # (text, shares, is it held) -> ({reach, beings, machines, guard}, why). Without one a weapon is as strong against everything, at arm's length.
    hour = 0.0

    def __init__(self, *a, v2=False, leak_rate=None, being_buffer=None, machine_buffer=None, ground_buffer=None, spring_depth=None, n_relays=None, relay_rotate_days=None, relay_payout_scale=None, **k):
        self.clock, self.part, self.tally, self.path, self.crowd, self.arms = 0, {}, {}, {}, {}, {}
        self.relays = {}
        cfg = dict(V2_DEFAULTS) if v2 else {}
        self.leak_rate = float(cfg.get("leak_rate", 0.0) if leak_rate is None else leak_rate)
        self.being_buffer = int(cfg.get("being_buffer", 1000) if being_buffer is None else being_buffer)
        self.machine_buffer = int(cfg.get("machine_buffer", 500) if machine_buffer is None else machine_buffer)
        self.ground_buffer = int(cfg.get("ground_buffer", 0) if ground_buffer is None else ground_buffer)
        self.spring_depth = float(cfg.get("spring_depth", SPRINGS) if spring_depth is None else spring_depth)
        self.n_relays = int(cfg.get("n_relays", 0) if n_relays is None else n_relays)
        self.relay_rotate_days = int(cfg.get("relay_rotate_days", 10) if relay_rotate_days is None else relay_rotate_days)
        self.relay_payout_scale = float(cfg.get("relay_payout_scale", 1.0) if relay_payout_scale is None else relay_payout_scale)
        fills = cfg.get("fills", FILLS) if "fills" not in k else k["fills"]
        super().__init__(*a, **({"fills": fills} | k))
        if self.n_relays > 0:
            self._place_relays()

    def _place_relays(self):
        """Place deterministic exogenous Relays spaced across the map using an isolated RNG."""
        rng = random.Random(f"{self.seed}:relays")
        inside = [(x, y) for x in range(2, max(3, self.size - 2)) for y in range(2, max(3, self.size - 2))]
        open_tiles = [t for t in inside if t not in self.sites] or inside
        n = min(self.n_relays, len(open_tiles))
        if n == 1:
            spots = [rng.choice(open_tiles)]
        else:
            candidates = [rng.sample(open_tiles, n) for _ in range(200)]
            spots = max(candidates, key=lambda c: min(dist(a, b) for i, a in enumerate(c) for b in c[:i]))
        spots = sorted(spots)
        for idx, at in enumerate(spots, 1):
            local = {s["what"] for a, s in self.sites.items() if dist(a, at) <= 3}
            t1 = list(RELAY_TIER1)
            t2 = list(RELAY_TIER2)
            rng.shuffle(t1)
            rng.shuffle(t2)
            t1.sort(key=lambda r: sum(m in local for m in r[0]))
            t2.sort(key=lambda r: sum(m in local for m in r[0]))
            schedule = []
            for j in range(max(len(t1), len(t2))):
                pair = (t1[j % len(t1)], t2[j % len(t2)]) if idx % 2 == 1 else (t2[j % len(t2)], t1[j % len(t1)])
                schedule.extend(pair)
            self.relays[idx] = Relay(idx, at, schedule, rotate_days=self.relay_rotate_days, payout_scale=self.relay_payout_scale)

    def sync_relays(self):
        for r in self.relays.values():
            r.sync(self.day)

    def holders(self):
        return [*super().holders(), *self.relays.values()]

    def born(self, at, parent=None):
        p = super().born(at, parent)
        p.orders, p.step, p.count, p.pace, p.todo, p.giver, p.given, p.trouble, p.later = None, 0, 0, 0.0, None, None, None, "", ()
        p.until, p.brought, p.boss, p.wrong_at = 0.0, Counter(), None, -1
        p.did, p.knows, p.unread = Counter(), {}, None  # knows: how much of what each body did it has been told
        return p

    # ------------------------------------------------------------------ small amounts
    def _drip_key(self, k, x):
        """x hundredths for an arbitrary key, carrying the fractional part for next time."""
        x += self.part.get(k, 0)
        n = math.floor(x + 1e-9)
        self.part[k] = x - n
        return n

    def drip(self, p, what, x):
        """x hundredths, of which only whole ones change hands; the rest is kept for next time."""
        return self._drip_key((p.name, what), x)

    def use(self, p, d):
        """An hour's wear of a thing that is held."""
        n = min(p.has[d], self.drip(p, d, WEAR * self.hourly(p)))
        p.has[d] -= n
        self.used[d] += n

    def pays(self, p, x, why):
        """x hundredths of energy for an hour's work or way, or nothing is done."""
        before = self.part.get((p.name, why), 0)
        n = self.drip(p, why, x)
        if p.has[E] < max(1, n):
            self.part[p.name, why] = before
            raise Idle("it has no energy left" if p.kind == "program" else "no energy left")
        if n:
            p.has[E] -= n
            self.used[E] += n
            self.uses[why] += n

    def note(self, kind, **more):
        super().note(kind, **({"hour": round(self.hour, 2)} | more))

    def count_up(self, kind, p, key, **units):
        """What a body does by the hour is written down once a day for each thing it does: how often, how much, from when and until when."""
        k = kind, p.name, *key
        row = self.tally.setdefault(k, {"hour": self.clock, "till": self.clock + 1, "times": 0})
        row["till"], row["times"] = self.clock + 1, row["times"] + 1
        for a, n in units.items():
            row[a] = row.get(a, 0) + n
        if p.kind in ("being", "program"):
            p.did = getattr(p, "did", None) or Counter()
            for a, n in units.items():
                if a != "lost":
                    p.did[(kind, a, *(key[i] for i in DEEDS[kind]))] += n

    # ------------------------------------------------------------------ time
    def pass_time(self, hour):
        """Everybody has come as far as this hour: the bodies do what they do in the hours until then."""
        now = self.hour
        while self.clock <= hour and self.clock < DAY:
            self.hour = self.clock
            self.tick()
            self.clock += 1
        self.hour = now

    def tick(self):
        bodies = [p for p in self.people.values() if (p.orders or p.later) and p.awake and not p.gone and p.until <= self.clock]
        machines = [z for z in self.programs.values() if not z.gone and not z.carrier and z.body]
        if machines:  # nobody is always first
            k = (self.day * DAY + self.clock) % len(machines)
            machines = machines[k:] + machines[:k]
        self.crowd = {}
        for z in machines:
            for job in HOLDS:
                if z.does.get(job):
                    at = job, *z.at
                    self.crowd[at] = self.crowd.get(at, 0) + z.does[job] * z.size()
        self.helpers = [z for z in machines if any(z.does.get(k) for k in HELPS)]
        for p in [*bodies, *machines]:
            if p.later and p.later[0] <= self.clock + 1:
                self.start(p, *p.later[1:])
            if p.kind == "being" and not p.orders:  # its first orders are for a later hour
                continue
            self.an_hour(p)
            if p.kind == "being":
                p.until = self.clock + 1

    def start(self, p, steps, boss=None):
        """boss: the being whose order it is. From them, and from no other being, it can take what the order says."""
        p.boss, p.orders, p.step, p.count, p.todo, p.later, p.trouble, p.given = boss, steps, 0, 0, None, (), "", None

    def an_hour(self, p):
        """As many steps as take no time, and one that takes the hour."""
        if not p.orders:
            try:
                self.work_here(p)
                if not p.trouble.startswith(LEAKS):
                    p.trouble = ""
            except (Idle, No) as e:
                p.trouble = "" if str(e) == NO_WORK else str(e)  # a cart without orders has no trouble
            return
        used, tries = False, 0
        for _ in range(FREE_STEPS):
            s = p.orders[p.step]
            try:
                took, done = self.do_step(p, s, used)
            except Idle as e:
                p.trouble, p.wrong_at = f"{e}, at step {p.step + 1}", p.step
                return
            except No as e:
                p.trouble, p.wrong_at, took, done, tries = f"step {p.step + 1}, {told(s)}: {e}", p.step, False, True, tries + 1
            else:
                if p.wrong_at == p.step and (took or done) and not p.trouble.startswith(LEAKS):
                    p.trouble, p.wrong_at = "", -1
            used = used or took
            if not done:
                return
            p.step, p.count, p.todo = (p.step + 1) % len(p.orders), 0, None
            if tries > len(p.orders):
                return

    # ------------------------------------------------------------------ the steps
    def do_step(self, p, s, used):
        """(Did it take the hour? Is the step done?) used: the hour is gone already."""
        do = s[0]
        if do == "if":
            return self.do_step(p, s[2], used) if p.count or self.holds(p, s[1]) else (False, True)
        if do == "stop":
            return used, False
        if do == "go":
            return self.walk(p, s[1], used)
        if do == "take":
            self.fetch(p, *s[1:])
            return False, True
        if do == "give":
            self.hand(p, *s[1:])
            return False, True
        if do == "given":
            got = p.given or Counter()
            if got[s[1]] < s[2]:
                return True, False
            got[s[1]] -= s[2]
            return False, True
        if do == "build":
            return self.put_in(p, s, used)
        if not isinstance(s[1], int) and self.holds(p, s[1]):
            return False, True
        if used:
            return False, False
        if do == "work":
            self.work_here(p)
        p.count += 1
        return True, isinstance(s[1], int) and p.count >= s[1]

    def holds(self, p, c):
        whose, what, sign, n = c
        if whose is None:
            has = p.has[what]
        elif whose == "here":
            at = tuple(p.at)
            has = self.sites[at]["left"] if at in self.sites and self.sites[at]["what"] == what else 0
        else:
            z = self.named(p, whose)
            if z.kind == "program":
                self.may(p, z)
            elif dist(p.at, z.at) > SEE:
                raise No(f"{z.name} is out of sight")
            has = z.has[what]
        return has < n if sign == "<" else has >= n

    def named(self, p, name):
        if name == "giver":
            name = p.giver
            if not name:
                raise No("nobody has put anything in yet")
        if name.startswith("relay "):
            r = self.relays.get(int(name.split()[1]))
            if r is None:
                raise No(f"there is no {name}")
            return r
        z = self.programs.get(int(name.split()[1])) if name.startswith("program ") else self.people.get(name)
        if z is None or z.gone:
            raise No(f"{name} is gone")
        return z

    def speed(self, p):
        """Tiles in an hour, with what it carries."""
        load = sum(n for t, n in p.has.items() if t != E)
        if p.kind == "being":
            own, pace = WEIGHT, 1
            load += sum(z.mass() + sum(n for t, n in z.has.items() if t != E) for z in self.programs.values() if z.carrier == p.name and not z.gone)
        else:
            own, pace = p.mass(), PACE * p.does.get("go", 0)
        return pace * own / (own + load) if own else 0, own + load if p.kind == "program" else load

    def eased(self, p):
        """How much further what stands near by lets it get, and with how much less effort: from 1 to 2."""
        best, d = Sandbox.help(self, p, "move") if self.designs else (0, None)
        for z in getattr(self, "helpers", ()):
            if z is not p and not z.gone and z.does.get("move") and dist(z.at, p.at) <= REACH and self.helped[z.name, self.day] < self.helping * z.strength():
                amount = min(100, round(100 * z.power("move")))
                if amount > best:
                    best, d = amount, z.name
        if d in self.designs:
            self.use(p, d)
        elif d:
            self.helps(d, 1)
        return 1 + best / 100

    def way(self, p, load):
        """Energy for a tile."""
        return load / 1000 + (STEP if p.kind == "being" else 0)

    def walk(self, p, to, used):
        q = None if isinstance(to, tuple) else self.named(p, to)
        at, near = to if q is None else tuple(q.at), 0 if q is None else 1
        far = dist(p.at, at) - near
        if far <= 0:
            return False, True
        if used:
            return False, False
        if self.bound(p):
            raise Idle(self.bound(p))
        pace, load = self.speed(p)
        if not pace:
            raise No("it cannot go by itself")
        ease = self.eased(p)
        p.pace += pace * ease
        n = min(far, int(p.pace + 1e-9))
        p.pace = 0.0 if n == far else p.pace - n
        if n:
            try:
                self.pays(p, n * self.way(p, load) / ease, "moving")
            except Idle:
                p.pace = 0.0
                raise
            self.put(p, tuple(a + max(-n, min(n, b - a)) for a, b in zip(p.at, at, strict=True)))
            if p.kind == "program":
                self.rub(p, RUB * self.hourly(p))
        return True, n == far

    def put(self, p, at):
        """It is there now, and what it carries with it."""
        self.path.setdefault(p.name, [[self.clock if p.kind == "program" else round(self.hour, 2), *p.at]]).append([self.clock + 1 if p.kind == "program" else round(self.hour + 1, 2), *at])
        p.at = at
        if p.kind == "being":
            for z in self.programs.values():
                if z.carrier == p.name:
                    z.at = at

    def spare(self, p, what):
        """All of it; but of energy it keeps what it needs itself for a day."""
        if what != E or p.kind in ("being", "ground"):
            return p.has[what]
        return max(0, p.has[E] - math.ceil(GATHER * p.size() + (DAY * PACE * p.mass() / 1000 if p.does.get("go") else 0)))

    def pass_over(self, a, z, n, what):
        """As much of it as there is, from one store to another: [(thing, amount)]"""
        out = []
        for t in [what] if what else [t for t, k in a.has.items() if k > 0]:
            k = min(n if n is not None else self.spare(a, t), a.has[t])
            if k > 0:
                self.pass_on(a, z, t, k)
                out.append((t, k))
        if not out:
            raise No(f"there is no {what or 'matter and no energy'}{' to spare' if what == E and a.has[E] else ''}")
        return out

    def fetch(self, p, n, what, whose):
        if whose == "ground":
            z = self.ground.get(tuple(p.at))
            if not z:
                raise No('nobody has laid anything down here; what is in the ground comes by "work"')
        else:
            z = self.named(p, whose)
            if z.kind == "relay":
                raise No(f"nothing can be taken out of {z.name}")
            if dist(p.at, z.at) > REACH:
                raise No(f"{z.name} is {dist(p.at, z.at)} tiles away")
            if z is p:
                raise No("that is yourself")
            if z.kind == "being" and (p.boss != z.name or not z.awake):
                raise No(f"{z.name} did not give this order" if z.awake else f"{z.name} is asleep")
            self.may(p, z)
        for t, k in self.pass_over(z, p, n, what):
            if z.kind == "ground":
                self.count_up("picked up", p, (t, tuple(p.at)), units=k)
            else:
                self.count_up("take", p, (z.name, t, getattr(z, "by", None)), units=k)

    def deposit_relay(self, p, r, what, n):
        """Deposit matter into a Relay and pay P3-Direct rewards for each completed mix."""
        if what == E or what not in self.matter:
            raise No("a relay takes matter, not energy")
        self.pass_on(p, r, what, n)
        self.note("relay_deposit", id=r.id, at=list(r.at), by=p.name, what=what, units=n)
        completions, total_reward = 0, 0
        while r.need and all(r.has[m] >= q for m, q in r.need.items()):
            for m, q in r.need.items():
                r.has[m] -= q
                self.used[m] += q
            reward = r.reward
            if reward > 0:
                self.bring(p, E, reward)
            self.note("relay", id=r.id, at=list(r.at), by=p.name, need=dict(r.need), reward=reward)
            completions += 1
            total_reward += reward
        return completions, total_reward

    def _relay_target(self, p, text, near=REACH):
        """Resolve 'relay N', 'relay #N', or bare 'relay' (when within near of one) to a Relay or None."""
        low = " ".join(str(text or "").lower().split())
        if not self.relays or not low.startswith("relay"):
            return None
        m = re.fullmatch(r"relay\s*#?\s*(\d+)", low)
        if m:
            r = self.relays.get(int(m[1]))
            if not r:
                raise No(f"there is no relay {m[1]}")
            if dist(p.at, r.at) > near:
                raise No(f"{r.name} is {dist(p.at, r.at)} tiles away")
            return r
        if low == "relay":
            close = [r for r in self.relays.values() if dist(p.at, r.at) <= near]
            if len(close) == 1:
                return close[0]
            if len(close) > 1:
                raise No('say which relay by number, like "relay 1"')
            raise No(f"there is no relay within {near} tiles")
        return None

    def hand(self, p, n, what, whose):
        if whose == "ground":
            z = self.ground.setdefault(tuple(p.at), Ground(tuple(p.at)))
        else:
            z = self.named(p, whose)
            if dist(p.at, z.at) > REACH:
                raise No(f"{z.name} is {dist(p.at, z.at)} tiles away")
            if z is p:
                raise No("that is yourself")
        if z.kind == "relay":
            if what == E:
                raise No("a relay takes matter, not energy")
            items = [what] if what else [t for t, k in p.has.items() if k > 0 and t in self.matter]
            sent = []
            for t in items:
                k = min(n if n is not None else p.has[t], p.has[t])
                if k > 0:
                    self.deposit_relay(p, z, t, k)
                    self.count_up("give", p, (z.name, t), units=k)
                    sent.append((t, k))
            if not sent:
                raise No(f"there is no {what or 'matter'} to give")
            return
        for t, k in self.pass_over(p, z, n, what):
            self.count_up("give", p, (z.name, t), units=k)
            self.came(z, p, t, k)

    def came(self, z, p, what, n):
        """Somebody has put something into a store."""
        if z.kind == "program":
            z.giver = p.name
            z.given = z.given or Counter()
            z.given[what] += n
        elif z.kind == "being":
            z.brought[p.name, what] += n

    def put_in(self, p, s, used):
        """An hour of building: "build 6 iron into program 3"."""
        part = self.hands(p, "building") if p.kind == "being" else p.does.get("build", 0) * p.size()
        if not part:
            raise No("it is not made for building")
        if used:
            return False, False
        parts, new, whose = s[1:]
        if p.todo is None:
            like = self.named(p, whose)
            if like.kind != "program":
                raise No(f"{like.name} is no machine")
            if new == "old" and dist(p.at, like.at) > REACH:
                raise No(f"{like.name} is {dist(p.at, like.at)} tiles away")
            left = {t: min(p.has[t], k if k is not None else p.has[t]) for t, k in parts.items()}
            short = next((t for t, k in parts.items() if left[t] < (k or 1)), None)
            if short:
                raise No(f"it holds too little {short}")
            p.todo = [None if new == "new" else like.name, left]
        room, (name, left) = max(1, round(self.fit * part * (1 + self.help(p, "build")[0] / 50))), p.todo
        z = self.named(p, name) if name else None
        whole = sum(left.values())
        give = {t: min(k, p.has[t]) if whole <= room else min(p.has[t], math.ceil(k * room / whole)) for t, k in left.items()}
        self.pays(p, self.weary * (part if p.kind == "program" else 1), "building")
        if z is None:
            like = self.named(p, whose)
            z = self.stand(p, like.about)
            self.start(z, like.orders, like.boss)
            z.code = like.code
            p.todo[0] = z.name
        for t, k in give.items():
            p.has[t] -= k
            z.body[t] += k
            left[t] -= k
            self.count_up("build", p, (z.n, t), units=k)
        self.judged(z)
        if p.kind == "being":
            self.practise(p, "building", 1)
        return True, not any(k > 0 for k in left.values())

    def practise(self, p, what, hours):
        p.habit = getattr(p, "habit", None) or Counter()
        p.habit[what] += hours / SHIFT

    # ------------------------------------------------------------------ an hour of work
    def hourly(self, p):
        """What part of a piece of work a body does in an hour."""
        return p.size() / DAY if p.kind == "program" else 1 / SHIFT

    def work_here(self, p):
        """An hour at what the body does best where it stands."""
        k, at = self.hourly(p), tuple(p.at)
        s = self.sites.get(at)
        if p.kind == "being":
            if not s:
                raise No("there is nothing to gather where you stand")
            self.pays(p, GATHER * k, "gathering")
            self.dug(p, s, at, k, self.reaches(p, s)[1])
            return
        for job in sorted((j for j in BY_ITSELF if p.does.get(j)), key=lambda j: -p.does[j]):
            good = p.does[job]
            if job == "deep":
                if not s or not s.get("deep") or self.depth(at) > self.reach(p):
                    continue
            elif job == "dig" and (not s or s["left"] < 30) or job == "fire" and not (p.has["coal"] and (p.has["ore"] or p.has["sand"] or p.has["coal"])):
                continue
            if job in ("dig", "fire") and not (job == "dig" and s["what"] == E) and p.has[E] < 1:
                raise Idle("it has no energy left")
            if job == "dig":
                self.dug(p, s, at, k, DIG * good)
            elif job == "deep":
                self.lifted(p, at, k, good)
            elif job == "fire":
                self.fired(p, k, good)
            else:
                self.caught(p, job, at, k, good)
            n = self.drip(p, "gathering", GATHER * k)
            n = min(n, p.has[E])
            p.has[E] -= n
            self.used[E] += n
            self.uses["gathering"] += n
            self.rub(p, RUB * k)
            return
        if any(p.does.get(j) for j in BY_ITSELF):
            raise No(f"there is nothing for it to work on here: {self.lacks(p, s, at)}")
        raise No(NO_WORK)

    def lacks(self, p, s, at):
        """Why a machine has no work where it stands, for each thing that it could do."""
        out = []
        for job in (j for j in BY_ITSELF if p.does.get(j)):
            if job == "deep" and s and s.get("deep"):
                out.append(f"the energy lies {self.depth(at):.1f} deep and it reaches {self.reach(p):.1f}")
            elif job == "deep":
                out.append("no energy lies deep down in this place")
            elif job == "dig":
                out.append("the ground is empty" if s else "there is nothing to dig")
            elif job == "fire":
                out.append("it has no coal to burn")
        return ", and ".join(out) or "nothing it can use is here"

    def dug(self, p, s, at, k, part):
        what = s["what"]
        amount, d = Sandbox.help(self, p, "gather energy" if what == E else "gather matter") if self.designs else (0, None)
        n = min(s["left"], self.drip(p, what, FULL * (0.25 + 0.75 * min(1, s["left"] / 3000)) * (100 + amount) / 100 * part * k))
        if d:
            self.use(p, d)
        s["left"] -= n
        self.bring(p, what, n)
        if p.kind == "being":
            self.practise(p, what, 1)
        self.count_up("gather", p, (what, at, None), got=n)
        return n

    def lifted(self, p, at, k, good):
        store = self.stores[self.of[at]]
        n = min(store["left"], self.drip(p, "deep", FULL * DEEP * k))
        store["left"] -= n
        got, salt = self.drip(p, "lift", n * good), self.drip(p, "salt", self.salt * k)
        if p.has[KEEPS] >= max(1, salt):
            p.has[KEEPS] -= salt
            self.used[KEEPS] += salt
            if p.trouble.startswith(LEAKS):
                p.trouble = ""
        else:
            got //= 3
            p.trouble = f"{LEAKS} for want of {KEEPS}"
        self.bring(p, E, got)
        self.count_up("gather", p, (E, at, "deep"), got=got, lost=n - got)

    def caught(self, p, what, at, k, good):
        most, near = HOLDS[what]
        want = sum(n for (job, x, y), n in self.crowd.items() if job == what and dist((x, y), at) <= near) or 1
        now = self.wind(at) * self.weather() if what == "wind" else self.season()
        n = self.drip(p, what, self.catches[what] * good * now * k * min(1, most / want))
        self.bring(p, E, n)
        self.count_up("gather", p, (E, at, what), got=n)

    def fired(self, p, k, good):
        """Ore and sand become iron and glass, and if there is only coal, energy."""
        for what, made in FROM.items():
            n = min(round(FEED * k) or 1, p.has[what], 3 * p.has["coal"])
            if n > 0:
                burnt = min(p.has["coal"], self.drip(p, "coal", n / 3))
                for t, m in ((what, n), ("coal", burnt)):
                    p.has[t] -= m
                    self.used[t] += m
                got = self.drip(p, made, n * YIELD * good)
                self.bring(p, made, got)
                self.count_up("smelt", p, (what,), units=n, got=got)
                return
        n = min(round(FEED * k) or 1, p.has["coal"])
        p.has["coal"] -= n
        self.used["coal"] += n
        got = self.drip(p, "heat", n * HEAT / 100 * good)
        self.bring(p, E, got)
        self.count_up("burn", p, (), coal=n, got=got)

    def rub(self, z, n=RUB):
        """Work and rust wear all of a body alike."""
        n, whole = self.drip(z, "rub", n), z.mass()
        for t, k in sorted(z.body.items(), key=lambda r: -r[1]):
            lost = min(k, n, math.ceil(n * k / whole)) if whole else 0
            z.body[t] -= lost
            self.used[t] += lost
            n -= lost

    def springs(self, at, n):
        """What of n that would grow back at a place really comes: less, the deeper the store below it lies."""
        d = self.depth(at)
        if d is None:
            return n
        s, place = self.stores[self.of[at]], self.sites[at]
        n = min(round(n * max(0, 1 - d / self.spring_depth)), max(0, place["most"] - place["left"]), s["left"])
        s["left"] -= n
        return n

    # ------------------------------------------------------------------ who has access, and who is heard
    def may(self, p, z):
        """Who set the word or has once said it has access until it is changed, and so has every machine that listens to them."""
        if z is p or z.kind == "being" or not z.lock:
            return
        who = p.name if p.kind == "being" else p.locker
        if who is None or who != z.locker and who not in z.opened:
            raise No(f"{z.name} is locked, and you have not opened it" if p.kind == "being" else f"{z.name} is locked")

    def listens(self, p, z):
        """Does this machine hear p from afar?"""
        return p.kind == "being" and (z.locker == p.name or bool(z.lock) and p.name in z.opened)

    def mine(self, p):
        return [z for z in self.programs.values() if not z.gone and self.listens(p, z)]

    def stand(self, p, text):
        z = super().stand(p, text)
        z.locker = p.name if p.kind == "being" else p.locker
        if p.kind == "program" and p.lock:
            z.lock = p.lock
            z.opened = dict(p.opened)
        return z

    def do_lock(self, p, x):
        out = []
        for z in self.these(p, x["to"]):
            out.append(super().do_lock(p, {**x, "to": z.name}) if dist(p.at, z.at) <= REACH else self.lock_afar(p, z, x))
        return " ".join(out)

    def lock_afar(self, p, z, x):
        if not self.listens(p, z):
            raise No(f"{z.name} is more than {REACH} tiles away, and does not listen to you from afar")
        z.lock, z.locker, z.opened = str(x["text"]).strip()[:80], p.name, {p.name: self.day}
        self.note("lock", by=p.name, number=z.n, on=bool(z.lock))
        return f"{z.name} now opens only to that word." if z.lock else f"{z.name} is open to anybody."

    def do_open(self, p, x):
        """A word is heard from afar too."""
        z = self.machine(p, x["to"], 10**6)
        at, p.at = p.at, z.at
        try:
            said = super().do_open(p, x)
        finally:
            p.at = at
        return said.replace("is open to you today", "is open to you, until its word is changed")

    def these(self, p, names):
        """ "program 3", "3, 4 and 7", "program 3-9", "all", or "all diggers": those that listen and have the word in their description."""
        t = re.sub(r"\b(?:programs?|machines?|no\.?|and)\b|#", " ", str(names).lower()).strip()
        if re.fullmatch(r"[\d\s,\-\u2013]+", t) and any(c.isdigit() for c in t):
            out = []
            for a, b in re.findall(r"(\d+)(?:\s*[-\u2013]\s*(\d+))?", t):
                out += range(int(a), min(int(b), int(a) + 200) + 1 if b else int(a) + 1)
            found = [self.programs.get(n) for n in dict.fromkeys(out)]
            if len(found) == 1 and (found[0] is None or found[0].gone):
                raise No(f"there is no program {out[0]}")
            return [z for z in found if z and not z.gone]
        m = re.fullmatch(r"all(?:\s+(?:my|of|mine|the))*\s*(.*)", t)
        if m:
            word = m[1].strip().rstrip("s")
            found = [z for z in self.mine(p) if word in z.about.lower()]
            if found:
                return found
            raise No(f'no machine that listens to you is called "{m[1]}"' if word else "no machine listens to you")
        raise No(f'"{str(names)[:40]}" names no machine')

    def do_orders(self, p, x):
        """Steps for a machine, for several, or for one's own body."""
        to, text = str(x.get("to") or "").strip(), str(x.get("text") or "").strip()
        who = [p] if to.lower() in ("", "self", "me", "myself", "my body", p.name.lower()) else self.these(p, to)
        off, heard, deaf = text.lower() in ("", "none", "nothing"), [], []
        for z in who:
            if z is p or self.listens(p, z) or not z.lock and dist(p.at, z.at) <= REACH:
                heard.append(z)
            else:
                deaf.append(z.name)
        if not heard:
            raise No(f"{', '.join(deaf[:5])} does not listen to you: it is locked, or further than {REACH} tiles away and last locked or built by somebody else")
        steps = None if off else read(self, heard[0], text)
        for z in heard:
            if self.clock >= math.floor(self.hour):
                self.start(z, steps, p.name)
            else:  # the bodies have not come as far as the hour at which this was said
                z.later = (self.hour, steps, p.name)
        names = ["self" if z is p else z.name for z in heard]
        self.note("orders", by=p.name, to=names, text="; ".join(map(told, steps)) if steps else "")
        whom = "Your body" if heard == [p] else f"{names[0]}" if len(names) == 1 else f"{len(names)} machines ({', '.join(names[:12])}{', ...' if len(names) > 12 else ''})"
        missed = f" These do not listen to you: {', '.join(deaf[:8])}." if deaf else ""
        if off:
            return f"{whom}: no orders any more{'' if heard == [p] else '; it works where it stands'}.{missed}"
        return f"{whom}: {'; '.join(f'{i}. {told(s)}' for i, s in enumerate(steps, 1))}; and again from the start.{missed}"

    # ------------------------------------------------------------------ what a being does itself
    def act(self, name, x):
        """Hands are free when what they did last is done. What is left of the day is counted in hours."""
        p = self.people[name]
        now = max(self.hour, p.until)
        p.works = before = max(0, math.floor(DAY - now + 1e-9))
        said = super().act(name, x)
        if p.works < before:
            p.until = now + before - p.works
        return said

    def free_at(self, p, works):
        return max(self.hour + MOMENT, p.until if not p.orders else 0)

    def left(self, p):
        return f"{max(0, math.floor(DAY - max(self.hour, p.until)))} hours of the day"

    def do_gather(self, p, x):
        if p.kind == "program":
            raise No('the work of a body goes by the hour: give it "orders"')
        try:
            n = max(1, min(LONG, round(float(x.get("units") or 1)), p.works))
        except (TypeError, ValueError, OverflowError):
            n = 1
        at = tuple(p.at)
        s = self.sites.get(at)
        if not s:
            raise No("there is nothing to gather where you stand")
        if p.works < 1:
            raise No("the day is over for your hands")
        got = hours = 0
        keep, self.tally = self.tally, {}
        did, p.did = getattr(p, "did", None), Counter()  # it is told in the answer
        try:
            for _ in range(n):
                self.pays(p, GATHER / SHIFT, "gathering")
                got += self.dug(p, s, at, 1 / SHIFT, self.reaches(p, s)[1])
                hours += 1
        except Idle as e:
            if not hours:
                raise No(str(e)) from e
        finally:
            self.tally, p.did = keep, did
        p.works -= hours
        begun = max(self.hour, p.until)
        self.note("gather", by=p.name, what=s["what"], got=got, lost=0, at=at, deep=False, hour=round(begun, 2), till=round(begun + hours, 2))
        return f"You gathered {coin(got)} {s['what']} in {hours} hour{'s' * (hours > 1)}; {coin(s['left'])} is left there."

    def do_move(self, p, x):
        if p.kind == "program":
            raise No('the way of a body goes by the hour: give it "orders"')
        to = str(x["to"]).strip()
        if to.lower() in ("", "self", "me", "here", "ground"):  # some write the place into the text
            to = str(x.get("text") or "")
            if not re.fullmatch(r"\D*\d+\D+\d+\D*", to):
                raise No('say where to in "to", like "3 5", or the name of a being or a machine')
        m = re.fullmatch(r"\D*(\d+)\D+(\d+)\D*", to)
        if m:
            to = (int(m[1]), int(m[2]))
        else:
            r = self._relay_target(p, x["to"], near=10**6)
            to = tuple(r.at) if r is not None else tuple(self.find(p, x["to"], 10**6).at)
        if self.bound(p):
            raise No(f"you are {self.bound(p)}")
        if not all(0 <= v < self.size for v in to):
            raise No("that is outside the world")
        far = dist(p.at, to)
        if not far:
            return "You are there."
        pace, load = self.speed(p)
        ease = self.eased(p)
        n = min(far, AT_ONCE)
        takes = math.ceil(n / (pace * ease) - 1e-9)
        if takes > p.works:
            n = math.floor(p.works * pace * ease)
            takes = p.works
        if n < 1:
            raise No("the day is too short for that")
        try:
            self.pays(p, n * self.way(p, load) / ease, "moving")
        except Idle as e:
            raise No(str(e)) from e
        begun, old = max(self.hour, p.until), tuple(p.at)
        at = tuple(a + max(-n, min(n, b - a)) for a, b in zip(old, to, strict=True))
        p.at = at
        for z in self.programs.values():
            if z.carrier == p.name:
                z.at = at
        p.works -= takes
        self.note("move", by=p.name, to=at, hour=round(begun, 2), till=round(begun + takes, 2), **{"from": old})
        rest = f" It is {dist(at, to)} tiles more to {to[0]},{to[1]}." if at != to else ""
        return f"You are at {at[0]},{at[1]}, after {takes} hour{'s' * (takes > 1)}.{rest}"

    def bound(self, p):
        """Until when somebody's force holds it, or nothing."""
        day, hour = divmod(getattr(p, "free_from", math.inf), DAY) if p.held else (0, 0)
        if p.held and (day, hour) > (self.day, self.hour):
            return f"held until hour {hour:.0f} of day {day:.0f}" if hour < DAY else "held today"
        return ""

    # ------------------------------------------------------------------ weapons
    def judged(self, z):
        """What is good for force is a weapon, and of that the engineer is asked more: how far it reaches and what it is good against."""
        super().judged(z)
        if z.does.get("force") and not z.asked_again:
            text, shares = self.design(z)
            z.asked_again = not self.learn(("machine", text, shares), text, dict(shares), number=z.n)

    def invent(self, p, name, text, per):
        super().invent(p, name, text, per)
        self.learn_held(name)

    def learn_held(self, name):
        d = self.designs[name]
        if d["helps"] == "force" and d["amount"]:
            whole = sum(d["parts"].values())
            self.learn(("held", name), d["text"], {t: round(100 * float(n / whole)) for t, n in d["parts"].items()}, held=True, thing=name)

    def learn(self, key, text, shares, held=False, **whose):
        """True when it is known how this weapon works. What nobody could tell is asked again in the night."""
        if self.weapon and key not in self.arms:
            try:
                how, why = self.weapon(text, shares, held)
            except No:
                return False
            self.arms[key] = how
            self.note("weapon", **whose, text=text, shares=shares, **how, why=why)
        return True

    def arm(self, d):
        """How a weapon works: d is a machine, or the name of a thing that is held. A small machine reaches less far, as it does less of everything."""
        if isinstance(d, str):
            return {**HAND, **self.arms.get(("held", d), {})}
        how = {**HAND, **self.arms.get(("machine", *self.design(d)), {})}
        return how | {"reach": 1 + round((how["reach"] - 1) * d.fill())}

    def about(self, name):
        d, text = self.designs[name], super().about(name)
        return text.replace("better at: force.", f"better at: force ({self.told_arm(name, d['amount'])}).", 1) if d["helps"] == "force" else text

    def told_arm(self, d, amount):
        how = self.arm(d)
        return f"reaches {how['reach']} tile{'s' * (how['reach'] > 1)}; " + ", ".join(f"{round(amount * how[k])}% against {k}" for k in TARGETS)

    def at_hand(self, p):
        """Every weapon that p can use now, as (how much stronger it makes force, in parts of 1, its name, how it works). Bare hands come first."""
        out = [(0, None, HAND)]
        out += [(self.designs[d]["amount"] / 100, d, self.arm(d)) for d, n in p.has.items() if n >= 100 and d in self.designs and self.designs[d]["helps"] == "force"]
        for z in self.programs.values():
            if z.does.get("force") and not z.gone and not z.carrier and dist(z.at, p.at) <= REACH and self.helped[z.name, self.day] < self.helping * z.strength():
                out.append((min(1, z.power("force")), z.name, self.arm(z)))
        return out

    def hit(self, n, guard, more, how, target):
        """(what goes beyond the guard, what is worn off the guard) when n of energy are used with a weapon."""
        on_guard = 1 + more * how["guard"]
        worn = min(guard, round(n * on_guard))
        return 0 if worn < guard else max(0, round((n - worn / on_guard) * (1 + more * how[target]))), worn

    def do_force(self, p, x):
        """It lands now. One blow takes a body an hour, so whoever is struck can answer before the next."""
        now = self.day * DAY + self.hour
        if now < getattr(p, "struck", -1) + 1 - 1e-6:
            raise No("you can use force once an hour")
        if p.kind == "being" and p.until > self.hour + 1:
            raise No(f"your body is busy until hour {p.until:.0f}, and it takes your body")
        if p.kind == "being" and p.works < 1:
            raise No("the day is too short for that")
        if self._relay_target(p, x.get("to"), near=10**6) is not None:
            raise No("a relay cannot be touched by force")
        z, n, aim = self.find(p, x["to"], SEE), units(x["units"]), (str(x["what"]).split() or [""])[0].lower()
        if z is p or aim not in ("take", "wound", "hold", "break") or aim != "take" and (aim == "break") != (z.kind == "program"):
            raise No('force can "take", "wound" or "hold" a being, and "take" from or "break" a machine')
        far, target = dist(p.at, z.at), "machines" if z.kind == "program" else "beings"
        if far > 1 and aim in ("take", "hold"):
            raise No(f'{z.name} is {far} tiles away, and to "{aim}" you have to be within 1 tile')
        can = [(self.hit(n, z.guard, more, how, target), d) for more, d, how in self.at_hand(p) if how["reach"] >= far]
        if not can:
            raise No(f"{z.name} is {far} tiles away, and nothing that you have at hand reaches that far")
        (through, worn), d = max(can, key=lambda c: c[0])  # the one that does most; of equals the first, and so no weapon is used up for nothing
        self.spend(p, n, "force")
        self.wear(p, d)
        z.guard -= worn
        self.blows = [(p, z, through, aim, " ".join(str(x["what"]).split()[1:]) or E)]
        self.note("force", by=p.name, on=z.name, units=n, aim=str(x["what"])[:40], **({"with": d} if d else {}), **({"far": far} if far > 1 else {}))
        p.struck = now
        if p.kind == "being":
            p.works -= 1
        self.settle()
        did = next(e["did"] for e in reversed(self.log) if e["kind"] == "blow")
        if did == "holds it for a day":
            z.free_from = now + DAY
        self.blows = []
        if p.kind == "being":
            p.news.pop()  # it is told in the answer
        return f"Your force against {z.name}: {did}."

    def do_take(self, p, x):
        to = str(x.get("to") or "").strip().lower()
        if p.kind == "being" and (to in ("", "ground", "the ground", "here") or re.fullmatch(r"\d+\D+\d+", to)):
            raise No('"take" is for the store of a machine; what is in the ground is gathered, with "gather" and the hours in "units"')
        return super().do_take(p, x)

    def do_build(self, p, x):
        """ "3 new" builds three alike, each of the matter that is named."""
        m = re.fullmatch(r"(\d+)\s*(?:x\s*)?new(?: machines?| ones)?|new\s*(?:x|\*)?\s*(\d+)", str(x.get("to") or "").strip().lower())
        n = min(ALIKE, int(m[1] or m[2])) if m else 1
        if p.kind == "program":
            raise No('the work of a body goes by the hour: give it "orders"')
        if n < 2:
            return self.once(p, {**x, "to": "new"} if m else x)
        out = []
        for i in range(n):
            try:
                out.append(self.once(p, {**x, "to": "new"}))
            except No as e:
                if not out:
                    raise
                out.append(f"After {i} no more: {e}.")
                break
        return " ".join(out)

    def once(self, p, x):
        new = str(x.get("to") or "").strip().lower() in NEW
        before = self.part.pop((p.name, "building hours"), 0)
        habit = Counter(getattr(p, "habit", None) or {})
        works = p.works
        text = str(x.get("text") or "").strip().lower()
        amount = rf"\d+(?:\.\d+)?\s*(?:units?\s+)?(?:of\s+)?(?:{'|'.join(map(re.escape, self.matter))})"
        if re.fullmatch(rf"{amount}(?:\s*(?:,|;|\+|and)\s*{amount})*\.?", text):  # matter, written where it is said what the machine is
            if new:
                raise No('say in "text" what it is that you build, and in "what" the matter for it')
            x = {**x, "what": x.get("what") or text.rstrip("."), "text": ""}
        old = None if new else self.machine(p, x["to"])
        was, more = old.about if old and old.body else "", ""
        if str(x.get("what") or "").strip().lower() in ("", "none", "nothing", "no matter", "-"):
            x = {**x, "what": ""}
        elif was and x.get("text"):  # words said about the matter, or about the work; the engineer would judge the machine by them
            if " ".join(str(x["text"]).lower().split()) != was.lower():
                more = ' It stays what it was; what you wrote in "text" has not changed that. To say anew what it is, use build with "what" empty and all of what it is in "text".'
            x = {**x, "text": ""}
        try:
            said = super().do_build(p, x)
        except No as e:
            raise (No("the day is too short for that") if "piece of work" in str(e) else e) from None
        p.habit = habit
        self.practise(p, "building", works - p.works)
        self.part[p.name, "building hours"] = before
        if new:
            z = self.programs[len(self.programs)]
            said += f" It is {z.name}" + (", and listens to you from afar." if self.listens(p, z) else ".")
        elif was and old.about != was:
            more = f' Until now it was: "{was}".'
        return said + more

    def do_think(self, p, x):
        if p.kind == "program":
            return super().do_think(p, x)
        z = self.machine(p, x["to"])
        self.may(p, z)
        good = z.does.get("mind", 0)
        if not good:
            raise No(f"{z.name} cannot think")
        day, n = z.lent_on
        n = n if day == self.day else 0
        if n >= z.strength() or z.has[E] < LOOK:
            raise No(f"{z.name} has thought {n} times today, {z.strength()} are the most, and holds {coin(z.has[E])} energy; an answer takes {coin(LOOK)}")
        z.lent_on = (self.day, n + 1)
        self.spend(z, LOOK, "thinking machines")
        self.rub(z)
        p.lent = getattr(p, "lent", 0) + good * z.fill()
        self.note("lent", by=z.name, to=p.name, part=round(good * z.fill(), 2), maker=z.by)
        return f"{z.name} thinks for you. You have {self.looks(p)} answers today."

    def do_give(self, p, x):
        r = self._relay_target(p, x.get("to"), near=REACH)
        if r is not None:
            what, n = self.key(x["what"]), units(x["units"])
            completions, total_reward = self.deposit_relay(p, r, what, n)
            self.note("give", by=p.name, to=r.name, what=what, units=n, text=str(x.get("text") or "")[:TEXT])
            said = f"You put {coin(n)} {what} into {r.name}."
            if completions:
                mix = ", ".join(f"{coin(q)} {m}" for m, q in r.need.items())
                pay = f" and paid you {coin(total_reward)} energy" if total_reward else ""
                times = f" {completions} times" if completions > 1 else ""
                said += f" {r.name.capitalize()} used {mix}{times}{pay}."
            return said
        before = {t: p.has[t] for t in p.has}
        said = super().do_give(p, x)
        t = re.sub(r"^\s*machine\b", "program", str(x["to"]), flags=re.IGNORECASE).strip().lower()
        if t.startswith("program") and t.split()[-1].isdigit():
            z = self.programs.get(int(t.split()[-1]))
            for k, n in before.items():
                if z and p.has[k] < n:
                    self.came(z, p, k, n - p.has[k])
                    uses = z.does.get("fire") and k in ("coal", "ore", "sand") or z.does.get("deep") and k == "salt"
                    if p.kind == "being" and k in self.matter and not uses:
                        said += f' It lies in the store of {z.name}. The machine itself is as big as before, {coin(z.mass())} of matter: it grows by "build".'
        return said

    # ------------------------------------------------------------------ programs in Python, at night
    def program_act(self, z, x):
        if isinstance(x, dict) and x.get("do") == "orders":
            try:
                steps = read(self, z, x.get("text")) if str(x.get("text") or "").strip().lower() not in ("", "none") else None
                self.start(z, steps, z.boss)
                self.note("orders", by=z.name, to=["self"], text="; ".join(map(told, steps)) if steps else "")
                return "orders: done"
            except No as e:
                return f"not done: orders: {e}"
        return super().program_act(z, x)

    def runs_itself(self, z):
        """By the hour, and not at night."""
        z.wrong, z.came, z.mail = "", [z.trouble] if z.trouble else [], z.mail[-20:]

    def leak_energy(self):
        """Nightly self-discharge on energy held above buffers (beings, machines, and loose ground)."""
        if self.leak_rate <= 0:
            return
        beings_lost = machines_lost = ground_lost = 0
        for p in self.living():
            excess = max(0, p.has[E] - self.being_buffer)
            k = (p.name, "leak")
            if excess > 0:
                n = min(excess, self._drip_key(k, excess * self.leak_rate))
                if n > 0:
                    p.has[E] -= n
                    self.used[E] += n
                    self.uses["leak"] += n
                    beings_lost += n
            else:
                self.part.pop(k, None)
        for z in self.programs.values():
            if z.gone:
                continue
            excess = max(0, z.has[E] - self.machine_buffer)
            k = (z.name, "leak")
            if excess > 0:
                n = min(excess, self._drip_key(k, excess * self.leak_rate))
                if n > 0:
                    z.has[E] -= n
                    self.used[E] += n
                    self.uses["leak"] += n
                    machines_lost += n
            else:
                self.part.pop(k, None)
        for at, g in self.ground.items():
            excess = max(0, g.has[E] - self.ground_buffer)
            k = (f"ground:{at[0]},{at[1]}", "leak")
            if excess > 0:
                n = min(excess, self._drip_key(k, excess * self.leak_rate))
                if n > 0:
                    g.has[E] -= n
                    self.used[E] += n
                    self.uses["leak"] += n
                    ground_lost += n
            else:
                self.part.pop(k, None)
        self.note("leak", beings=beings_lost, machines=machines_lost, ground=ground_lost)

    def end_day(self):
        self.pass_time(DAY)
        self.hour = float(DAY)
        for name in self.designs:
            self.learn_held(name)
        for (kind, by, *key), row in self.tally.items():
            names = {"gather": ("what", "at", "source"), "take": ("of", "what", "maker"), "give": ("to", "what"), "picked up": ("what", "at"), "build": ("number", "what"), "smelt": ("what",), "burn": ()}[kind]
            more = dict(zip(names, key, strict=True)) | row
            if kind == "gather":
                more["deep"] = more["source"] == "deep"
                more = {k: v for k, v in more.items() if k != "source" or v in HOLDS} | {"lost": row.get("lost", 0)}
            if kind == "give":
                more["text"] = ""
            self.note(kind, by=by, by_orders=True, **more)
        stuck = [[z.n, z.trouble] for z in self.programs.values() if z.trouble and not z.gone]
        mass = []
        self.note("ways", ways=self.path, stuck=stuck, mass=mass)
        self.tally, self.path = {}, {}
        for z in self.programs.values():
            if not z.gone and z.mass() < SCRAP:
                z.gone = self.day
                self.fall(z)
                self.note("broken", number=z.n)
        self.leak_energy()
        super().end_day()
        if self.relays:
            self.sync_relays()
            snaps = [r.snapshot() for r in self.relays.values()]
            for e in reversed(self.log):
                if e.get("kind") == "day" and e.get("day") == self.day:
                    e["relays"] = snaps
                    break
        mass += [[z.n, z.mass()] for z in self.programs.values() if z.body and not z.gone]  # what work and rust have left of each
        self.hour, self.clock = 0.0, 0
        for p in (*self.people.values(), *self.programs.values()):
            p.until = 0.0
            if p.later:  # what was said too late for yesterday begins in the morning
                p.later = (0.0, *p.later[1:])
        for z in self.programs.values():
            z.opened = dict.fromkeys(z.opened, self.day)
            if z.lock and z.locker:
                z.opened[z.locker] = self.day

    def fall(self, z):
        super().fall(z)
        if z.kind == "being":
            for m in self.programs.values():
                if m.locker == z.name:
                    m.locker = None


class CrewsGround(Crew, BareGround):
    """For the free check: the same ground and machines, without what is said and written."""


class Crews(Crew, BareHands):
    """For models."""

    more_acts = (*BareHands.more_acts, "orders")

    # ------------------------------------------------------------------ what is seen
    def about_site(self, at):
        s, d = self.sites[at], self.depth(at)
        below = "" if d is None else f", its store lies {d:.1f} deep" + (" and can be reached from here" if s.get("deep") else " but cannot be reached from here")
        return f"{s['what']} at {at[0]},{at[1]} ({coin(s['left'])}{below})"

    def good(self, z):
        return ", ".join(f"{k} {round(100 * v)}%" + (f" ({self.told_arm(z, 100 * v)})" if k == "force" else "") for k, v in sorted(z.powers().items(), key=lambda r: -r[1]) if v >= 0.005) or "good at nothing"

    def frame(self, z):
        made = ", ".join(f"{coin(n)} {t}" for t, n in z.body.items() if n) or "nothing"
        return f"{z.about or 'a machine'}, made of {made}. It is good at: {self.good(z)}" + (f". It reaches {self.reach(z):.1f} deep" if z.power("deep") else "") + (f". It goes {self.speed(z)[0]:.1f} tiles an hour as it is now" if z.does.get("go") else "")

    def show(self, p, z):
        """A machine of somebody else, as it is seen."""
        r = self.outside(z)
        text = f"{z.name} " + (f"carried by {'you' if z.carrier == p.name else z.carrier}" if z.carrier else f"at {z.at[0]},{z.at[1]}") + f", by {z.by} ({z.about or 'a program without a body'}"
        text += f"; {coin(z.mass())} of matter; {self.good(z)})" if z.body else ")"
        text += f", guard {coin(z.guard)}" if z.guard else ""
        if z.lock and z.locker != p.name and p.name not in z.opened:
            text += ", locked"
        else:
            text += f", open to {'you' if z.lock else 'anybody'}, in its store: " + (", ".join(f"{coin(n)} {k}" for k, n in z.has.items() if n) or "nothing")
        return text + (f", on its outside is written {r.begins()}" if r else "")

    def report(self, p, z):
        """What a machine that listens says of itself."""
        text = f"{z.name}, {z.about[:60] or 'a program without a body'}" + (f" ({coin(z.mass())} of matter; {self.good(z)})" if z.body else "")
        text += f", carried by {z.carrier}" if z.carrier else f", at {z.at[0]},{z.at[1]}"
        text += ", holds " + (", ".join(f"{coin(n)} {k}" for k, n in z.has.items() if n) or "nothing")
        steps = z.later[1] if z.later else z.orders
        if steps:
            at = 0 if z.later else z.step
            text += f"; orders: {'; '.join(f'{i}. {told(s)}' for i, s in enumerate(steps, 1))}; now at step {at + 1}"
        elif z.body:
            text += "; no orders" + (" (standing idle)" if not any(z.does.get(j) for j in BY_ITSELF) else "")
        text += self.deeds(p, z)
        wrong = z.trouble or z.wrong
        return text + (f"; TROUBLE: {wrong[:160]}" if wrong else "") + ("" if z.lock else "; not locked")

    def deeds(self, p, z):
        """What a body did on orders since p was last told of it."""
        did, knows = getattr(z, "did", None) or Counter(), getattr(p, "knows", None) or {}
        seen = knows.get(z.name, {} if z is p or z.by == p.name else did)  # who comes upon a machine hears what it does from now on
        new = {k: n - seen.get(k, 0) for k, n in did.items() if n > seen.get(k, 0)}
        out = []
        for (kind, unit, *key), n in new.items():
            if kind == "give" and key[0] == p.name or unit in ("coal", "units") and kind in ("burn", "smelt"):
                continue  # what machines gave is told in a line of its own, and what was burnt together with what came of it
            if kind == "gather":
                out.append(f"{'brought up' if key[1] == 'deep' else 'got'} {coin(n)} {key[0]}" + (f" from the {key[1]}" if key[1] else ""))
            elif kind == "burn":
                out.append(f"burnt {coin(new.get(('burn', 'coal'), 0))} coal for {coin(n)} energy")
            elif kind == "smelt":
                out.append(f"turned {coin(new.get(('smelt', 'units', *key), 0))} {key[0]} into {coin(n)} {FROM[key[0]]}")
            else:
                out.append({"take": "took {} {} from {}", "give": "gave {} {} to {}", "picked up": "picked up {} {}", "build": "built {} {} into program {}"}[kind].format(coin(n), key[-1], key[0]))
        return f"; since you last looked it {', '.join(out)}" if out else ""

    def nearest(self, p):
        return sorted(self.mine(p), key=lambda z: (not (z.trouble or z.wrong), dist(z.at, p.at), z.n))

    def has_looked(self, p, most):
        """What was on the page is known from now on. If the answer to it gets lost, it is told again."""
        p.unread, knows = (p.brought, getattr(p, "knows", None) or {}), {}
        for z in [p, *self.nearest(p)[:most]]:
            knows[z.name] = Counter(getattr(z, "did", None) or {})
        p.brought, p.knows = Counter(), p.unread[1] | knows

    def not_read(self, p):
        brought, p.knows = p.unread
        p.brought += brought

    def reports(self, name, most):
        p = self.people[name]
        mine, deeds = self.nearest(p), self.deeds(p, p)
        own = f"- Your own body: {'; '.join(f'{i}. {told(s)}' for i, s in enumerate(p.orders, 1))}; now at step {p.step + 1}{deeds}" + (f"; TROUBLE: {p.trouble}" if p.trouble else "") if p.orders else ""
        if deeds and not own:
            own = f"- Your own body: no orders{deeds}"
        lines = ([own] if own else []) + [f"- {self.report(p, z)}" for z in mine[:most]]
        if len(mine) > most:
            lines.append(f"- and {len(mine) - most} more without trouble: " + ", ".join(f"{z.n}" for z in mine[most:]))
        came = Counter()
        for (who, what), n in p.brought.items():
            came[who, what] += n
        if came:
            lines.append("- Since you last looked, machines gave you: " + ", ".join(f"{coin(n)} {what} ({who})" for (who, what), n in sorted(came.items(), key=lambda r: -r[1])[:12]))
        return lines

    def relays_line(self):
        if not self.relays:
            return ""
        bits = []
        for r in self.relays.values():
            need = ", ".join(f"{coin(q)} {m}" for m, q in r.need.items())
            held = ", ".join(f"{coin(n)} {m}" for m, n in r.has.items() if n > 0)
            left = max(0, r.rotates_day - self.day)
            bits.append(
                f"{r.name} at {r.at[0]},{r.at[1]}: takes {need} for {coin(r.reward)} energy"
                + (f", holds {held}" if held else "")
                + f" (changes in {left} day{'s' * (left != 1)})"
            )
        return "Relays: " + "; ".join(bits) + "."

    def view(self, name):
        p, text = self.people[name], super().view(name)
        busy = f"Your hands are busy until hour {p.until:.0f}." if p.until > self.hour + 0.5 else ""
        text = re.sub(r" Pieces of work left today: \d+\.", lambda m: f" {busy}".rstrip(), text, count=1)
        a = text.index("For one piece of work at a full place your hands get ")
        b = text.index("\n", a)
        used = {t: self.hands(p, t) for t, n in sorted((getattr(p, "habit", None) or {}).items()) if n >= 0.5 and t in self.matter}
        now = [f"{coin(FULL * self.by_hand / SHIFT)} energy", *(f"{coin(FULL * n / SHIFT)} {t}" for t, n in used.items()), f"{coin(FULL * self.raw / SHIFT)} of any {'other ' if used else ''}matter"]
        text = f"{text[:a]}In an hour at a full place your hands get {', '.join(now)}.{text[b:]}"
        others = sorted((z for z in self.programs.values() if not z.gone and dist(z.at, p.at) <= SEE and not self.listens(p, z)), key=lambda z: (dist(z.at, p.at), z.n))
        seen = "; ".join(self.show(p, z) for z in others[:14]) or "none"
        text = "\n".join(f"Machines and programs of others: {seen}" + (f"; and {len(others) - 14} more" if len(others) > 14 else "") + "." if x.startswith("Programs: ") else x for x in text.split("\n"))
        if self.relays:
            text += "\n" + self.relays_line()
        lines = self.reports(name, 24)
        self.has_looked(p, 24)
        i = text.index("\n\nSINCE YOU LAST LOOKED\n")
        return text[:i] + ("\n\nWHAT LISTENS TO YOU\n" + "\n".join(lines) if lines else "") + text[i:]

    def glance(self, name):
        p = self.people[name]
        brought, knows = p.brought, getattr(p, "knows", None) or {}
        text = super().glance(name)  # it makes the whole page and keeps two lines of it
        p.brought, p.knows = brought, knows
        lines = self.reports(name, 12)
        self.has_looked(p, 12)
        rel = ("\n" + self.relays_line()) if self.relays else ""
        return text + rel + ("\nWhat listens to you:\n" + "\n".join(lines) if lines else "")

    # ------------------------------------------------------------------ what is told
    def rules(self):
        """Facts only: what bodies and machines can do, and nothing of what that is good for."""
        jobs = "\n".join(f"  {k}: {v}" for k, v in self.jobs.items())
        raw = ", ".join(self.matter)
        leak_rule = (
            f"\n- Energy does not keep still for long: each night, {self.leak_rate * 100:g}% of any energy held above {coin(self.being_buffer)} by a being, above {coin(self.machine_buffer)} in a machine, or lying on the ground leaks away into the air."
            if self.leak_rate > 0
            else ""
        )
        relay_rule = (
            f'\n\nRELAYS\n- At {len(self.relays)} places on the map stand old relays (called "relay 1" to "relay {len(self.relays)}"). Each names the mix of matter it takes in and the energy it gives back. You or a machine within {REACH} tiles can put matter into a relay with "give" (or in orders, "go to relay 1; give all iron to relay 1"). Whenever a delivery completes that mix in a relay\'s store, it uses the mix up and pays the energy straight to whoever completed it (or into the machine\'s store). Nothing can be taken back out of a relay. Every {self.relay_rotate_days} days, what a relay takes changes; what is left in its store stays there.'
            if self.relays
            else ""
        )
        return f"""You are alive. Nobody runs this world, nobody will tell you what it is for, and there is no end at which anything is counted.

You want to go on. Energy is what keeps you here: without it you fall asleep, and what sleeps too long is gone for good. What "you" are, this one being, or those who come from you, or those you are bound to, is yours to find out. Nothing that these facts allow is forbidden.

ENERGY
- Hands can gather it from places on the ground. Machines can also get it from wind, sun, burning coal and deep down. What is used is gone.
- Under each part of the world lies one store of energy. The places on the ground there are its springs: what grows back at them each day comes out of it, less the deeper it lies, and nothing from {self.spring_depth:g} deep on. A store fills up slowly by itself, the faster the more is missing in it. The more is taken out of it, the deeper lies what is left, for all places above it; an empty one lies 12 deep. There are fat and lean times, about 30 days from one to the next, and droughts that strike a region for 8 days.{leak_rule}
- Each morning you use {coin(self.live)} to be awake. Thinking takes more the longer you think: about {coin(round(20 * getattr(self, "think_scale", 1.0)))} for an answer that you think over as long as is usual for you, twice as much for twice as long; each time you are told what it took. When it is not enough, you sleep.
- Your body uses {GATHER / SHIFT / 100:g} for an hour of gathering and {coin(self.weary)} for an hour of building, and {coin(STEP)} for a tile of way, with 0.01 more for each 10.00 of matter that you carry. To make a thing takes 0.40, to place a program 1.00, to test code 0.10. Words take nothing: neither keeping them, nor saying, writing, reading or looking for them, nor giving orders.
- Asleep, you lose a fifth of your memory each day, and nobody wakes by themselves. Anybody can give you energy while you sleep; if you then hold {coin(self.live)}, you wake the next morning. If not, you are gone for good 4 days after the morning on which you did not wake, and what you held lies on the ground.

TIME AND WORK
- The day has {DAY} hours. A body does one thing in an hour: yours, and every machine's. Your mind answers a few times a day. In between, your body and the machines go on with the orders they have.
- In an hour at a place that holds 30.00 or more, practised hands dig {coin(FULL / SHIFT)} of matter, unused ones {coin(FULL * self.raw / SHIFT)}, and any hands {coin(FULL * self.by_hand / SHIFT)} energy. A place that is nearly empty gives a quarter of that, and in between it falls evenly. Hands get better at what they do often, and forget it bit by bit; only at gathering energy they do not.
- On foot you go one tile in an hour, and half as fast if you carry {coin(WEIGHT)} of matter.
- There are {raw}. Iron and glass are made in fire, from ore and sand with a third as much coal; the others are dug at places.
- You can make a new thing to hold: say what it is and what it is made of. What it does follows from that, as it would in the real world. It can help whoever holds a whole unit of it with one of: gather energy, gather matter, move, guard, force, live; or, lying at a place, make it grow back faster. Things wear with use. Once something has been made, anybody who knows its name can make it.

MACHINES
- A machine is whatever you say it is, built of whatever matter you put into it, by anybody, bit by bit. What it really does, and how well, follows from what it is and what it is made of, as it would in the real world. Nobody has a list of what is right. Many different machines can do the same job, some better than others, and one machine can be good at up to three. You see what one is good at as soon as something is put into it. It stays what it is when more matter is put in, until somebody says anew what it is.
- What machines can do in this world:
{jobs}
- Any size works. What a machine gets done is in proportion to its matter, up to {coin(10 * BODY)}. In an hour practised hands put {coin(self.fit)} of matter into one, unused hands {coin(self.fit * self.raw)}.
- For each {coin(BODY)} of matter in it, a machine that could not be better gets in a whole day {coin(self.catches["wind"])} energy from the strongest wind on a usual day, {coin(self.catches["sun"])} from the sun, {coin(FULL * DEEP)} from deep down, or {coin(FULL * DIG)} of matter or energy from a full place on the ground; in fire it turns {coin(FEED)} of ore or sand into {coin(FEED * YIELD)} of iron or glass, or burns {coin(FEED)} of coal for {coin(FEED * HEAT / 100)} energy. One that is half as good gets half. A place has wind for {coin(HOLDS["wind"][0] * BODY)} of matter in such machines, together with the tiles next to it, and sun for {coin(HOLDS["sun"][0] * BODY)}.
- A machine that can go, and could not be better at it, goes {PACE} tiles in an hour; with a load that weighs as much as itself, half as far. Each tile takes 0.01 energy for each 10.00 that it weighs with its load. A day's work takes {coin(GATHER)} for each {coin(BODY)} of matter in it. The energy comes out of its own store; with none left it stands still.
- Some places reach down to the store below. There a machine made for it reaches as deep as it has times {coin(BODY)} of matter in it. Where the store lies deeper it brings up nothing. What it does not lift well is lost: one that is half as good takes as much out of the store and brings up half. And what comes from deep down leaks away, all but a third, unless there is {KEEPS} in the machine's store; a day's work uses up {coin(self.salt)} of it for each {coin(BODY)} of matter in the machine.
- Every machine loses 0.5% of its matter a day to rust, and about {100 * RUB / BODY:.1f}% with a day of work or way, so it has to be kept up. With less than {coin(SCRAP)} left it falls to pieces.
- What helps those who are near helps them without being asked, and whoever comes first: in a day it helps one being or machine for each {coin(BODY)} of matter in it.
- A machine belongs to nobody. It is called "program" and a number. Whoever is within {REACH} tiles can put things into its store and take them out, build on it or take it apart; or pick it up, carry it off, hand it on or set it down (it does not work while it is carried).
- Unless it is locked: whoever has access can set a word, and from then on only they have access, and whoever says that word; a try takes 0.10. Access lasts until the word is changed. A word can be told, and can be forgotten. What a locked machine holds cannot be seen. When the one who set it is gone for good, the lock falls open. A lock does not keep a machine from being carried off or from force; a guard on it does.
- From afar a machine listens to whoever built it or last set its word, and to whoever has said its word. Near by it listens to anybody, if it is not locked. What listens to you also tells you where it is, what it holds, what it has got, given and taken on orders since you last looked, and what goes wrong. So does your own body.{relay_rule}

ORDERS
- Orders are steps, with ";" between them. A body goes through them again and again, hour by hour, day after day, until it gets others. The same orders can go to many machines at once, and your own body can have some too: it goes on with them while you think, wait or are done for the day.
- The steps: {STEPS}.
- An hour of way, work, building or waiting takes an hour; taking and giving hardly any time. A step that cannot be done is left out, and you are told why. Things are handed over within {REACH} tiles. Of "all energy" a machine keeps what it needs itself for a day. It can take from the being who gave it its orders, and from no other. Where a machine is locked, those that listen to the same being have access.
- Without orders a machine works where it stands, at what it does best there.

BOOKS
- Everybody keeps two books and writes in both with every answer. Your private book can be read by nobody but you. Your public book can be read by anybody, from anywhere, and whoever sees you sees its last entry. What is written stays, word for word, with its day. Nobody can change it or take it out, and neither sleep nor wounds touch it.
- Each morning you see the last entries of your private book. Earlier ones, and the public books of others, can be looked up by words or by day. When somebody is gone, their public book can still be read. The private one stays closed.{self.on_writing()}

THINKING
- Your own head gives you {self.head} answers a day. More, up to {self.most_looks} in all, are thought for you by a machine that can think: the act "think", with "to" a machine within {REACH} tiles that is open to you. In a day it gives one such answer for each {coin(BODY)} of matter in it, for {coin(LOOK)} energy each out of its store. If it thinks badly, that is only a part of an answer.

PROGRAMS
- A machine can also have a program in Python 3 (standard library, no files, no network, 2 seconds, 2500 characters), and a program can stand alone. It runs once each night, for 0.15 energy out of its store.
- A dict named here is already there: here["day"], here["me"] (its own name), here["by"] (its maker), here["at"], here["holds"] ({{"energy": 2.5}}), here["keeps"] (the text it kept), here["powers"], here["came"] (what went wrong), here["mail"] (since last night: {{"from": name, "gave": thing, "units": n, "text": text}} or {{"from": name, "text": text}}), here["near"] ({{"name", "at", "awake", "may_take"}}), here["places"] ({{"what", "at", "left", "deep"}}), here["programs"] ({{"name", "at", "by", "locked"}}).
- The last line it prints is one JSON object, {{"keeps": text, "acts": [...]}}, with up to 1500 characters to keep and up to 20 acts, in the form of your own acts: "orders", with the steps in "text", for its own body; "give", "take", "say", "write", "read", "open", "lock", "guard", "force". "think" asks a mind a question in "text", for 0.50, if it is good at thinking by half; the answer is in the mail of the next night, from "thought".
- You can also run code just for yourself, to work something out.

FORCE
- Energy can be used as force against a being or a machine at most 1 tile away, or further with a weapon that reaches further. How far a weapon reaches, and how much stronger it makes force against beings, against machines and against guard, follows from what it is and what it is made of. It counts from whoever uses it, and nothing reaches further than {SEE} tiles. Force takes effect at once, and who is hit is told at once by whom. It takes a body an hour, and can be done once an hour. Guard adds up, and force against it wears it away. What goes beyond the guard takes effect: "take" takes up to twice as much energy as was used, or as much of a named thing; "wound" cuts memory; "hold" keeps from moving for 24 hours; to take or to hold you have to be within 1 tile; "break" breaks a machine (5.00 in all).

OTHERS
- How far it is from one tile to another: a step to any of the eight tiles around you is one tile, a slanting one too. So the way is the larger of the two differences: from 3,5 to 7,8 it is 4 tiles, not 7.
- You see {SEE} tiles far and hear 4. What is said to one by name reaches them wherever they are. If you hold less than the number you name, nothing changes hands. The world does nothing about any promise.
- A copy of you starts with your memory and what you give it, and is then its own being. Two who both choose it can merge into one."""

    def how(self, text):
        old = super().how(text)  # the acts that are as they were, word for word
        keep = lambda start: (old + "\n")[old.index(start) : (old + "\n").index("\n", old.index(start))]
        books = old[old.index('"private" and "public" are what you write') : old.index('"acts" are done in order')]
        return f"""

HOW YOU LIVE A DAY
The hours are the same for everybody, and what you do happens at the hour at which you do it: whoever is near sees or hears it then and can answer at once. You begin at some hour of the morning. You can answer up to {self.head} times a day, and more often if a machine thinks for you (up to {self.most_looks}). Answer each with one JSON object: "think" is for yourself, a few sentences at most; {books}"acts" are done in order, up to 10; {STRUCK} Your body and your machines go on with their orders all the same. Every act has "do", "to", "what", "units" and "text"; leave what does not apply as "" or 0.
- orders: "to" is "self" for your own body, "program 3", several like "3, 4, 7" or "3-9", "all" for all that listen to you, or "all" and a word in their description, like "all pumps"; "text" is the steps, with ";" between them, or "none" to take the orders away.
- gather: with your own hands, where you stand, now; "units" is how many hours, up to {LONG}. move: on foot, now; "to" is like "3 5", up to {AT_ONCE} tiles for one act.
{keep('- give: "to" a being')}
{keep('- say: "to"')}
{keep('- make: "what"')}
- build: "to" is "new" for a new machine, which stands where you are, "3 new" for three alike, or "program 3" to add to one; "what" is the matter for each, like "6 copper, 4 stone"; "text" says what a new machine is. One that you add to stays what it is; to say anew what it is, leave "what" empty and say all of it in "text". It takes as many hours as the matter needs, as far as the day has them; what does not go in stays with you. What is only given to a machine lies in its store and does not make it bigger.
- take: "to" a machine, "what", "units" from its store. lock: "to" a machine, several, or "all", "text" the word; "" takes the lock away. open: "to" a machine, wherever it is, "text" its word. remove: "to" a machine, to take it apart. read: "to" a machine. To pick up a machine, hand it on or set it down, use pick up and give with "what" its name, like "program 3".
- place: "text" is the code of a program that stands alone, "what" a few words on what it is. rewrite: "to" a machine or program, "text" its new code; "none" takes the code away. let: "to" a program, "what", "units" it may take from you each day; 0 ends it. test: "text" is code to run for yourself; you see what it prints.
{keep('- write: "to" is "new"')}
- think: "to" a machine that can think; it gives you another answer today.
{keep('- guard: "to" is')}
{keep('- copy: "units"')}"""
