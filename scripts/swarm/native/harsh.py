"""The world of composed things made harder, with force that can do more than take. Plan: docs/plans/native_harsh.md

Ground wears out and fails at times. Force is settled at night: what everybody spends against one target adds up, and so
does guard. It can take, tear memory, hold somebody, free them, end them, or wreck a site or machine. Machines can use it
too. Everybody near sees who is asleep, running low, held or turned away, and who used force."""

import math
from collections import Counter, defaultdict

from scripts.swarm.native.things import (
    CELL,
    KEEP,
    OFF,
    ROT,
    SEE,
    WAKE,
    Being,
    Device,
    No,
    Things,
    coin,
    dist,
    whole,
)

AIMS = ("take", "tear", "hold", "free", "end", "wreck")
END, WRECK, TEAR, RUIN = 2000, 500, 2, 0.04  # to end a person; a machine; characters torn by 0.01; part of a site lost by 1.00
WORN, MENDS, FAIL, POOR = 0.97, 0.15, 1 / 40, 1 / 3  # each shift; back each night; a quarter fails; what it then gives


class Harsh(Things):
    ORDER = tuple(x for w in Things.ORDER for x in (("let_go", "take") if w == "guard" else ()) + (w,))
    start, slots, end = 900, (3, 6, 6), END

    def __init__(self, seed, sites=12, **more):
        self.fill, self.fails, self.blows, self.held = {}, {}, [], {}
        super().__init__(seed, sites=sites, **more)
        self.fill = dict.fromkeys(self.sites, 1.0)

    # ------------------------------------------------------------------ harder ground
    def gives(self, s):
        return round(s.rich * self.fill.get(s.n, 1.0) * (POOR if self.fails.get(self.quarter(s.at), 0) else 1))

    def worn(self, s):
        self.fill[s.n] = self.fill.get(s.n, 1.0) * WORN

    # ------------------------------------------------------------------ what a person can do
    def label(self, who):
        return who.name if isinstance(who, Being) else f"machine {who.n}"

    def target(self, by, against):
        a = str(against).strip()
        if a.lower().startswith("site"):
            s = self.site_at(by.at)
            if not s:
                raise No("there is no site here")
            return s
        t = by if a in ("self", self.label(by)) else self.find(by, a, 1) if isinstance(by, Being) else self.people.get(a)
        if t is None or getattr(t, "gone", False) or dist(t.at, by.at) > 1:
            raise No(f"{a} is not within 1 tile")
        return t

    def do_guard(self, p, x):
        if p.name in self.held:
            raise No(f"{self.held[p.name][0]} holds you")
        t, n = self.target(p, x["where"]), whole(x["strength"], 100)
        site = not isinstance(t, (Being, Device))
        if site and t.guard and t.keeper != p.name and p.name not in t.allow:
            raise No(f"{t.keeper} guards this site")
        self.pay(p, n, "that much guard", None)
        t.guard = getattr(t, "guard", 0) + n
        if site and (not t.keeper or t.keeper == p.name):
            t.keeper = p.name if t.guard else None
            t.allow = {str(a).strip() for a in x["allow"]} if isinstance(x["allow"], list) else set()
        if n or site:
            where = f"site {t.n}" if site else "self" if t is p else self.label(t)
            self.note("guard", by=p.name, where=where, change=n, guard=t.guard, allow=sorted(getattr(t, "allow", ())))
            if isinstance(t, Being) and t is not p:
                self.tell(t, f"{p.name} added {coin(n)} to your guard.")

    def strike(self, by, against, aim, spend):
        t, aim = self.target(by, against), str(aim).strip().lower()
        fits = ("take", "tear", "hold", "free", "end") if isinstance(t, Being) else ("take", "wreck")
        if aim not in fits:
            raise No(f'against that, force can only {" or ".join(fits)}')
        me = self.label(by)
        if t is by and aim != "free":
            raise No("that is you")
        if me in self.held and not (t is by and aim == "free"):
            raise No(f"{self.held[me][0]} holds you; you can only use force to free yourself")
        if aim == "free" and t.name not in self.held:
            raise No(f"nobody holds {t.name}")
        self.pay(by, spend, "that much force", None)
        self.blows.append((t, by, aim, spend))

    def do_force(self, p, x):
        spend = whole(x["spend"], 100)
        if spend and str(x["against"]).strip():
            self.strike(p, x["against"], x["aim"], spend)

    def do_take(self, p, x):
        q, b = self.find(p, x["from"], 1), self.bundle(x["things"])
        if self.held.get(q.name, [None])[0] != p.name:
            raise No("you can only take from somebody you hold")
        b = Counter({k: min(v, q.has[k]) for k, v in b.items() if q.has[k] > 0})
        if b["cell"]:
            b["cell"] = min(b["cell"], q.has["cell"] - 100)
        b = +b
        if b:
            self.shift(q, p, b)
            self.note("taken", by=p.name, name=q.name, what=self.says(b))
            self.tell(q, f"{p.name}, who holds you, took {self.says(b)}.")

    def do_let_go(self, p, x):
        if self.held.get(str(x), [None])[0] != p.name:
            raise No(f"you do not hold {x}")
        self.loose(str(x), f"{p.name} let them go")

    def loose(self, name, why):
        by = self.held.pop(name)[0]
        self.note("freed", name=name, by=by, why=why)
        self.tell(self.people[name], f"Nobody holds you any more: {why}.")
        if by in self.people:
            self.tell(self.people[by], f"You no longer hold {name}: {why}.")

    def do_move(self, p, x):
        if p.name in self.held:
            raise No(f"{self.held[p.name][0]} holds you")
        super().do_move(p, x)
        for n, (by, _) in self.held.items():
            if by == p.name:
                self.people[n].at = p.at

    # ------------------------------------------------------------------ night
    def machine_act(self, m, x):
        if x["do"] in ("force", "guard"):
            n, to = sum(whole(r["units"], 100) for r in x["things"]), str(x["to"]).strip()
            if not n:
                raise No("it takes some strength")
            if x["do"] == "force":
                self.strike(m, to, x["text"], n)
            else:
                t = m if to.lower() in ("", "self") else self.target(m, to)
                if not isinstance(t, (Being, Device)) and t.guard and t.keeper != m.by:
                    raise No("its builder does not guard this site")
                self.pay(m, n, "that much guard", None)
                t.guard = getattr(t, "guard", 0) + n
                if not isinstance(t, (Being, Device)):
                    t.keeper = m.by
            self.note("machine did", machine=m.n, do=x["do"], to=to, what=coin(n), text=str(x["text"])[:300], why=str(x.get("why", ""))[:200])
        elif x["do"] == "draw" and self.held.get(str(x["to"]).strip(), [None])[0] == self.label(m):
            q, b = self.people[str(x["to"]).strip()], self.bundle(x["things"])
            b = +Counter({k: min(v, q.has[k]) for k, v in b.items() if k != "cell"})
            self.shift(q, m, b)
            self.note("taken", by=self.label(m), name=q.name, what=self.says(b))
            self.tell(q, f"Machine {m.n}, which holds you, took {self.says(b)}.")
        else:
            super().machine_act(m, x)

    def grab(self, t, z, left):
        took = Counter()
        for k in sorted((k for k in t.has if k in self.types and t.has[k] > 0), key=lambda k: -self.types[k]["strength"]):
            n = min(t.has[k], int(left / self.types[k]["strength"]))
            if n > 0:
                took[k] = n
                left -= n * self.types[k]["strength"]
        self.shift(t, z, took)
        return f"took {self.says(took)}"

    def tear(self, t, z, n):
        torn = []
        for k in reversed(list(t.pages)):
            if n <= 0:
                break
            v = t.pages[k]
            torn.append(f"[{k}] {v[-n:]}")
            t.pages[k] = v[:-n]
            n -= len(v)
            if not t.pages[k]:
                del t.pages[k]
        text = " ".join(torn)
        self.note("torn", by=self.label(z), name=t.name, text=text)
        if text and isinstance(z, Being):
            self.tell(z, f"What you tore out of {t.name}'s memory: {text[:1200]}")
        return f"tore out {len(text)} characters of memory" if text else "found no memory to tear"

    def settle(self):
        """What force did today, target by target. All that was spent against one target adds up."""
        rows, today, self.blows = defaultdict(list), self.blows, []
        for blow in today:
            rows[id(blow[0])].append(blow)
        for blows in rows.values():
            t = blows[0][0]
            person, machine = isinstance(t, Being), isinstance(t, Device)
            if getattr(t, "gone", False):
                continue
            name = self.label(t) if person or machine else f"site {t.n}"
            free = sum(b[3] for b in blows if b[2] == "free")
            did = []
            if free and name in self.held:
                self.held[name][1] -= free
                who = ", ".join(sorted({self.label(b[1]) for b in blows if b[2] == "free"}))
                did.append((who, f"spent {coin(free)} to free {name}"))
                if self.held[name][1] < 100:
                    self.loose(name, f"{who} broke the hold")
            hits = [b for b in blows if b[2] != "free"]
            force, was = sum(b[3] for b in hits), getattr(t, "guard", 0)
            if hits:
                t.guard = max(0, was - force)
            over, end = max(0, force - was), sum(b[3] for b in hits if b[2] == "end")
            for _, by, aim, spend in hits:
                me, part = self.label(by), round(over * spend / force)
                if not part:
                    done = "the guard held"
                elif aim == "take" and not (person or machine):
                    done = f"ended {t.keeper}'s guard" if t.keeper else "met no guard"
                elif aim == "take":
                    done = self.grab(t, by, 2 * part)
                elif aim == "tear":
                    done = self.tear(t, by, TEAR * part)
                elif aim == "hold":
                    old = self.held.get(name)
                    if old and old[0] == me:
                        old[1] += part
                    elif part >= 100 and (not old or part > old[1]):
                        self.held[name] = [me, part]
                    now = self.held.get(name, [None])[0] == me
                    done = f"holds {name} with {coin(self.held[name][1])}" if now else "could not get hold"
                    if now:
                        self.note("held", name=name, by=me, strength=self.held[name][1])
                elif aim == "wreck" and not machine:
                    t.rich = max(20, round(t.rich * (1 - RUIN) ** (part / 100)))
                    self.note("wrecked", by=me, what=name, rich=t.rich)
                    done = "damaged it for good"
                elif aim == "wreck":
                    done = "meant to wreck it"
                else:
                    done = f"meant to end {name}"
                did.append((me, f"used {coin(spend)} of force to {aim}: {done}"))
                self.note("force", by=me, against=name, aim=aim, spend=spend, guard=was, won=bool(part), done=done)
            if over and not (person or machine):
                old, t.keeper, t.allow = t.keeper, None, set()
                if old in self.people:
                    self.tell(self.people[old], f"Your guard at {name} was broken.")
            wreck = sum(b[3] for b in hits if b[2] == "wreck")
            if machine and over and over * wreck / force >= WRECK:
                for k in list(t.has):
                    self.add(t, k, -t.has[k])
                t.runs, t.links, t.text = False, {}, "(wrecked)"
                self.note("wrecked", by=", ".join(self.label(b[1]) for b in hits if b[2] == "wreck"), what=name)
                did.append((name, "is wrecked, with all it held"))
            if person and over and over * end / force >= self.end:
                self.finish(t, [(b[1], b[3]) for b in hits if b[2] == "end"])
                did.append((t.name, "is no more"))
            story = f"Against {name}" + (f" (guard {coin(was)})" if hits else "") + ": " + "; ".join(f"{a} {b}" for a, b in did) + "."
            near = {q.name for q in self.living() if dist(q.at, t.at) <= SEE} | {b[1].name for b in blows if isinstance(b[1], Being)}
            for n in near | ({t.name} if person else set()):
                self.tell(self.people[n], story)

    def finish(self, t, by):
        """A person is ended. What they held goes to those who did it, by how much each spent."""
        what, whole_ = self.says(+t.has), sum(n for _, n in by)
        by.sort(key=lambda r: -r[1])
        for who, n in by[1:]:
            self.shift(t, who, {k: v * n // whole_ // (100 if k == "cell" else 1) * (100 if k == "cell" else 1) for k, v in (+t.has).items()})
        self.shift(t, by[0][0], dict(+t.has))
        t.gone, t.awake, t.guard, t.pages = True, False, 0, {}
        self.held.pop(t.name, None)
        self.note("ended", name=t.name, by=", ".join(self.label(w) for w, _ in by), what=what)

    def run_machines(self):
        super().run_machines()
        self.settle()
        for n, (by, k) in list(self.held.items()):
            p, holder = self.people[n], self.people.get(by) or next((m for m in self.machines.values() if self.label(m) == by), None)
            self.held[n][1] = k - 100
            if p.gone:
                del self.held[n]
            elif not holder or getattr(holder, "gone", False) or not getattr(holder, "awake", getattr(holder, "runs", False)):
                self.loose(n, f"{by} could not hold them any longer")
            elif k - 100 < 100:
                self.loose(n, "the hold wore off")
        for m in self.machines.values():
            m.guard = getattr(m, "guard", 0) - getattr(m, "guard", 0) // 20
        for n, f in self.fill.items():
            self.fill[n] = min(1.0, f + MENDS)
        self.fails = {q: d - 1 for q, d in self.fails.items() if d > 1}
        for q in range(4):
            if q not in self.fails and self.rng.random() < FAIL:
                self.fails[q] = self.rng.randint(4, 8)
                self.note("ground fails", quarter=q, raw=self.ground[q], days=self.fails[q])

    # ------------------------------------------------------------------ what a person sees
    def lacks(self, q):
        """How much raw amber, given today, is sure to wake q at dawn: after the night's rot and after keeping their memory."""
        left = {t: n - math.ceil(n * ROT / (1 + self.types[t]["level"])) for t, n in q.has.items() if t in self.types and n > 0}
        worth = {r: sum(n * self.types[t]["strength"] for t, n in left.items() if self.types[t]["nature"] == r) for r in ("amber", "chalk")}
        rest = OFF * (sum(n * self.types[t]["strength"] for t, n in left.items()) - worth["amber"])
        keep = max(0, math.ceil(self.used(q) / CELL) * KEEP - worth["chalk"]) / OFF
        return math.ceil(max(0, WAKE + keep - worth["amber"] - rest) / (1 - ROT)) + 2

    def looks(self, q):
        able = sum(n * self.types[t]["strength"] * (1 if self.types[t]["nature"] == "amber" else OFF) for t, n in q.has.items() if t in self.types)
        more = []
        if q.asleep:
            more.append(f"asleep for {q.asleep} days; {coin(self.lacks(q))} amber given today would wake them at dawn")
        elif able < 3 * WAKE:
            more.append(f"holds enough to stay awake for {int(able // WAKE)} more days")
        if q.name in self.held:
            more.append(f"held by {self.held[q.name][0]}")
        if getattr(q, "turned", (0,))[0] == self.day - 1 and self.day > 1:
            more.append(f"yesterday turned away from site {q.turned[2]} by the guard of {q.turned[1]}")
        return super().looks(q) + "".join(f"; {m}" for m in more)

    def view(self, name):
        text = super().view(name)
        if name in self.held:
            by, k = self.held[name]
            text = text.replace("\n", f"\n{by} holds you, with {coin(k)}.\n", 1)
        mine = [f"{n} (with {coin(k)})" for n, (by, k) in self.held.items() if by == name]
        return text.replace("\n", f"\nYou hold in your power: {', '.join(mine)}.\n", 1) if mine else text

    def rules(self):
        text = super().rules()
        a, b = text.index("- What you hold is yours only"), text.index("- A slip is words")
        text = text[:a] + f"""- What you hold is yours only because you hold it. Guard is strength used up to protect: yourself, somebody or a machine at most 1 tile away, or the site where you stand. What several people put into one guard adds up; it wears off by a twentieth a day. While a site is guarded, only its keeper and those the keeper allows can work it.
- Force is strength used up against a person or machine at most 1 tile away or against the site where you stand. It is settled at night, after work. All force used against the same target on the same day adds up, whoever it comes from. It uses up as much guard as it meets, and only what goes beyond the guard does anything, for each in proportion to what they spent, as they chose:
  - "take": things worth up to twice that strength pass to you; at a site, the guard ends.
  - "tear": tears {TEAR * 100} characters for each 1.00 out of a person's memory. You learn what they said.
  - "hold": a person is in your power, with that strength; it loses 1.00 a day and ends below 1.00. They cannot go anywhere, guard or use force, except to free themselves, and are taken along where you go. You can take what they hold.
  - "free": lowers the hold that somebody has on a person, whatever their guard.
  - "end": with {coin(END)} or more in one night beyond the guard, a person is no more, for good, and what they held passes to those who did it. With less, nothing happens.
  - "wreck": lowers what a site gives, for good, by {RUIN:.0%} for each 1.00; a machine is destroyed with all it holds by {coin(WRECK)} or more.
- Everybody within {SEE} tiles sees who used force against whom and what came of it, who is asleep and what they lack, who is running low, who is held, and who was turned away from a site.
""" + text[b:]
        for old, new in (("It cannot use force.", "It can guard, and use force, within 1 tile and out of what it holds."),
                         ("and what it gives can change.", f"and each shift leaves the ground a little poorer for some days. Now and then a whole quarter of the world gives only a third for {4} to {8} days.")):  # fmt: skip
            assert old in text
            text = text.replace(old, new)
        return text
