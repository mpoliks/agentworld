"""The written world, in which everybody keeps two books all the time, a private one and a public one.

In the first 109 days of written-1401 beings kept no history: 7 of 10 mornings began with a note older than a day, every new note took the place of the old one,
and debts went wrong because nobody could look up what had happened. Here an answer has two more parts, and what stands in them is kept for good, in the being's
own words. We add nothing to it and correct nothing in it. The plan: docs/plans/anything.md
"""

import math
import re
from typing import ClassVar

from scripts.swarm.native.sandbox import SEE, TALK, No, coin, dist
from scripts.swarm.native.written import Written

ENTRY, MORNING, OWN, GLANCE, FOUND = 800, 2400, 600, 160, 1600  # characters: an entry at most; of the private book each morning; of one's public book; of the books of others in sight; of what is looked up
MINE, OPEN = ("private", "private book", "my private book", "my book", "my books", "me", "myself"), ("public", "public book", "my public book")

EVERY_TIME = (
    '"acts" are done in order, up to 10; "private" and "public" are what you write in your two books, every time: what has happened since you last wrote and what came of it, what you do now and why, and what holds from now on, '
    f"in whole sentences, with names and numbers, so that a reader who knows nothing else of it understands it, each at most {ENTRY} characters. What comes of the acts in an answer you learn only after it; "
)


def shown(entries):
    return "\n".join(f"- day {d}: {t}" for d, t in entries)


def newest(entries, room):
    """The last entries that have room together, at least one, in their order."""
    out = []
    for d, t in reversed(entries):
        room -= len(t)
        if out and room < 0:
            break
        out.append((d, t))
    return out[::-1]


class Recorded(Written):
    writes = ("private", "public")
    rooms: ClassVar = {"private": MORNING, "public": OWN, "found": FOUND}

    def __init__(self, *a, **k):
        self.books = {}
        super().__init__(*a, **k)

    @classmethod
    def take_over(cls, w):
        """A world that has lived without books goes on with them. The private ones begin with the notes that their owners wrote themselves, word for word."""
        w.__class__, w.books = cls, {}
        for e in w.log:
            if e["kind"] == "remember" and not w.people[e["by"]].gone:
                w.book(e["by"])["private"].append((e["day"], f"My note: {e['text']}"))
        w.note("books begin", notes={n: len(b["private"]) for n, b in w.books.items()})
        for p in w.living():
            n = len(w.book(p.name)["private"])
            w.tell(p, "From today on you have two books, a private one and a public one." + (f" The {n} notes that you wrote until now stand in the private one." if n else ""))
        return w

    def book(self, name):
        return self.books.setdefault(name, {"private": [], "public": []})

    # ------------------------------------------------------------------ writing and looking up
    def write_down(self, p, x):
        """What stands in an answer for the two books. Says what was not kept."""
        said, kept = [], {}
        for k in self.writes:
            t = str(x.get(k) or "").strip()
            if len(t) > ENTRY:
                said.append(f"Your {k} book took only the first {ENTRY} characters.")
            if t:
                kept[k] = t[:ENTRY]
                self.book(p.name)[k].append((self.day, kept[k]))
            else:
                said.append(f"You wrote nothing in your {k} book.")
        self.note("book", by=p.name, **kept)
        return said

    def do_remember(self, p, x):
        said = super().do_remember(p, x)
        if p.memory.strip():
            self.book(p.name)["private"].append((self.day, f"My note: {p.memory}"))
        return said

    def do_read(self, p, x):
        to = " ".join(str(x["to"]).lower().split())
        if to in MINE or to == p.name.lower():
            return self.look_up(p, p.name, "private", x["text"])
        if to in OPEN:
            return self.look_up(p, p.name, "public", x["text"])
        name = re.sub(r"('s)?( public)?( book)?$", "", to)
        q = next((q for n, q in self.people.items() if n.lower() == name and q.gone != "merged"), None)
        if not q:
            return super().do_read(p, x)
        if dist(q.at, p.at) > SEE:
            raise No(f"the public book of {q.name} is more than {SEE} tiles away")
        return self.look_up(p, q.name, "public", x["text"])

    def look_up(self, p, whose, which, text):
        every, words = self.book(whose)[which], re.findall(r"\w+", str(text).lower())
        name = f"your {which} book" if whose == p.name else f"the public book of {whose}"
        has = lambda entry, ask: [bool(re.search(rf"\b{re.escape(a)}\b", f"day {entry[0]} {entry[1]}".lower())) for a in ask]
        found = [e for e in every if all(has(e, words))] or [e for e in every if any(has(e, [a for a in words if len(a) > 3]))]
        some = newest(found, self.rooms["found"])
        if some:
            self.spend(p, math.ceil(TALK * sum(len(t) for _, t in some) / 400), "looking up")
        self.note("looked up", by=p.name, whose=whose, which=which, words=" ".join(words), found=len(found), shown=len(some))
        if not some:
            return f"In {name} there is nothing" + (" with these words." if words and every else " yet.")
        return f"In {name}, {len(found)} of {len(every)} entries" + (f" have these words; the last {len(some)}" if words else f"; the last {len(some)}") + f":\n{shown(some)}"

    def do_copy(self, p, x):
        before = set(self.people)
        said = super().do_copy(p, x)
        for n in set(self.people) - before:
            self.book(n)["private"] = list(self.book(p.name)["private"])
        return said

    def do_merge(self, p, x):
        before = {n for n, q in self.people.items() if q.gone == "merged"}
        said = super().do_merge(p, x)
        for n in {n for n, q in self.people.items() if q.gone == "merged"} - before:
            for k in self.writes:
                self.book(p.name)[k] = sorted(self.book(p.name)[k] + self.book(n)[k], key=lambda e: e[0])
        return said

    # ------------------------------------------------------------------ what is seen and told
    def view(self, name):
        p, text = self.people[name], super().view(name)
        own, out = self.book(name), ""
        for k, room in (("private", self.rooms["private"]), ("public", self.rooms["public"])):
            fresh = [e for e in own[k] if e[1] != f"My note: {p.memory}"]
            some = newest(fresh, room)
            first = f"{len(own[k])} entries, the first of day {own[k][0][0]}; here are the last {len(some)}" if some else "empty" if not own[k] else "only your note"
            out += f"\n\nYOUR {k.upper()} BOOK ({first})" + (f"\n{shown(some)}" if some else "")
        i = text.index("\n\nSINCE YOU LAST LOOKED\n")
        text = text[:i] + out + text[i:]
        near = sorted((q for q in self.people.values() if q is not p and q.gone != "merged" and dist(q.at, p.at) <= SEE and self.book(q.name)["public"]), key=lambda q: (bool(q.gone), dist(q.at, p.at)))
        lines = []
        for q in near[:14]:
            d, t = self.book(q.name)["public"][-1]
            t = " ".join(t.split())
            lines.append(f"- {q.name}{f', who is gone; it lies at {q.at[0]},{q.at[1]}' if q.gone else ''}, day {d}: {t[:GLANCE]}{'...' if len(t) > GLANCE else ''}")
        return text + ("\nPublic books in sight, the last entry of each:\n" + "\n".join(lines) if lines else "")

    def rules(self):
        text, old = super().rules(), "\n\nWORK AND MATTER\n"
        assert text.count(old) == 1
        return text.replace(old, self.on_books() + old)

    def on_books(self):
        return (
            f"\n\nBOOKS\n- Everybody keeps two books and writes in both with every answer. Your private book can be read by nobody but you. Your public book can be read by anybody within {SEE} tiles, and whoever sees you sees its last entry. "
            "What is written stays, word for word, with its day. Nobody can change it or take it out, and neither sleep nor wounds touch it. Writing in the books costs nothing.\n"
            f"- Each morning you see the last entries of your private book. Earlier ones, and the public books of others, can be looked up by words or by day, for {coin(TALK)} energy for each 400 characters that you get to read.\n"
            "- When somebody is gone, their public book lies where they were, and can still be read there. The private one stays closed."
        )

    def how(self, text):
        text = super().how(text)
        for old, new in (
            ('"acts" are done in order, up to 10; ', EVERY_TIME),
            ('remember: "text" becomes your whole memory, so repeat in it what you want to keep. You know nothing of earlier days but what is in it.', 'remember: "text" becomes the note that you see first each morning, in place of the one before, which stays in your private book. You know nothing of earlier days but that note and what stands in your books.'),
            ('read: "to" is "writing 3" or a program.', 'read: "to" is "private" or "public" for your own books, a name for the public book of somebody near, "writing 3", or a program; for a book, "text" is words or a day to look for, like "salt Usk" or "day 12", or "" for the last entries.'),
        ):  # fmt: skip
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text
