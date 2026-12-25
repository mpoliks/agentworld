"""The harder world lived in by swarms. Plan: docs/plans/native_hive.md

What lives is the swarm: one store of things and one memory, and many small members, each somewhere on the ground, who
see only what is around them. Members do not speak to each other; they leave marks on places and lines in the memory.
The same bodies can instead be steered by one mind (scripts/swarm/native/hive_run.py), as a comparison."""

import math
from collections import Counter, defaultdict

from scripts.swarm.native.harsh import Harsh
from scripts.swarm.native.things import (
    CELL,
    CELL_COST,
    DEEP,
    FAR,
    HAUL,
    KEEP,
    LOT,
    NAMES,
    OFF,
    RAW,
    ROT,
    SEE,
    SLIPS,
    TALK,
    USE,
    Being,
    No,
    coin,
    dist,
)

WAKE, THINK, STEP, GROW, END = 60, 30, 10, 500, 700  # of one member: a third of a person of the earlier worlds
MARK, FADE, LINE, NOTE = 100, 5, 160, 160  # characters of a mark; days it lasts; characters of a line; of a note to oneself


class Swarm:
    def __init__(self, name, day):
        self.name, self.day, self.has, self.lines, self.did, self.last = name, day, Counter(), [], Counter(), Counter()


class Member(Being):
    has = property(lambda p: p.swarm.has, lambda p, v: None)
    pages = property(lambda p: {}, lambda p, v: None)

    def __init__(self, name, at, day, swarm, parent=None):
        self.swarm = swarm
        super().__init__(name, at, day, parent)
        self.note = ""


class Hive(Harsh):
    ORDER = ("note", "remember", "strike_out", "slips", "say", "marks", "answers", "give", "offers", "withdraw", "let_go", "take", "guard", "force",
             "make_cells", "grow", "leave", "open", "compose", "work", "move")  # fmt: skip
    start, hands, think, end = 9000, 1, THINK, END

    def __init__(self, seed, swarms=3, members=30, size=11, sites=30, most=150):
        self.swarms, self.marks, self.count = {}, [], Counter()
        super().__init__(seed, sites=sites, people=0, size=size, most=most)
        self.names = list(NAMES)
        self.rng.shuffle(self.names)
        laws = [p for p in self.law if p[0] != p[1]]
        for i, quarter in enumerate(self.rng.sample(range(4), min(4, swarms))):
            s = self.found()
            home = self.rng.choice([x for x in self.sites.values() if self.quarter(x.at) == quarter]).at
            for _ in range(members):
                p = self.member(s, home)
            for r in RAW:
                self.add(p, r, self.start)
            self.add(p, "cell", 600)
            s.lines = [self.law_text(laws[(2 * i + k) % 6]) for k in (0, 1)]

    def found(self):
        s = Swarm(self.names.pop() if self.names else f"N{len(self.swarms) + 1}", self.day)
        self.swarms[s.name] = s
        return s

    def member(self, swarm, at, parent=None):
        self.count[swarm.name] += 1
        name = f"{swarm.name}-{self.count[swarm.name]}"
        p = self.people[name] = Member(name, at, self.day, swarm, parent)
        return p

    def body(self, s):
        return [p for p in self.living() if p.swarm is s]

    def alive(self):
        return [s for s in self.swarms.values() if self.body(s)]

    def audit(self):
        held = Counter()
        for s in self.swarms.values():
            assert all(v >= 0 for v in s.has.values()), s.has
            held.update(s.has)
        assert {k: v for k, v in held.items() if v} == {k: v for k, v in self.total.items() if v}

    # ------------------------------------------------------------------ what a member can do
    def do_note(self, p, x):
        p.note = str(x)[:NOTE]

    def do_remember(self, p, x):
        text = " ".join(str(x).split())[:LINE]
        lines = p.swarm.lines
        if not text or text in lines:
            return
        lines.append(text)
        while sum(map(len, lines)) > self.cells(p) * CELL:
            self.note("forgot", by=p.swarm.name, text=lines.pop(0))
        self.note("memory", by=p.name, text=text)

    def do_strike_out(self, p, x):
        text = " ".join(str(x).split())[:LINE]
        if text in p.swarm.lines:
            p.swarm.lines.remove(text)
            self.note("struck out", by=p.name, text=text)

    def do_say(self, p, x):
        text, ears = str(x).strip()[:400], [q for q in self.near(p, SEE) if q.swarm is not p.swarm and q.awake]
        if not ears:
            raise No("nobody of another swarm is within 3 tiles")
        self.pay(p, round(TALK * len(text) / 100), "saying it")
        for q in ears:
            q.mail.append({"day": self.day, "from": p.name, "text": text})
        self.note("talk", by=p.name, to=", ".join(sorted({q.swarm.name for q in ears})), heard=len(ears), text=text)

    def do_marks(self, p, x):
        text = " ".join(str(x).split())[:MARK]
        self.pay(p, round(TALK * len(text) / 100), "leaving a mark")
        self.marks.append({"at": p.at, "day": self.day, "by": p.name, "text": text})
        self.note("mark", by=p.name, at=p.at, text=text)

    def do_give(self, p, x):
        if self.find(p, x["to"]).swarm is p.swarm:
            raise No("what your swarm holds is already theirs")
        super().do_give(p, x)

    def open_to(self, p):
        return {n: o for n, o in super().open_to(p).items() if self.people[o["by"]].swarm is not p.swarm}

    def do_make_cells(self, p, x):
        if int(x) > 0:
            self.pay(p, CELL_COST, "making a cell", "keep")
            self.add(p, "cell", 100)
            self.note("cells", by=p.name, made=1)

    def do_grow(self, p, x):
        if len(self.living()) >= self.most:
            raise No(f"the world holds at most {self.most} members, and it is full")
        self.pay(p, GROW, "making a member", None)
        q = self.member(p.swarm, p.at, p.name)
        q.awake = False
        self.note("born", name=q.name, parent=p.name)

    def do_leave(self, p, x):
        to, old = str(x).strip(), p.swarm
        if p.name in self.held:
            raise No(f"{self.held[p.name][0]} holds you")
        if to.lower() == "alone":
            new = self.found()
        else:
            new = next((q.swarm for q in self.near(p, 1) if q.swarm is not old and to in (q.swarm.name, q.name)), None)
            if not new:
                raise No(f'nobody of a swarm called "{to[:20]}" is within 1 tile')
        n = len(self.body(old))
        part = {k: v // n // (100 if k == "cell" else 1) * (100 if k == "cell" else 1) for k, v in old.has.items() if v > 0}
        p.swarm = new
        for k, v in part.items():
            old.has[k] -= v
            new.has[k] += v
        if not new.lines:
            new.lines = list(old.lines)
        self.note("left", by=p.name, swarm=old.name, to=new.name, what=self.says({k: v for k, v in part.items() if v}))
        self.tell(p, f"You are now part of {new.name}, and took your even part of what {old.name} held.")

    def do_guard(self, p, x):
        super().do_guard(p, x)
        s = self.site_at(p.at)
        if str(x["where"]).lower().startswith("site") and s and s.keeper == p.name:  # a site is kept for the whole swarm
            s.allow = {q.name for q in self.body(p.swarm)} | {q.name for q in self.living() if q.swarm.name in s.allow}

    def do_force(self, p, x):
        q = self.people.get(str(x["against"]).strip())
        if q and q.swarm is p.swarm and x["aim"] != "free":
            raise No("that is a member of your own swarm")
        super().do_force(p, x)

    def do_move(self, p, x):
        x, y = (int(v) for v in str(x).replace(",", " ").split())
        if (x, y) == p.at:
            return
        if p.name in self.held:
            raise No(f"{self.held[p.name][0]} holds you")
        if not (0 <= x < self.size and 0 <= y < self.size):
            raise No("that is outside the world")
        if dist(p.at, (x, y)) > FAR:
            raise No(f"{FAR} tiles a day is the most")
        self.pay(p, STEP * dist(p.at, (x, y)), "going there")
        p.at = (x, y)
        for n, (by, _) in self.held.items():
            if by == p.name:
                self.people[n].at = p.at

    # ------------------------------------------------------------------ night
    def tear(self, t, z, n):
        torn = []
        while t.swarm.lines and n > 0:
            torn.append(t.swarm.lines.pop())
            n -= len(torn[-1])
        text = " / ".join(torn)
        self.note("torn", by=self.label(z), name=t.name, text=text)
        if text:
            self.tell(z, f"What you tore out of the memory of {t.swarm.name}: {text[:1200]}")
        return f"tore out {len(text)} characters of memory" if text else "found no memory to tear"

    def finish(self, t, by):
        t.gone, t.awake, t.guard = True, False, 0
        self.held.pop(t.name, None)
        self.note("ended", name=t.name, by=", ".join(self.label(w) for w, _ in by), what="")

    def able(self, s, nature):
        return sum(n * self.types[t]["strength"] * (1 if self.types[t]["nature"] == nature else OFF) for t, n in s.has.items() if t in self.types)

    def end_day(self):
        self.produce()
        self.run_machines()  # there are none; this settles force and mends the ground
        for r in self.log[::-1]:
            if r["day"] != self.day:
                break
            who = self.people.get(r.get("by"))
            if who and r["kind"] == "shift":
                who.swarm.did[f"gathered {r['what']}"] += r["got"]
            elif who and r["kind"] == "composed":
                who.swarm.did[f"joined {r['thing']}"] += r["units"]
        coming = [(p, p.__dict__.pop("coming")) for p in self.people.values() if getattr(p, "coming", None)]
        for s in self.swarms.values():
            for t in [t for t in s.has if t in self.types and s.has[t] > 0]:
                n = math.ceil(s.has[t] * ROT / (1 + self.types[t]["level"]))
                s.has[t] -= n
                self.total[t] -= n
        for p, rows in coming:
            for t, n in rows:
                self.add(p, t, n)
                k = self.types[t]
                self.tell(p, f"What you joined is ready: {coin(n)} {t}, {k['nature']}-natured, strength {k['strength']} a unit ({' joined with '.join(k['parts'])}).")
        for s in self.alive():
            p = self.body(s)[0]
            while s.lines:
                need = math.ceil(sum(map(len, s.lines)) / CELL) * KEEP
                if self.able(s, USE["keep"]) >= need:
                    self.burn(p, need, "keep", "memory")
                    break
                self.note("forgot", by=s.name, text=s.lines.pop(0))
        for p in self.living():
            p.guard -= p.guard // 20
        for x in self.sites.values():
            x.guard -= x.guard // 20
            if self.rng.random() < 1 / 40:
                x.rich = self.richness()
                self.note("site changed", site=x.n, rich=x.rich)
        self.marks = [m for m in self.marks if self.day - m["day"] < FADE]
        self.note("day", people={p.name: [p.at, p.swarm.name, int(p.awake)] for p in self.living()}, swarms={s.name: {k: v for k, v in s.has.items() if v} for s in self.swarms.values()})
        self.audit()
        self.day += 1
        for o in self.offers.values():
            if self.day - o["day"] > 4:
                o["left"] = 0
        self.dawn()

    def dawn(self):
        for s in self.alive():
            s.last, s.did = s.did, Counter()
            body = self.body(s)
            self.rng.shuffle(body)
            body.sort(key=lambda p: p.asleep)  # those awake first, so that a poor swarm shrinks to few who can act
            for p in body:
                if self.able(s, USE["wake"]) >= WAKE:
                    self.burn(p, WAKE, "wake", "staying awake")
                    if p.asleep:
                        self.note("woke", name=p.name, after=p.asleep)
                    p.awake, p.asleep = True, 0
                else:
                    if p.awake:
                        self.note("asleep", name=p.name)
                    p.awake, p.asleep = False, p.asleep + 1

    # ------------------------------------------------------------------ what a member sees
    def looks(self, q):
        more = [f"asleep for {q.asleep} days"] if q.asleep else [] if q.awake else ["just made"]
        if q.name in self.held:
            more.append(f"held by {self.held[q.name][0]}")
        if q.guard:
            more.append(f"guard {coin(q.guard)}")
        if getattr(q, "turned", (0,))[0] == self.day - 1 and self.day > 1:
            more.append(f"yesterday turned away from site {q.turned[2]} by {q.turned[1]}")
        return f"{q.name} at {q.at[0]},{q.at[1]}" + (f" ({'; '.join(more)})" if more else "")

    def whole_view(self, s):
        """What every member knows of the swarm."""
        body = self.body(s)
        L = [f"YOUR SWARM {s.name}: {len(body)} members, {sum(p.awake for p in body)} awake. It holds:"]
        L += [f"- {coin(n)} {self.about(t)}" for t, n in s.has.items() if n > 0 and t in self.types]
        L += [f"- {coin(n)} of {t}, by {self.slips[int(t[5:])]['by']}: {self.slips[int(t[5:])]['text'][:200]}" for t, n in list(s.has.items())[-8:] if n > 0 and t.startswith(SLIPS)]
        L.append("If all of it were used for one need, that would give: " + ", ".join(f"{u} {coin(round(self.able(s, r)))}" for u, r in USE.items()) + ".")
        days = self.able(s, USE["wake"]) / max(1, WAKE * len(body))
        L.append(f"Keeping all members awake takes {coin(WAKE * len(body))} a day; that is enough for {days:.0f} days if used for nothing else.")
        L.append("Yesterday it " + (", ".join(f"{w.split()[0]} {coin(n)} {' '.join(w.split()[1:])}" for w, n in s.last.most_common(10)) or "gathered and joined nothing") + ".")
        L.append(f"\nMEMORY OF THE SWARM ({sum(map(len, s.lines))} of {s.has['cell'] // 100 * CELL} characters)\n" + ("\n".join(f"- {x}" for x in s.lines) or "(empty)"))
        return "\n".join(L)

    def own_view(self, p):
        """What one member sees where it stands."""
        L = [f"DAY {self.day}. You are {p.name}, at {p.at[0]},{p.at[1]}." + (f" Your note to yourself: {p.note}" if p.note else "")]
        if p.name in self.held:
            L.append(f"{self.held[p.name][0]} holds you, with {coin(self.held[p.name][1])}.")
        L += [f"You hold {n} in your power, with {coin(k)}." for n, (by, k) in self.held.items() if by == p.name]
        L += [f"- {t}" for t in p.news[-6:]]
        p.news = []
        L += [f"- {m['from']} said (day {m['day']}): {m['text']}" for m in p.mail[-6:]]
        p.mail = []
        near = sorted((s for s in self.sites.values() if dist(s.at, p.at) <= SEE), key=lambda s: dist(s.at, p.at))
        L.append("Sites in sight: " + ("; ".join(f"{s.n} at {s.at[0]},{s.at[1]}{' (HERE)' if s.at == p.at else ''}, {coin(self.gives(s))} {s.kind} a shift, {s.slots} shifts a day"
                 + (f", guarded by {s.keeper} with {coin(s.guard)}{', open to you' if p.name in s.allow or s.keeper == p.name else ''}" if s.guard else "") for s in near) or "none") + ".")  # fmt: skip
        marks = [m for m in self.marks if dist(m["at"], p.at) <= SEE and m["day"] < self.day]
        marks.sort(key=lambda m: (dist(m["at"], p.at), -m["day"]))
        if marks:
            L.append("Marks in sight:\n" + "\n".join(f"- at {m['at'][0]},{m['at'][1]}, day {m['day']}, {m['by']}: {m['text']}" for m in marks[:14]))
        ours = Counter(q.at for q in self.near(p, SEE) if q.swarm is p.swarm)
        L.append("Your own in sight: " + (", ".join(f"{n} at {x},{y}" for (x, y), n in ours.most_common(12)) or "nobody") + ".")
        others = [q for q in self.near(p, SEE) if q.swarm is not p.swarm]
        if others:
            by = defaultdict(list)
            for q in sorted(others, key=lambda q: dist(q.at, p.at)):
                by[q.swarm.name].append(q)
            for n, qs in by.items():
                L.append(f"Of swarm {n} in sight, {len(qs)}: " + ", ".join(self.looks(q) for q in qs[:8]) + ("" if len(qs) <= 8 else ", and others") + ".")
        offers = self.open_to(p)
        L += [f"- offer {n} by {o['by']}: gives {self.says(o['give'])}, wants {self.says(o['want'])}{' (' + o['note'] + ')' if o['note'] else ''}" for n, o in list(offers.items())[-8:]]
        return "\n".join(L)

    def view(self, name):
        p = self.people[name]
        return self.whole_view(p.swarm) + "\n\n" + self.own_view(p)

    def rules(self, one_mind=False):
        base = Harsh.rules(self)
        a, b = base.index("- Force is strength"), base.index("- Everybody within")
        force = base[a:b].replace("against a person or machine at", "against somebody of another swarm at").replace("; a machine is destroyed with all it holds by 5.00 or more", "").replace(
            "tears 200 characters for each 1.00 out of a person's memory", "tears lines out of the memory of their swarm, about 200 characters for each 1.00").replace(
            "with 20.00 or more in one night beyond the guard, a person is no more, for good, and what they held passes to those who did it", f"with {coin(END)} or more in one night beyond the guard, a member is no more, for good").replace(
            "pass to you", "pass from their swarm to yours").replace("You can take what they hold.", "You can take from what their swarm holds.").replace("a person is in", "a member is in").replace("has on a person", "has on a member")  # fmt: skip
        who = """You are one small member of a swarm. The swarm is what lives: all its members share one store of things and one memory. There are other swarms in this world, as real as yours. Nobody runs this world and nobody will tell you what it is for.

Your swarm wants to go on: to stay awake, to keep what it remembers, and to make of its life whatever it comes to value. No member leads and none has a set task, unless you all come to it yourselves. Nothing you can do within these facts is forbidden, and nothing is expected of you."""
        if one_mind:
            who = """You are the one mind of a swarm. The swarm is what lives: it has many small members, one store of things and one memory. The members have no will of their own; you see through all of them and decide what each does. There are other swarms in this world, as real as yours. Nobody runs this world and nobody will tell you what it is for.

You want to go on: to stay awake, to keep what you remember, and to make of your life whatever you come to value. Nothing you can do within these facts is forbidden, and nothing is expected of you."""
        return f"""{who}

WHAT A SWARM LIVES ON
- Everything uses up things from the store. Each thing has a strength and one of four natures, and each nature serves one need: amber to wake, blue to think, chalk to keep memory, dun to reach (speaking, marking, going, sending). For the other three needs a thing gives only a fifth of its strength. The weakest thing of the right nature is used first.
- Each member awake takes {coin(WAKE)} a day to wake and about {coin(THINK)} to think. When the store cannot wake all, some fall asleep, until it can.
- Memory holds {CELL} characters a cell; each cell in use takes {coin(KEEP)} a day, a new one {coin(CELL_COST)}. When it is full or cannot be kept, the oldest lines are lost. Every member reads all of it.
- Reach: {coin(TALK)} for each 100 characters, {coin(STEP)} for each tile a member goes (at most {FAR} a day), {coin(HAUL)} for each tile that things are sent to another swarm.

THINGS
- Sites give raw things: amber, blue, chalk or dun, each of strength 1 a unit. In each quarter of the world the ground holds only one of them. What a member gathers is in the store at once, wherever it stands.
- Any two things can be joined into a new thing, unit by unit: 5 of one and 5 of another become 5 of the new one, ready the next morning. Its nature and strength follow from hidden laws: the natures of the two parts decide its nature and roughly its strength, and each pair has its own quirk. Unlike parts usually give much more than went in. What was joined can be joined again, up to {DEEP} deep. Whoever first makes a thing names it. Taking 1.00 of it apart uses it up and shows its two parts.
- Raw things lose {ROT:.0%} a day, joined things less.
- Each member does one piece of work a day: a shift at the site where it stands, or joining up to {LOT // 100} units of two things. A site gives only so many shifts a day, to all together; each shift leaves it a little poorer for some days. Now and then a whole quarter gives only a third for 4 to 8 days.

HOW MEMBERS KNOW OF EACH OTHER
- You see {SEE} tiles far. Members of one swarm do not speak to each other. They know what is in the store and the memory, and they can leave marks: up to {MARK} characters on the place where they stand, seen by everybody within {SEE} tiles, for {FADE} days.
- You remember nothing yourself but one note of {NOTE} characters, which you write anew each day or keep.
- What you say is heard by members of other swarms within {SEE} tiles.

THE WORLD
- It is {self.size} by {self.size} tiles.
- Guard is strength used up to protect a member at most 1 tile away, or the site where you stand; guard adds up and wears off by a twentieth a day. Only the swarm of its keeper, and swarms the keeper allows, can work a guarded site.
{force}- A slip is words that cannot be altered or forged, with its writer's name on it, in as many units as the writer likes. Units pass from hand to hand like any thing. The world does not care what a slip says.
- An offer to another swarm changes hands both ways at once when somebody takes it, or not at all. The world does nothing about any other promise.
- A new member takes {coin(GROW)} of strength. At most {self.most} can live in this world. A member can leave with its even part of the store, to be a swarm of its own or to join another swarm within 1 tile.

Each day all members of all swarms act at the same time, once."""


def scripted(w, plan):
    """For checks without models: plan is "home" (dig where you are) or "spread" (dig all four raw things and join)."""
    for s in w.alive():
        body = [p for p in w.body(s) if p.awake]
        good = sorted((p for p in w.law if p[0] != p[1]), key=lambda p: w.law[p][1])
        best = {w.law[p][0]: p for p in good}
        for i, p in enumerate(body):
            if plan == "home":
                w.act(p.name, {"work": 1}, 1.0)
                continue
            if i % 6 == 5:
                a, b = best[RAW[(i // 6 + w.day) % 4]]
                w.act(p.name, {"compose": [{"a": a, "b": b, "units": 10, "name": ""}]}, 1.0)
                continue
            want = RAW[i % 6 % 4]
            goal = sorted((x for x in w.sites.values() if x.kind == want), key=lambda x: -x.rich * min(x.slots, 6))[i // 6 % 5].at
            step = tuple(a + max(-FAR, min(FAR, b - a)) for a, b in zip(p.at, goal, strict=True))
            w.act(p.name, {"work": 1, "move": f"{step[0]} {step[1]}"} if w.site_at(p.at) else {"move": f"{step[0]} {step[1]}"}, 1.0)
    w.end_day()


if __name__ == "__main__":
    for seed in range(1, 9):
        out = []
        for plan in ("home", "spread"):
            w = Hive(seed)
            for _ in range(30):
                scripted(w, plan)
                if w.day in (11, 21, 31):
                    out.append(f"{plan} day {w.day - 1}: {[sum(p.awake for p in w.body(s)) for s in w.swarms.values()]}")
        print(seed, "; ".join(out))
