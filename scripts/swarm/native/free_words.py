"""The same worlds with words that cost nothing and reach everywhere. Matter still has to be carried, and thinking is still paid for.

In the first 41 days of live-shared-1502 fifty beings wrote 4,606 entries in their books, looked something up 90 times and wrote 39 times on something that others could
read. That was our doing: a long note on a tablet cost more than a day awake, it could be read from 2 tiles away, a public book from 4, and a tablet was full after 2,000
characters. One being died for want of 0.10 energy, the price of keeping its own note. Here whatever is written can be read, searched and added to from anywhere by anybody.
The rules also say here what every act takes and how way is counted. Before, nobody was told, and most reckoned a slanting way as far too long.
The plan: docs/plans/free_words.md
"""

import re
from typing import ClassVar

from scripts.swarm.native.anything import GATHER, WEARY
from scripts.swarm.native.live import Live
from scripts.swarm.native.recorded import ENTRY, MINE, OPEN, newest
from scripts.swarm.native.sandbox import (
    FADE,
    FAR,
    HEAR,
    MAKE,
    PAGE,
    PAGE_COST,
    PLACE,
    REACH,
    SEE,
    STEP,
    TALK,
    TEST,
    E,
    No,
    coin,
    dist,
)
from scripts.swarm.native.sandbox_run import STEPS, THINK
from scripts.swarm.native.written import ROOM, Writing

FREE = ("speaking", "writing", "looking up")
WORDY = ("say", "write", "remember")  # acts whose text is no thinking
SAID, POST, READ = 1200, 2400, 4000  # characters: of what is said at once; of what is written at once; of what is shown when one reads
FRESH, SINCE, BEGUN = 2400, 1200, 8  # characters of new lines shown each morning, and with each later answer; how many newly begun writings are told of
LAST = round(1 / FADE) - 1  # days from the morning on which one does not wake to the one on which it is gone
FOLLOWED = 12  # how many writings without anything new are named each morning


def flat(text, most):
    t = " ".join(str(text).split())
    return t[:most] + ("..." if len(t) > most else "")


class Open(Writing):
    """A writing that lies nowhere and that nobody owns."""

    def __init__(self, n, by, day):
        super().__init__(n, "")
        self.by, self.day, self.days = by, day, []

    def add(self, day, hand, text):
        self.lines.append((hand, text))
        self.days.append(day)

    def shown(self, i):
        return f"day {self.days[i]}, {self.lines[i][0]}: {self.lines[i][1]}"


class FreeWords(Live):
    hears = (24, 60)
    thinks, plain_again = 5000, True  # with so much to read, the slowest model thinks until it is cut off, at 8,000 tokens as at 14,000; then it is asked again to answer at once
    tells_thought = True
    rooms: ClassVar = {"private": 6000, "public": 1200, "found": READ}

    def __init__(self, *a, **k):
        self.follows = {}  # of each being: the writings it began, read or wrote on, and how many lines of each it has seen
        super().__init__(*a, **k)

    # ------------------------------------------------------------------ what words cost
    def spend(self, who, n, why):
        if why not in FREE:
            super().spend(who, n, why)

    def cost(self, p, kind, n):
        return 0 if kind == "remember" else super().cost(p, kind, n)

    def unthought(self, x):
        acts = x.get("acts") if isinstance(x.get("acts"), list) else []
        return super().unthought(x) + sum(len(str(a.get("text") or "")) for a in acts if isinstance(a, dict) and a.get("do") in WORDY)

    # ------------------------------------------------------------------ saying
    def do_say(self, p, x):
        text, to = str(x["text"]).strip(), str(x["to"]).strip()
        if not text:
            raise No("there was nothing to say")
        everybody = to.lower() in ("", "all", "everyone", "anyone")
        ears = [q for q in self.people.values() if q is not p and q.awake and not q.gone and dist(p.at, q.at) <= HEAR] if everybody else [self.find(p, to, 10**6)]
        if not ears:
            raise No("nobody is near enough to hear")
        text, cut = text[:SAID], len(text) > SAID
        for q in ears:
            q.mail.append({"from": p.name, "text": text} if q.kind == "program" else f"{p.name} said{' to all near' if everybody else ''} (day {self.day}): {text}")
        self.note("say", by=p.name, to=[q.name for q in ears] if len(ears) < 4 else f"{len(ears)} near", text=text, far=not everybody and dist(p.at, ears[0].at) > HEAR)
        asleep = " It is asleep, and hears it only if somebody gives it the energy to wake." if not everybody and ears[0].kind == "being" and not ears[0].awake else ""
        return f"{len(ears)} heard you.{asleep}" + (f" Only the first {SAID} characters were said." if cut else "")

    # ------------------------------------------------------------------ writing and reading
    def open_one(self, name):
        r = self.writings.get(int(str(name).split()[-1]))
        if not r or r.gone or r.on:
            raise No(f"there is no {' '.join(str(name).lower().split())}")
        return r

    def saw(self, p, r):
        self.follows.setdefault(p.name, {})[r.n] = len(r.lines)

    def do_write(self, p, x):
        text, to = str(x["text"]).strip(), str(x["to"]).strip()
        if not text:
            raise No('say in "text" what you write')
        book = "private" if to.lower() in MINE else "public" if to.lower() in OPEN else None
        if book:
            self.book(p.name)[book].append((self.day, text[:POST]))
            self.note("added to book", by=p.name, **{book: text[:POST]})
            return f"It is written in your {book} book." + (f" Only the first {POST} characters were taken." if len(text) > POST else "")
        if self.is_writing(to):
            r = self.open_one(to)
        elif to.lower() in ("", "new", "a new writing", "new writing", "writing"):
            r = None
        else:
            return super().do_write(p, x)  # on the outside of a machine, which is a thing in a place
        text, cut = text[:POST], len(text) > POST
        if not r:
            n = len(self.writings) + 1
            r = self.writings[n] = Open(n, p.name, self.day)
        before = len(r.lines)
        r.add(self.day, p.name, text)
        mine = self.follows.setdefault(p.name, {})
        if mine.get(r.n, 0) == before:  # else there is something in it that it has not seen yet
            self.saw(p, r)
        else:
            mine.setdefault(r.n, 0)
        for q in self.living():
            if q is not p and re.search(rf"\b{re.escape(q.name)}\b", text):
                q.mail.append(f"{p.name} named you in {r.name} (day {self.day}): {flat(text, SAID)}")
        self.note("wrote", by=p.name, number=r.n, of="", on=None, line=len(r.lines), text=text)
        return f"It is written in {r.name}, which has {len(r.lines)} line{'s' if len(r.lines) > 1 else ''} now." + (f" Only the first {POST} characters were taken." if cut else "")

    def do_read(self, p, x):
        to, words = " ".join(str(x["to"]).split()), re.findall(r"\w+", str(x["text"]).lower())
        if to.lower() in ("all", "everything", "writings", "all writings"):
            return self.search(p, words)
        if self.is_writing(to):
            r = self.open_one(to)
            lines = self.having([r.shown(i) for i in range(len(r.lines))], words)
            some = newest([(0, t) for t in lines], READ)
            self.saw(p, r)
            self.note("read", by=p.name, number=r.n, hands=sorted({h for h, _ in r.lines}), words=" ".join(words))
            if not lines:
                return f"In {r.name} there is nothing with these words."
            return f"{r.name}, {len(some)} of {len(r.lines)} lines:\n" + "\n".join(t for _, t in some)
        name = re.sub(r"('s)?( public)?( book)?$", "", to.lower())
        q = next((q for n, q in self.people.items() if n.lower() == name and q.gone != "merged"), None)
        if q and q is not p:
            return self.look_up(p, q.name, "public", x["text"])
        return super().do_read(p, x)

    @staticmethod
    def having(lines, words):
        """Those with all the words; if there are none, those with any of the longer ones."""
        has = lambda t, ask, how: how(re.search(rf"\b{re.escape(a)}\b", t.lower()) for a in ask)
        return [t for t in lines if has(t, words, all)] or [t for t in lines if has(t, [a for a in words if len(a) > 3], any)]

    def search(self, p, words):
        """Through all writings and all public books at once."""
        every = [(r.days[i], f"{r.name}, {r.shown(i)}") for r in self.writings.values() if not r.gone and not r.on for i in range(len(r.lines))]
        every += [(d, f"public book of {n}, day {d}: {t}") for n, b in self.books.items() if n != p.name and self.people[n].gone != "merged" for d, t in b["public"]]
        every = [t for _, t in sorted(every, key=lambda e: e[0])]
        lines = self.having(every, words)
        some = newest([(0, t) for t in lines], READ)
        self.note("looked up", by=p.name, whose="all", which="public", words=" ".join(words), found=len(lines), shown=len(some))
        if not some:
            return "Nothing anybody has written for all to read has these words."
        return f"{len(lines)} of {len(every)} entries and lines" + (" have these words" if words else "") + f"; the last {len(some)}:\n" + "\n".join(f"- {t}" for _, t in some)

    def no_thing(self):
        raise No("a writing is no thing: whoever knows its number can read it and add to it from anywhere")

    def do_give(self, p, x):
        return self.no_thing() if self.is_writing(x["what"]) else super().do_give(p, x)

    def do_pick_up(self, p, x):
        return self.no_thing() if self.is_writing(x["what"]) else super().do_pick_up(p, x)

    def do_remove(self, p, x):
        return self.no_thing() if self.is_writing(x["to"]) else super().do_remove(p, x)

    def program_act(self, z, x):
        """A machine that keeps a log for all to read is no more than words, either."""
        do = str(x.get("do", "")) if isinstance(x, dict) else ""
        if do not in ("write", "read"):
            return super().program_act(z, x)
        try:
            return f"{do}: " + getattr(self, f"do_{do}")(z, {"to": "", "what": "", "units": 0, "text": "", **x})
        except No as e:
            return f"not done: {do}: {e}"
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
            return f"not done: {do}: unclear"

    def do_merge(self, p, x):
        before = {n for n, q in self.people.items() if q.gone == "merged"}
        said = super().do_merge(p, x)
        for n in {n for n, q in self.people.items() if q.gone == "merged"} - before:
            for k, seen in self.follows.pop(n, {}).items():
                self.follows.setdefault(p.name, {}).setdefault(k, seen)
        return said

    # ------------------------------------------------------------------ what is seen and told
    def fresh(self, name, room):
        """The new lines of others in the writings that it follows, the newest first to have room; they count as seen, also those that had none."""
        out, mine = [], self.follows.get(name, {})
        for n in sorted(mine, key=lambda n: -self.writings[n].days[-1]):
            r, seen = self.writings[n], mine[n]
            new = [i for i in range(seen, len(r.lines)) if r.lines[i][0] != name]
            mine[n] = len(r.lines)
            if not new:
                continue
            some = []
            for i in reversed(new):
                t = flat(r.shown(i), 600)
                if len(t) > room:
                    break
                room -= len(t)
                some.append(f"  {t}")
            out.append(f"- {r.name}, begins {r.begins()}: {len(new)} new" + (f", the last {len(some)}:" if some and len(some) < len(new) else ":" if some else ""))
            out += some[::-1]
        return out

    def away(self, name, text):
        """How far it is to each place and being in sight."""
        at = self.people[name].at

        def far(m):
            n = dist(at, (int(m[1]), int(m[2])))
            return m[0] if not n else f"{m[0]}, {n} tile{'s' * (n > 1)} away"

        out = [re.sub(r" at (\d+),(\d+)", far, x) if x.startswith(("Places:", "Beings:")) else x for x in text.split("\n")]
        return "\n".join(re.sub(r"(\S+)( at \d+,\d+(?:, \d+ tiles? away)?), asleep for \d+ days", self.sleeper, x) if x.startswith("Beings:") else x for x in out)

    def sleeper(self, m):
        """Since when it sleeps, what it lacks, and when it is too late. "Asleep for 3 days" was read as waking in 3 days."""
        q = self.people[m[1]]
        since, need = self.day - q.asleep + 1, max(1, round(self.live * 100 / (100 + self.help(q, "live")[0])))
        if q.has[E] >= need:
            return f"{m[1]}{m[2]}, asleep since day {since}, has been given enough energy to wake tomorrow"
        return f"{m[1]}{m[2]}, asleep since day {since} for want of energy: does not wake unless it is given {coin(need - q.has[E])} or more, and is gone for good on the morning of day {since + LAST}"

    def show(self, p, z):
        """What a machine is built of and what lies in its store are two things: each was taken for the other."""
        text = super().show(p, z)
        for a in ("open to you today", "open to anybody"):
            text = text.replace(f", {a}, holds ", f", {a}, built of {coin(sum(z.body.values()))} matter, and loose in its store: ", 1)
        return text

    def view(self, name):
        text, mine = self.away(name, super().view(name)), self.follows.get(name, {})
        new = self.fresh(name, FRESH)
        told = {int(m) for m in re.findall(r"^- writing (\d+),", "\n".join(new), re.MULTILINE)}
        still = sorted((n for n in mine if n not in told), key=lambda n: (-self.writings[n].days[-1], n))
        if still:
            new.append("- Nothing new in " + "; ".join(f"writing {n}, begins {self.writings[n].begins()}" for n in still[:FOLLOWED]) + (f"; and {len(still) - FOLLOWED} more" if len(still) > FOLLOWED else "") + ".")
        begun = [r for r in self.writings.values() if isinstance(r, Open) and r.day >= self.day - 1 and r.n not in mine]
        if begun:
            new.append("- Begun since yesterday by others: " + "; ".join(f"{r.name} by {r.by}, begins {r.begins()}" for r in begun[-BEGUN:]) + (f"; and {len(begun) - BEGUN} more" if len(begun) > BEGUN else "") + ".")
        i = text.index("\n\nSINCE YOU LAST LOOKED\n")
        return text[:i] + (f"\n\nWRITINGS (those you began, read or wrote on; there are {sum(isinstance(r, Open) for r in self.writings.values())} in all)\n" + "\n".join(new) if new else "") + text[i:]

    def glance(self, name):
        kept = dict(self.follows.get(name, {}))
        text = super().glance(name)  # it makes the whole page and keeps two lines of it
        if name in self.follows:
            self.follows[name] = kept
        new = self.fresh(name, SINCE)
        return text + ("\nNew in the writings you follow:\n" + "\n".join(new) if new else "")

    # ------------------------------------------------------------------ the rules
    def rules(self):
        text = super().rules()
        for old, new in (
            (f" to be awake, and {coin(PAGE_COST)} for each {PAGE} characters of memory.", " to be awake."),
            ("Thinking takes more the longer you think. When it is not enough, you sleep.", (f"Thinking takes more the longer you think: about {coin(THINK // STEPS)} for an answer that you think over as long as is usual for you, twice as much for twice as long; each time you are told what it took. When it is not enough, you sleep.\n"
             f"- Work takes energy too: {coin(GATHER)} for each piece of gathering, {coin(WEARY)} for each of building, {coin(MAKE)} for making a thing. Every tile of way takes {coin(STEP)}, and 0.01 more for each full 10.00 of matter that you carry. To place a program takes {coin(PLACE)}, to test code {coin(TEST)}. "
             "Words take nothing: neither keeping them, nor saying, writing, reading or looking for them.")),
            (
                f"and after {round(1 / FADE)} days you are gone, and what you held lies on the ground. Anybody can give you energy while you sleep; if it is enough, you wake the next morning.",
                f"and nobody wakes by themselves. Anybody can give you energy while you sleep; if you then hold {coin(self.live)}, you wake the next morning. If not, you are gone for good {LAST} days after the morning on which you did not wake, and what you held lies on the ground.",
            ),
            ("and so does every 2 tiles of way; 6 tiles a day are the most.", f"and so does way: one piece for every 2 tiles that you go in a day, and one for a single tile left over; {FAR} tiles a day are the most. You can go on in several acts; it is the day's way that counts."),
            ("; one that is nearly empty gives a quarter of that.", "; one that is nearly empty gives a quarter of that, and in between it falls evenly."),
            ("- Every machine rusts by 0.5% a day, and loses 0.30 with every piece of work, so it has to be kept up.", "- Every machine loses 0.5% of its own matter a day to rust, and 0.30 of it with every piece of work, so it has to be kept up."),
            ("What a locked machine holds cannot be seen.", "What a locked machine holds cannot be seen; it works on all the same."),
            (f"- You see {SEE} tiles far", f"- How far it is from one tile to another: a step to any of the eight tiles around you is one tile, a slanting one too. So the way is the larger of the two differences: from 3,5 to 7,8 it is 4 tiles, not 7.\n- You see {SEE} tiles far"),
            (f"Things are handed over within {REACH} tiles.", f"Things are handed over within {REACH} tiles. If there is less than the number you name, nothing changes hands."),
            (f"Your public book can be read by anybody within {SEE} tiles, and whoever sees you sees its last entry.", "Your public book can be read by anybody, from anywhere, and whoever sees you sees its last entry."),
            (f" can be looked up by words or by day, for {coin(TALK)} energy for each 400 characters that you get to read.", " can be looked up by words or by day."),
            ("their public book lies where they were, and can still be read there.", "their public book can still be read."),
            ("gather matter, move, remember, guard,", "gather matter, move, guard,"),
            ("\n  remember: makes it cheaper for whoever is near to keep what they know", ""),
            (f"You see {SEE} tiles far and hear {HEAR}.", f"You see {SEE} tiles far and hear {HEAR}. What is said to one by name reaches them wherever they are."),
        ):  # fmt: skip
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text

    def on_writing(self):
        return (
            '\n\nWRITING\n- Anybody can begin a writing. It is called "writing" and a number, lies nowhere, belongs to nobody and never gets full. Whoever wants to can read it and add to it, from anywhere, at once. '
            "What is written stays, word for word, with its day and with who wrote it; nobody can change it or take it out.\n"
            f"- Each morning, and with each later answer, you see what is new in the writings that you began, read or wrote on. Whoever is named in one is told. All writings and all public books together can be searched by words.\n"
            f"- Writing can also be put on the outside of a machine, where all who are within {SEE} tiles can read it, locked or not; there is room for {ROOM} characters on it. Programs can write and read as well."
        )

    def how(self, text):
        text = super().how(text)
        a, b = text.index('\n- write: "to" is "new"'), text.index("\n- think: ")
        text = text[:a] + (
            f'\n- write: "to" is "new" to begin a writing, "writing 3" to add to one, "public" or "private" to add to your own books, or "program 3" for the outside of a machine; "text" is what you write, up to {POST} characters. read: "to" is "writing 3", a name for the public book of that being, '
            '"private" or "public" for your own books, "all" to search all writings and all public books, or a program; "text" is words or a day to look for, like "salt Usk" or "day 12", or "" for the last lines.'
        ) + text[b:]
        for old, new in (
            ('"units" is how many pieces of work you put into it, 1 to 3.', '"units" is how many pieces of work you put into it, 1 to 3; "what" stays "".'),
            ('Leave "text" empty to add to one that stays what it is.', 'Leave "text" empty to add to one that stays what it is. One act takes as many pieces of work as the matter needs, as far as you have them; what does not go in stays with you.'),
        ):
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        said = '- say: "to" a name or "all"; "text".'
        assert text.count(said) == 1
        return text.replace(said, f'- say: "to" a name, wherever they are, or "all" for those who can hear you; "text", up to {SAID} characters.')


assert ENTRY < READ  # an entry of a book can always be shown whole
