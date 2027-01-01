"""Everything the beings wrote and said, whole, for the World Lab viewer.

The day frames of ``console.py`` carry short pieces so that a world of 200 loads
fast. This module serves the rest on request: the two books each being keeps,
every message, every page. Nothing here is shortened: a piece is given whole, and
a list that is given in parts says how many there are.

The shapes are described in ``dashboard/world_lab/README.md``.
"""

from __future__ import annotations

import math
from collections import Counter
from functools import cached_property

from scripts.swarm.native.anything import Anything
from scripts.swarm.native.industry import Industry
from scripts.swarm.native.regions import STRIDE, Regions
from scripts.swarm.native.sandbox import Sandbox, dist
from scripts.swarm.native.shared import Apart, Shared

BOOK = ("book", "added to book")
TALK = ("say", "wrote", "give")
SHOWN = ("gather", "move", "say", "wrote", *BOOK, "give", "take", "build", "program", "open", "lock", "smelt", "burn", "rewrite", "removed", "picked up", "ran", "asleep", "woke", "died", "born")  # the acts that a played day has
NIGHT, PIECE = 24, 3  # the hour at which machines work and sleep begins; hours for a piece of work, as in live.py
LIGHT = (6, 22)  # where no hour was recorded, the acts of a day are spread between these
ROOM = 240_000  # characters of text that one day is sent with; a day with more is sent with shortened pieces


def shorten(text: str, limit: int) -> tuple[str, bool]:
    """The beginning of a text, whole words only, and whether anything was left out. No dots are added."""
    if len(text) <= limit:
        return text, False
    head = text[:limit]
    if not text[limit].isspace():
        words = head.rsplit(None, 1)
        head = words[0] if len(words) == 2 else text.split(None, 1)[0]
    head = head.rstrip()
    return head, head != text


def room(lengths: list[int], most: int, least: int = 80) -> int:
    """How long each piece may be so that all together take no more than ``most``. Short pieces leave their room to long ones."""
    left = sorted(lengths)
    for k, n in enumerate(left):
        if n * (len(left) - k) > most:
            return max(least, most // (len(left) - k))
        most -= n
    return left[-1] if left else least


def machine(who: str) -> int | None:
    """The number of "program 3", or None for a being."""
    return int(who.split()[1]) if who.startswith("program ") else None


def words_of(e: dict) -> dict[str, str]:
    """What was said or written in an event; of a book ``text`` is the public one."""
    said = {"text": e.get({"program": "about", "rewrite": "code", "book": "public", "added to book": "public"}.get(e["kind"], "text")), "private": e.get("private")}
    return {k: str(v) for k, v in said.items() if v}


def rebuild(game: dict):
    """The world as it was on the first morning, made again from its seed; None if what the log says does not agree with it.

    Worlds of different kinds have different ground. Which one it was is not written in a history, so each kind is tried, and the
    one is taken in which every place where somebody gathered is there and holds what was gathered, and the stores are as big as in the log.
    """
    log = game.get("log") or []
    dug = {(tuple(e["at"]), e["what"]) for e in log if e["kind"] == "gather" and "at" in e and e.get("source") not in ("wind", "sun")}
    stores = next((e["most"] for e in log if e["kind"] == "stores"), None)
    if not dug and not stores:
        return None
    people = len(game.get("minds") or {}) - sum(e["kind"] == "born" for e in log)
    for kind in (Shared, Apart) if stores else (Anything,) if any(e["kind"] == "began" for e in log) else (Sandbox, Regions, Industry):
        try:
            w = kind(int(game.get("seed") or 0), people=people)
        except (ValueError, KeyError, IndexError, AssertionError):
            continue
        if all(at in w.sites and w.sites[at]["what"] == what for at, what in dug) and (not stores or [s["most"] for s in w.stores] == stores):
            return w
    return None


class Archive:
    """Reads one history (``minds`` and ``log``) and answers questions about its words and its days."""

    def __init__(self, game: dict) -> None:
        self.game = game
        self.name = game.get("name")
        self.minds: dict[str, str] = game.get("minds") or {}
        self.log: list[dict] = game.get("log") or []

    def model(self, who: str) -> str:
        return self.minds.get(who, "")

    def agents(self) -> dict:
        """One row a being: how much it wrote and said, and whether it is alive."""
        n = {who: Counter() for who in self.minds}
        died: dict[str, int] = {}
        for e in self.log:
            kind, who = e["kind"], e.get("by")
            if kind == "died":
                died[e["name"]] = e["day"] - 1  # it is written down on the morning after their last night
            if who not in n:
                continue
            if kind in BOOK:
                n[who]["public"] += bool(e.get("public"))
                n[who]["private"] += bool(e.get("private"))
            elif kind in TALK:
                n[who][kind] += 1
        keys = ("public", "private", "say", "wrote", "give")
        return {"name": self.name, "agents": [{"name": who, "model": self.model(who), "died": died.get(who), **{k: n[who][k] for k in keys}} for who in self.minds]}

    def book(self, agent: str) -> dict:
        """Both books of one being, in the order it wrote them."""
        if agent not in self.minds:
            raise KeyError(f"no being called {agent!r}")
        rows = [{"i": i, "day": e["day"], "public": str(e.get("public") or ""), "private": str(e.get("private") or "")} for i, e in enumerate(self.log) if e["kind"] in BOOK and e.get("by") == agent]
        return {"agent": agent, "model": self.model(agent), "entries": rows}

    def _item(self, i: int, e: dict) -> dict:
        to = e.get("to")
        item = {"i": i, "day": e["day"], "kind": e["kind"], "by": e.get("by"), "model": self.model(e.get("by") or ""), "to": to if isinstance(to, list) else [to] if to in self.minds else [], "text": str(e.get("text") or "")}
        if e["kind"] == "say":
            item |= {"label": ", ".join(to) if isinstance(to, list) else str(to or ""), "far": bool(e.get("far"))}
        elif e["kind"] == "wrote":
            item |= {"label": f"page {e.get('number')}", "page": e.get("number")}
        else:
            item |= {"label": str(to or ""), "what": e.get("what"), "units": round(float(e.get("units") or 0) / 100, 2)}
        return item

    def talk(self, agent: str = "", other: str = "", day: int | None = None, kinds: tuple[str, ...] = TALK, words: str = "", offset: int = 0, limit: int = 200) -> dict:
        """Messages, page lines and gifts, oldest first. With two names: only what passed between them."""
        words = words.casefold().strip()
        found = []
        for i, e in enumerate(self.log):
            if e["kind"] not in kinds or (day is not None and e["day"] != day):
                continue
            to, by = e.get("to"), e.get("by")
            ends = {by, *(to if isinstance(to, list) else [to])}
            if (agent and agent not in ends) or (other and other not in ends) or (agent and other and by not in (agent, other)):
                continue
            if words and words not in str(e.get("text") or "").casefold():
                continue
            found.append((i, e))
        return {"total": len(found), "offset": offset, "items": [self._item(i, e) for i, e in found[offset : offset + limit]]}

    def pages(self) -> dict:
        """The shared pages: who began each one, how many lines it holds, and when it was last written on."""
        pages: dict[int, dict] = {}
        for e in self.log:
            if e["kind"] == "wrote":
                p = pages.setdefault(e["number"], {"page": e["number"], "by": e["by"], "model": self.model(e["by"]), "day": e["day"], "lines": 0, "hands": set()})
                p["lines"] += 1
                p["last"] = e["day"]
                p["hands"].add(e["by"])
        return {"pages": [{**p, "hands": sorted(p["hands"])} for _, p in sorted(pages.items())]}

    def page(self, number: int) -> dict:
        """One shared page from its first line to its last."""
        rows = [{"i": i, "day": e["day"], "by": e["by"], "model": self.model(e["by"]), "text": str(e.get("text") or "")} for i, e in enumerate(self.log) if e["kind"] == "wrote" and e.get("number") == number]
        if not rows:
            raise KeyError(f"no page {number}")
        return {"page": number, "lines": rows}

    # ------------------------------------------------------------------ a day, hour by hour
    @cached_property
    def mornings(self) -> dict[int, int]:
        """Where in the log each morning is written down. What a day brought stands between its morning and the next."""
        return {e["day"]: i for i, e in enumerate(self.log) if e["kind"] == "day"}

    @cached_property
    def days(self) -> tuple[int, int]:
        """The first and the last day of which something is known. The last morning is no day yet, unless something has happened since."""
        if not self.mornings:
            return 1, max((e["day"] for e in self.log), default=1)
        last = max(self.mornings)
        begun = self.game.get("demo") or any(e["kind"] != "stores" for e in self.log[self.mornings[last] + 1 :])
        return max(1, min(self.mornings) - 1), last if begun else last - 1

    def rows(self, day: int) -> list[tuple[int, dict]]:
        """The events of a day with their places in the history: all that stands between its morning and the next.

        So the night after a day belongs to it, and with it who falls asleep, wakes or dies, though the log gives these the number of the next day.
        """
        if not self.mornings:
            return [(i, e) for i, e in enumerate(self.log) if e["day"] == day]
        begin, end = self.mornings.get(day, -1) + 1, self.mornings.get(day + 1, len(self.log))
        return [(i, self.log[i]) for i in range(begin, end) if self.log[i]["kind"] != "stores"]

    def stores(self, day: int) -> dict | None:
        """What was left in the stores of energy when a day was over, as the log has it; None if there are none or the day is not over."""
        if day + 1 not in self.mornings:
            return None
        at = self.mornings[day + 1]
        return next((e for e in self.log[at : at + 3] if e["kind"] == "stores"), None)

    def _first_morning(self, acts: list[dict], after: dict) -> dict[str, list[int]]:
        """Where everybody stood before anything had happened. The log does not say it, but the seed does."""
        if self.game.get("start"):
            return {k: list(v) for k, v in self.game["start"].items()}
        w, moved, seen = rebuild(self.game), {}, {}
        for e in acts:
            if e["kind"] == "move":
                moved.setdefault(e["by"], e["to"])
            elif e["kind"] == "gather" and e["by"] not in moved:
                seen.setdefault(e["by"], e["at"])
        start = {}
        for who in {**self.minds, **after}:
            at = seen.get(who) or (w.people[who].at if w and who in w.people else moved.get(who))
            if who in after and who not in moved:
                at = after[who]
            if at:
                start[who] = list(at)
        return start

    def day(self, day: int) -> dict:
        """One day as it went: where each stood in the morning, and every act in the order of the history, each with an hour and a place."""
        cuts = self.mornings
        first, last = self.days
        if not first <= day <= last:
            raise KeyError(f"no day {day}: this history has the days {first} to {last}")
        rows = self.rows(day)
        before, after = (self.log[cuts[d]] if d in cuts else {} for d in (day, day + 1))
        start = {k: list(v[0]) for k, v in before["people"].items()} if before else self._first_morning([e for _, e in rows], {k: v[0] for k, v in (after.get("people") or {}).items()})
        at = {**start, **{f"program {n}": list(v[0]) for n, v in (before.get("programs") or {}).items()}}
        shown = [(i, e) for i, e in rows if e["kind"] in SHOWN]
        hours = self._hours(rows, at)
        most = room([len(t) for _, e in shown for t in words_of(e).values()], ROOM)
        acts = [self._act(i, e, hours[i], at, most) for i, e in shown]  # one after the other, for each act leaves ``at`` as it finds it next
        other = Counter(e["kind"] for _, e in rows if e["kind"] not in (*SHOWN, "look", "hours"))
        return {"day": day, "hours": "recorded" if any("hour" in e for _, e in rows) else "guessed", "start": start, "acts": acts, "other": dict(other)}

    def _hours(self, rows: list[tuple[int, dict]], at: dict) -> dict[int, tuple[float, float | None]]:
        """Of each event: the hour at which it begins and, if it takes time, the hour at which it is done.

        An answer and the words and gifts in it have the hour at which it was given. Its pieces of work follow one after the other, and are
        over before the same being answers again. What comes after a way in the same answer happens when the way is done.
        """
        night = lambda e: e["kind"] in ("ran", "asleep", "woke", "died") or str(e.get("by") or "").startswith("program ")
        out: dict[int, tuple[float, float | None]] = {i: (NIGHT, None) for i, e in rows if night(e)}
        if not any("hour" in e for _, e in rows):
            lit = [i for i, e in rows if i not in out and e["kind"] in SHOWN]
            return out | {i: (round(LIGHT[0] + (LIGHT[1] - LIGHT[0]) * k / max(1, len(lit) - 1), 2), None) for k, i in enumerate(lit)}
        answers: dict[str, list] = {}  # of each being: [hour, its events]
        for i, e in rows:
            if e["kind"] == "look":
                answers.setdefault(e["by"], []).append([float(e["hour"]), []])
            elif i not in out:
                given = answers.get(e.get("by"))
                if given:
                    given[-1][1].append((i, e))
                else:
                    out[i] = (0, None)  # what was there before anybody had answered
        where = dict(at)
        for given in answers.values():
            gone = 0  # tiles today; every STRIDE of them are a piece of work
            for k, (hour, events) in enumerate(given):
                until, takes, last = given[k + 1][0] if k + 1 < len(given) else NIGHT, [], None
                for _, e in events:
                    n = 0
                    if e["kind"] == "move":
                        far = dist(where.get(e["by"], e["to"]), e["to"])
                        n, where[e["by"]] = math.ceil((gone + far) / STRIDE) - math.ceil(gone / STRIDE), e["to"]
                        gone += far
                    elif e["kind"] in ("gather", "build"):
                        n = int(e["kind"] == "gather" or last != ("build", e["number"]))  # one act of building is written down once for each matter
                    takes.append(n)
                    last = e["kind"], e.get("number")
                step = min(PIECE, max(0.0, until - hour) / max(1, sum(takes)))
                began = now = arrived = hour
                for (i, e), n in zip(events, takes, strict=True):
                    if e["kind"] in ("gather", "move", "build"):
                        if n or e["kind"] == "move":
                            began, now = now, now + n * step
                        out[i] = (round(began, 2), round(now, 2))
                        arrived = now if e["kind"] == "move" else arrived
                    else:
                        out[i] = (round(arrived, 2), None)
        return out

    def _act(self, i: int, e: dict, hour: tuple[float, float | None], at: dict, most: int) -> dict:
        """One act of a played day. ``at`` knows where everybody and every machine is, and is kept up."""
        kind, by = e["kind"], e.get("by") or e.get("name") or ""
        number, to, label = e.get("number"), e.get("to"), ""
        if kind == "ran":
            by = f"program {number}"
        elif kind == "move":
            at[by], to = list(to), []
        elif kind == "born":
            to, at[e["name"]] = [e["name"]], at.get(by)
        elif kind == "take":
            to = e.get("of")
        elif kind == "wrote":
            label = f"page {number}"
        elif kind in ("program", "build", "open", "lock", "rewrite", "removed"):
            to = f"program {number}"
            if kind == "program":
                at[to] = list(e["at"])
        if isinstance(to, str) and kind == "say":
            to, label = [], to  # so many heard it that the history does not name them
        to = to if isinstance(to, list) else [to] if to else []
        for name in (by, *to):
            number = machine(name) if number is None else number
        act = {"i": i, "hour": hour[0], "kind": "book" if kind in BOOK else kind, "by": by, "at": list(e["at"]) if kind in ("gather", "program") and "at" in e else at.get(by), "to": to, "label": label or ", ".join(to)}
        if hour[1] is not None:
            act["till"] = hour[1]
        if number is not None:
            act["number"] = number
        if "what" in e or kind == "burn":
            act |= {"what": e.get("what", "coal"), "units": round(float(e.get("units", e.get("coal", e.get("got"))) or 0) / 100, 2)}
        if kind in ("smelt", "burn"):
            act["got"] = round(float(e["got"]) / 100, 2)
        if kind == "open":
            act["good"] = bool(e.get("good"))
        if kind == "lock":
            act["on"] = bool(e.get("on"))
        for key, text in words_of(e).items():
            act[key], cut = shorten(text, most)
            if cut:
                act["cut"] = True
        return act


def answer(archive: Archive, what: str, asked: dict[str, str]) -> dict:
    """One request of the viewer: ``what`` is the last part of ``/api/archive/<what>``."""
    if what == "agents":
        return archive.agents()
    if what == "book":
        return archive.book(asked.get("agent", ""))
    if what == "pages":
        return archive.pages()
    if what == "page":
        return archive.page(int(asked.get("page", "0")))
    if what == "day":
        return archive.day(int(asked.get("day") or 0))
    if what == "talk":
        kinds = tuple(k for k in asked.get("kind", "").split(",") if k in TALK) or TALK
        day = int(asked["day"]) if asked.get("day") else None
        return archive.talk(asked.get("agent", ""), asked.get("with", ""), day, kinds, asked.get("q", ""), max(0, int(asked.get("offset") or 0)), max(1, min(1000, int(asked.get("limit") or 200))))
    raise KeyError(f"nothing called {what!r}")
