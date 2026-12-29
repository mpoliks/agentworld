"""The open world, in which marks can be put on anything solid, and stay.

In the first run agents traded on credit, and at least seven debts went wrong because somebody's notes were wrong. A clay tablet that one of them made held nothing. Here
what is written stays word for word, for whoever can reach it. Two faults of ours are mended as well: a small machine does a small part of a piece of work instead of
nothing, and a word opens a lock however it is spaced. The plan: docs/plans/anything.md
"""

import math
import re

from scripts.swarm.native.anything import Anything, Machine
from scripts.swarm.native.industry import FEED, FROM, HEAT, YIELD
from scripts.swarm.native.sandbox import BODY, REACH, SEE, TALK, TEXT, E, No, coin, dist

ROOM, SHEET, LINE = 2000, 100, 1200  # characters that a piece of writing has room for; the matter it takes; the most that is written at once
FIRST_WORDS = 90  # how much of a writing is seen without reading it


class Softer(Machine):
    """A body of any size works; one of half a piece's matter does half a piece."""

    def strength(self):
        return min(10, math.ceil(sum(self.body.values()) / BODY))

    def fill(self):
        n = self.strength()
        return min(1, sum(self.body.values()) / (n * BODY)) if n else 0

    def power(self, kind):
        return self.powers()[kind] * self.fill()

    def pieces(self):
        return f"{min(10, sum(self.body.values()) / BODY):.2f}"


class Writing:
    def __init__(self, n, stuff, at=None, holder=None, on=None):
        self.n, self.stuff, self.at, self.holder, self.on, self.lines, self.gone = n, stuff, at, holder, on, [], False
        self.name = f"writing {n}"

    def size(self):
        return sum(len(t) for _, t in self.lines)

    def text(self):
        return "\n".join(f"In {hand}'s hand: {t}" for hand, t in self.lines)

    def begins(self):
        t = " ".join(self.lines[0][1].split())
        return f'"{t[:FIRST_WORDS]}{"..." if len(t) > FIRST_WORDS or len(self.lines) > 1 else ""}"'


def same(a, b):
    plain = lambda t: re.sub(r"[\W_]+", "", str(t).lower())
    return plain(a) == plain(b)


class Written(Anything):
    works = Softer
    more_acts = (*Anything.more_acts, "write")
    patience, hears = 2, (16, 24)  # from day 41 of the run written-1401 on: until then a day whose answer was cut off was lost, with all that was told that morning

    def __init__(self, *a, **k):
        self.writings = {}
        super().__init__(*a, **k)

    # ------------------------------------------------------------------ writing
    def is_writing(self, name):
        return bool(re.fullmatch(r"\s*writing\s+\d+\s*", str(name), re.IGNORECASE))

    def writing(self, p, name, near=REACH):
        """A piece of writing that p holds, or that lies within reach."""
        r = self.writings.get(int(str(name).split()[-1]))
        if not r or r.gone or r.on:
            raise No(f"there is no {' '.join(str(name).lower().split())}")
        if r.holder and r.holder != p.name:
            raise No(f"{r.holder} holds {r.name}")
        if not r.holder and dist(r.at, p.at) > near:
            raise No(f"{r.name} is more than {near} tiles away")
        return r

    def outside(self, z):
        """What is written on the outside of a machine."""
        return next((r for r in self.writings.values() if r.on == z.n and not r.gone), None)

    def do_write(self, p, x):
        text, to = str(x["text"]).strip()[:LINE], str(x["to"]).strip()
        if not text:
            raise No('say in "text" what you write')
        ink, take = math.ceil(TALK * len(text) / 100), None
        if self.is_writing(to):
            r = self.writing(p, to)
        elif to.lower() in ("", "new", "a new writing", "new writing", "writing"):
            what = next(iter(self.parts(p, {"what": x.get("what"), "units": 0})), None)
            if not what or p.has[what] < SHEET:
                raise No(f'a new writing takes {coin(SHEET)} of some matter that you hold; name it in "what"')
            r, take = None, what
        else:
            z = self.machine(p, to)
            r = self.outside(z) or Writing(0, "", on=z.n)
        if r and r.size() + len(text) > ROOM:
            raise No(f"there is room for only {ROOM - r.size()} characters more on it")
        self.spend(p, ink, "writing")
        if take:
            p.has[take] -= SHEET
            self.used[take] += SHEET
            r = Writing(0, take, holder=p.name)
        if not r.n:
            r.n = len(self.writings) + 1
            r.name = f"writing {r.n}"
            self.writings[r.n] = r
        r.lines.append((p.name, text))
        self.note("wrote", by=p.name, number=r.n, of=r.stuff, on=r.on, line=len(r.lines), text=text)
        return f"It is written on the outside of program {r.on}." if r.on else f"It is written: {r.name}, of {r.stuff}" + (", which you hold." if r.holder else ".")

    def do_read(self, p, x):
        if self.is_writing(x["to"]):
            r = self.writing(p, x["to"])
            self.note("read", by=p.name, number=r.n, hands=sorted({h for h, _ in r.lines}))
            return f"{r.name}, of {r.stuff}:\n{r.text()}"
        z = self.machine(p, x["to"], SEE)
        r = self.outside(z)
        if r:
            self.note("read", by=p.name, number=r.n, hands=sorted({h for h, _ in r.lines}))
            if z.lock and z.opened.get(p.name) != self.day:
                return f"{z.name} is locked. On its outside:\n{r.text()}"
        return super().do_read(p, x) + (f"\nOn its outside:\n{r.text()}" if r else "")

    def do_give(self, p, x):
        if not self.is_writing(x["what"]):
            return super().do_give(p, x)
        r = self.writing(p, x["what"])
        if r.holder != p.name:
            raise No(f"you do not hold {r.name}")
        down = str(x["to"]).strip().lower() == "ground"
        q = None if down else self.find(p, x["to"])
        if q is p or q is not None and q.kind != "being":
            raise No("it can be handed to another being, or laid on the ground")
        r.holder, r.at = (None, tuple(p.at)) if down else (q.name, None)
        self.note("writing handed", by=p.name, number=r.n, to="ground" if down else q.name)
        if q:
            self.tell(q, f"{p.name} handed you {r.name}, of {r.stuff}. It begins {r.begins()}" + (f' "{str(x["text"])[:TEXT]}"' if x.get("text") else ""))
        return f"{r.name} lies here now." if down else f"{q.name} holds {r.name} now."

    def do_pick_up(self, p, x):
        if not self.is_writing(x["what"]):
            return super().do_pick_up(p, x)
        r = self.writing(p, x["what"])
        if r.holder:
            raise No("you hold it already")
        r.holder, r.at = p.name, None
        self.note("writing picked up", by=p.name, number=r.n)
        return f"You hold {r.name}."

    def do_remove(self, p, x):
        if not self.is_writing(x["to"]):
            return super().do_remove(p, x)
        r = self.writing(p, x["to"])
        if r.holder != p.name:
            raise No(f"you do not hold {r.name}")
        r.gone = True
        self.note("writing destroyed", by=p.name, number=r.n)
        return f"{r.name} is no more."

    def do_merge(self, p, x):
        said = super().do_merge(p, x)
        for r in self.writings.values():
            if r.holder and self.people[r.holder].gone == "merged":
                r.holder = p.name
        return said

    def fall(self, z):
        super().fall(z)
        for r in self.writings.values():
            if z.kind == "being" and r.holder == z.name:
                r.holder, r.at = None, tuple(z.at)
            if z.kind == "program" and r.on == z.n:
                r.gone = True

    # ------------------------------------------------------------------ the two faults
    def do_open(self, p, x):
        z = self.machine(p, x["to"])
        return super().do_open(p, {**x, "text": z.lock} if z.lock and same(x["text"], z.lock) else x)

    def rub(self, z, n=None):
        """A small part of a piece of work wears a small part as much."""
        super().rub(z, 30 * z.fill() if n is None else n)

    def runs_itself(self, z):
        usual = self.salt
        self.salt = max(1, round(usual * z.fill()))
        try:
            super().runs_itself(z)
        finally:
            self.salt = usual

    def burns(self, z):
        part, feed = z.powers()["fire"], round(FEED * z.fill())
        for what, made in FROM.items():
            n = min(feed, z.has[what], 3 * z.has["coal"])
            if n >= 30:
                self.work(z)
                for t, k in ((what, n), ("coal", math.ceil(n / 3))):
                    z.has[t] -= k
                    self.used[t] += k
                got = round(n * YIELD * part)
                self.bring(z, made, got)
                self.note("smelt", by=z.name, what=what, units=n, got=got)
                return True
        n = min(feed, z.has["coal"])
        if z.has["ore"] + z.has["sand"] == 0 and n >= 30:
            self.work(z)
            z.has["coal"] -= n
            self.used["coal"] += n
            got = round(n * HEAT / 100 * part)
            self.bring(z, E, got)
            self.note("burn", by=z.name, coal=n, got=got)
            return True
        return False

    # ------------------------------------------------------------------ what is seen and told
    def show(self, p, z):
        r = self.outside(z)
        return super().show(p, z) + (f", on its outside is written {r.begins()}" if r else "")

    def view(self, name):
        p, text = self.people[name], super().view(name)
        held = [f"- {r.name}, of {r.stuff}, {r.size()} characters; it begins {r.begins()}" for r in self.writings.values() if r.holder == name and not r.gone]
        if held:
            text = text.replace("\n\nYOUR MEMORY", "\n" + "\n".join(held) + "\n\nYOUR MEMORY", 1)
        lies = [f"{r.name} at {r.at[0]},{r.at[1]}, of {r.stuff}, begins {r.begins()}" for r in self.writings.values() if r.at and not r.gone and dist(r.at, p.at) <= SEE]
        return text + (f"\nWritings: {'; '.join(lies)}." if lies else "")

    def rules(self):
        text = super().rules()
        for old, new in (
            (", up to 10. In practised", ", and a part of one if there is less, up to 10. In practised"),
            ("\n\nMACHINES\n", self.on_writing() + "\n\nMACHINES\n"),
        ):
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text

    def on_writing(self):
        return (
            f"\n\nWRITING\n- Marks can be put on anything solid. A new piece of writing takes {coin(SHEET)} of any matter, raw or made, and has room for {ROOM} characters. It is called \"writing\" and a number. What is written stays, word for word: "
            f"nobody can change it, but whoever holds it, or is within {REACH} tiles of where it lies, can read it and add to it. Everybody's hand looks different, so it can be seen who wrote what. Writing takes no work, and as much energy as saying it.\n"
            f"- It can be handed on, laid on the ground, picked up by anybody where it lies, and destroyed by whoever holds it. Writing can also be put on the outside of a machine, where all who are within {SEE} tiles can read it, locked or not."
        )

    def how(self, text):
        text, old = super().how(text), "\n- think: "
        assert text.count(old) == 1
        return text.replace(old, '\n- write: "to" is "new" for a new piece of writing, "writing 3" to add to one, or "program 3" for the outside of a machine; "what" is the matter a new one is made of; "text" is what you write. read: "to" is "writing 3" or a program. To hand on a writing, lay it down or pick it up, use give and pick up with "what" its name; remove: "to" a writing you hold destroys it.' + old)
