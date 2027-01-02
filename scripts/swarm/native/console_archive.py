"""Everything the beings wrote and said, whole, for the World Lab viewer.

The day frames of ``console.py`` carry short pieces so that a world of 200 loads
fast. This module serves the rest on request: the two books each being keeps,
every message, every page. Nothing here is shortened: a piece is given whole, and
a list that is given in parts says how many there are.

The shapes are described in ``dashboard/world_lab/README.md``.
"""

from __future__ import annotations

import math
import re
from bisect import bisect_right
from collections import Counter, defaultdict
from functools import cached_property
from itertools import pairwise

from scripts.swarm.native.anything import Anything
from scripts.swarm.native.industry import Industry
from scripts.swarm.native.institutions_v2 import Followers
from scripts.swarm.native.open_world import OpenWorld
from scripts.swarm.native.regions import STRIDE, Regions
from scripts.swarm.native.sandbox import REACH, Sandbox, dist
from scripts.swarm.native.shared import Apart, Shared

BOOK = ("book", "added to book")
TALK = ("say", "wrote", "give")
SHOWN = ("gather", "move", "say", "wrote", *BOOK, "give", "take", "build", "program", "open", "lock", "co_lock", "co_lock_transfer", "co_lock_drop", "co_lock_pruned", "sealed_design", "writing handed", "writing taken", "writing destroyed", "smelt", "burn", "rewrite", "removed", "picked up", "ran", "asleep", "woke", "died", "born", "arrival", "orders", "force", "broken", "fell apart", "relay", "inspect", "combine", "sign", "post", "signal", "anomaly", "use", "world_event")  # the acts that a played day has
FELL = ("broken", "fell apart")  # two words for the same: so little matter is left that the machine is none any more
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


def carried(e: dict) -> bool:
    """What a machine hands over by order, summed up for a day. It is the work of whoever gave the order, and no gift."""
    return bool(e.get("by_orders")) and machine(str(e.get("by") or "")) is not None


def shares_of(put: dict[str, int]) -> dict[str, int]:
    """How much of a machine is of which matter, in steps of 5 per cent."""
    whole = sum(put.values())
    return {t: 5 * round(20 * n / whole) for t, n in put.items()} if whole else {}


def design(about: str, shares: dict[str, int]) -> tuple:
    """What the engineer judges a machine by (``anything.py``). Each design is judged once, and only then does the log say what it does."""
    return about.lower(), tuple(sorted((t, n) for t, n in shares.items() if n))


def tracks(rows: list[tuple[int, dict]], borne: dict[str, str] | None = None) -> dict[str, list[list]]:
    """Of each body that moved in a day by the hour: [[hour, x, y], ...]. Between two points it goes evenly, or stands if they are the same place.

    ``borne``: of each machine that is carried in the morning, who carries it. It goes where they go.
    """
    steps, held = defaultdict(list), {z: [(who, 0, NIGHT + 1)] for z, who in (borne or {}).items()}
    for _, e in rows:
        if e["kind"] == "move" and "from" in e and "till" in e:
            steps[e["by"]].append((e["hour"], tuple(e["from"]), e["till"], tuple(e["to"])))
        elif e["kind"] == "ways":
            for who, way in e["ways"].items():
                steps[who] += [(round(b[0] - 1, 2), tuple(a[1:]), b[0], tuple(b[1:])) for a, b in pairwise(way)]
        elif e["kind"] in ("carried off", "handed") and "hour" in e:
            hands = held.setdefault(f"program {e['number']}", [])
            if hands:
                hands[-1] = (*hands[-1][:2], e["hour"])
            taker = e["by"] if e["kind"] == "carried off" else e["to"]
            if taker != "ground":
                hands.append((taker, e["hour"], NIGHT + 1))
    for z, hands in held.items():
        steps[z] += [step for who, since, until in hands for step in steps.get(who, []) if since <= step[0] < until]
    out = {}
    for who, row in steps.items():
        line: list[list] = []
        for begun, a, till, b in sorted(row):
            if not line or line[-1] != [begun, *a]:
                line.append([begun, *a])
            line.append([till, *b])
        if line:
            out[who] = line
    return out


def whereabouts(track: list[list] | None, hour: float) -> list[int] | None:
    """The last point of its way that a body has reached at an hour; before its first point it stands there."""
    if not track:
        return None
    return list(track[max(0, bisect_right(track, hour, key=lambda p: p[0]) - 1)][1:])


def came_of_force(rows: list[tuple[int, dict]]) -> dict[int, dict]:
    """What each use of force came to: of its index ``did`` and, in worlds where blows landed in the night after, ``late``."""
    out, open_ = {}, defaultdict(list)
    for i, e in rows:
        if e["kind"] == "force":
            open_[e["by"], e["on"]].append((i, e))
        elif e["kind"] == "blow" and open_[e["by"], e["on"]]:
            k, f = open_[e["by"], e["on"]].pop(0)
            out[k] = {"did": e["did"], "late": f.get("hour", 0) < NIGHT <= e.get("hour", NIGHT)}
    return out


def words_of(e: dict) -> dict[str, str]:
    """What was said or written in an event; of a book ``text`` is the public one."""
    said = {"text": e.get({"program": "about", "rewrite": "code", "book": "public", "added to book": "public"}.get(e["kind"], "text")), "private": e.get("private")}
    return {k: str(v) for k, v in said.items() if v}


AT_DAWN = ("stores", "arrival", "world_event", "drought")  # written down right after a dawn, before anybody has done anything


def rebuild(game: dict):
    """The world as it was on the first morning, made again from its seed; None if what the log says does not agree with it.

    Worlds of different kinds have different ground. Which one it was is not written in a history, so each kind is tried, and the
    one is taken in which every place where somebody gathered is there and holds what was gathered, and the stores are as big as in the log.
    A place that opened in a rift later on is not on the first morning's ground, and need not be.
    """
    log = game.get("log") or []
    dug = {(tuple(e["at"]), e["what"]) for e in log if e["kind"] == "gather" and "at" in e and e.get("source") not in ("wind", "sun")}
    stores = next((e["most"] for e in log if e["kind"] == "stores"), None)
    if not dug and not stores:
        return None
    dug -= {(tuple(e["at"]), e["what"]) for e in log if e["kind"] == "world_event" and e.get("what") and e.get("at")}
    people = len(game.get("minds") or {}) - sum(e["kind"] in ("born", "arrival") for e in log)
    for kind in (Shared, Apart, OpenWorld) if stores else (Anything,) if any(e["kind"] == "began" for e in log) else (Sandbox, Regions, Industry):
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
            elif kind in TALK or kind == "orders":
                n[who][kind] += 1
        keys = ("public", "private", "say", "wrote", "give", "orders")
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
        elif e["kind"] == "orders":
            item |= {"to": [e["by"] if name == "self" else name for name in to], "label": "their own body" if to == ["self"] else ", ".join(to)}
        else:
            item |= {"label": str(to or ""), "what": e.get("what"), "units": round(float(e.get("units") or 0) / 100, 2)}
        if e.get("by_orders"):
            item |= {k: e[k] for k in ("by_orders", "times", "hour", "till") if k in e}
        return item

    def talk(self, agent: str = "", other: str = "", day: int | None = None, kinds: tuple[str, ...] = TALK, words: str = "", offset: int = 0, limit: int = 200) -> dict:
        """Messages, page lines and gifts, oldest first. With two names: only what passed between them.

        ``kinds`` can also have "orders", and "carried" for what machines handed over by order. Without "carried" these are left out,
        and the answer says how many there were.
        """
        words = words.casefold().strip()
        found, left_out = [], 0
        for i, e in enumerate(self.log):
            kind = "carried" if e["kind"] == "give" and carried(e) else e["kind"]
            if kind not in kinds and not (kind == "carried" and "give" in kinds) or (day is not None and e["day"] != day):
                continue
            to, by = e.get("to"), e.get("by")
            ends = {by, *(to if isinstance(to, list) else [to])}
            if (agent and agent not in ends) or (other and other not in ends) or (agent and other and by not in (agent, other)):
                continue
            if words and words not in str(e.get("text") or "").casefold():
                continue
            if kind in kinds:
                found.append((i, e))
            else:
                left_out += 1
        return {"total": len(found), "offset": offset, "items": [self._item(i, e) for i, e in found[offset : offset + limit]]} | ({"carried": left_out} if left_out else {})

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

    def machine(self, number: int) -> dict:
        """All that is known of one machine: who made it, whose orders it follows, what it can do, every order it got, and what it could not do."""
        name, follow = f"program {number}", Followers()
        got = {"machine": number, "by": None, "day": None, "about": "", "does": {}, "why": "", "weapon": None, "boss": None, "orders": [], "trouble": [], "gone": None}
        known, put, judged = None, Counter(), {}
        for i, e in enumerate(self.log):
            kind, mine = e["kind"], e.get("number") == number
            follow.read(i, e)
            if kind == "program" and mine:
                got |= {"by": e["by"], "day": e["day"], "about": e.get("about", "")}
                if name in follow.orders:  # made like another, and with its orders
                    at, text = follow.orders[name]
                    got["orders"].append({"i": at, "day": e["day"], "by": follow.boss.get(name), "text": text})
            elif kind == "rated":
                said = {"does": e.get("does") or {}, "why": e.get("why") or "", "weapon": None}
                judged[design(e["text"], e["shares"])] = said
                if mine:
                    got |= {**said, "about": e["text"]}
            elif kind == "weapon" and e.get("number") is not None:
                key = design(e["text"], e["shares"])
                judged[key] = {**judged.get(key, {}), "weapon": {k: e[k] for k in ("reach", "beings", "machines", "guard", "why")}}
                if mine:
                    got |= judged[key]
            elif kind == "build" and mine:
                put[e.get("what")] += e.get("units", 0)
                got |= judged.get(design(got["about"], shares_of(put)), {})
            elif kind == "orders" and name in e["to"]:
                got["orders"].append({"i": i, "day": e["day"], "by": e["by"], "text": e.get("text", "")})
            elif kind == "ways":
                wrong = next((said for n, said in e["stuck"] if n == number), None)
                if wrong:
                    got["trouble"].append({"day": e["day"], "text": wrong})
            elif (kind in FELL or kind == "removed") and mine:
                got["gone"] = e["day"]
            known = known or mine or kind == "day" and str(number) in e["programs"]
        if not known:
            raise KeyError(f"no machine {number}")
        return got | {"boss": follow.boss.get(name)}

    # ------------------------------------------------------------------ a day, hour by hour
    @cached_property
    def by_the_hour(self) -> bool:
        """Bodies work by the hour here (``crews.py``): each thing in the log has its hour, and not only the answers."""
        return any("hour" in e and e["kind"] not in ("look", "hours") for e in self.log)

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
        begun = self.game.get("demo") or any(e["kind"] not in AT_DAWN for e in self.log[self.mornings[last] + 1 :])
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
        people, ways = {k: v[0] for k, v in (after.get("people") or {}).items()}, {}
        if self.by_the_hour:
            ways = tracks(rows, {f"program {n}": v[4] for n, v in (before.get("programs") or {}).items() if v[4:] and v[4]})
        start = {k: list(v[0]) for k, v in before["people"].items()} if before else self._first_morning([e for _, e in rows], people) | {k: v[0][1:] for k, v in ways.items() if k in self.minds}
        at = {**start, **{f"program {n}": list(v[0]) for n, v in (before.get("programs") or {}).items()}}
        came = came_of_force(rows)
        shown = [(i, {**e, **came.get(i, {})}) for i, e in rows if e["kind"] in SHOWN]
        most = room([len(t) for _, e in shown for t in words_of(e).values()], ROOM)
        if self.by_the_hour:
            hours, places = self._clock(rows, at, ways)
        else:
            hours, places = self._hours(rows, at), {}
        acts = [self._act(i, e, hours[i], at, most, places.get(i)) for i, e in shown]  # one after the other, for each act leaves ``at`` as it finds it next
        other = Counter(e["kind"] for _, e in rows if e["kind"] not in (*SHOWN, "look", "hours", "ways"))
        played = {"day": day, "hours": "recorded" if any("hour" in e for _, e in rows) else "guessed", "start": start, "acts": acts, "other": dict(other)}
        if self.by_the_hour:
            played |= {"ways": ways, "trouble": {f"program {n}": said for _, e in rows if e["kind"] == "ways" for n, said in e["stuck"]}}
        return played

    def _clock(self, rows: list[tuple[int, dict]], at: dict, ways: dict[str, list[list]]) -> tuple[dict[int, tuple[float, float | None]], dict[int, list[int]]]:
        """Of each event of a day by the hour: when it began and was over, and where it was done.

        The log has the hours. But a being is at the end of its way at once, as far as the world is concerned, and the log gives what it says
        and hands over there the hour of its answer. Here that happens when the way is done.
        """
        hours, places, arrived = {}, {}, {}
        new = {f"program {e['number']}": list(e["at"]) for _, e in rows if e["kind"] == "program"}
        place = lambda who, hour: whereabouts(ways.get(who), hour) or new.get(who) or at.get(who)
        for i, e in rows:
            hour, who = float(e.get("hour", 0)), e.get("by") or e.get("name") or ""
            if e["kind"] in ("ran", *FELL):
                who = f"program {e['number']}"
            if e["kind"] == "move":
                arrived[who] = e.get("till", hour)
            there = max(math.floor(hour) + 1, arrived.get(who, 0))  # when the clock shows this hour, the bodies have mostly done what they do in it
            if e["kind"] in ("say", "wrote", "give", "take", "picked up", *BOOK) and not e.get("by_orders"):
                hour = max(hour, arrived.get(who, 0))
            hours[i] = round(hour, 2), e.get("till")
            other = e.get("to") if e["kind"] == "give" else e.get("of") if e["kind"] == "take" else f"program {e['number']}" if e["kind"] == "build" else None
            if "at" in e:
                places[i] = list(e["at"])
            elif other:  # after the step of this hour or before it: wherever the two were in reach of each other
                spots = [(place(who, h), place(other, h)) for h in (there, math.floor(hour))]
                places[i] = next((a for a, b in spots if a and b and dist(a, b) <= REACH), spots[0][0])
            else:
                places[i] = place(who, there)
        return hours, places

    def _hours(self, rows: list[tuple[int, dict]], at: dict) -> dict[int, tuple[float, float | None]]:
        """Of each event: the hour at which it begins and, if it takes time, the hour at which it is done.

        An answer and the words and gifts in it have the hour at which it was given. Its pieces of work follow one after the other, and are
        over before the same being answers again. What comes after a way in the same answer happens when the way is done.
        """
        night = lambda e: e["kind"] in ("ran", "asleep", "woke", "died", *FELL) or str(e.get("by") or "").startswith("program ")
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

    def _act(self, i: int, e: dict, hour: tuple[float, float | None], at: dict, most: int, place: list[int] | None = None) -> dict:
        """One act of a played day. ``at`` knows where everybody and every machine is, and is kept up. ``place``: where it was done, if that is known better."""
        kind, by = e["kind"], e.get("by") or e.get("name") or ""
        number, to, label = e.get("number"), e.get("to"), ""
        if kind in ("ran", *FELL):
            by = f"program {number}"
        elif kind == "orders":
            to, label = [by if name == "self" else name for name in to], "their own body" if to == ["self"] else ""
        elif kind == "move":
            at[by], to = list(to), []
        elif kind == "born":
            to, at[e["name"]] = [e["name"]], at.get(by)
        elif kind == "arrival":
            by = e.get("name") or by
            if "at" in e:
                at[by] = list(e["at"])
        elif kind == "take":
            to = e.get("of")
        elif kind == "force":
            to = e["on"]
        elif kind == "wrote":
            label = f"page {number}"
        elif kind in ("program", "build", "open", "lock", "co_lock", "co_lock_transfer", "co_lock_drop", "co_lock_pruned", "rewrite", "removed"):
            to = f"program {number}"
            if kind == "program":
                at[to] = list(e["at"])
        elif kind in ("writing handed", "writing taken", "writing destroyed"):
            to = e.get("to") or e.get("of") or ""
        if isinstance(to, str) and kind == "say":
            to, label = [], to  # so many heard it that the history does not name them
        to = to if isinstance(to, list) else [to] if to else []
        for name in (by, *to):
            number = machine(name) if number is None else number
        spot = list(e["at"]) if kind in ("gather", "program", "relay", "inspect", "post", "anomaly", "world_event", "arrival") and "at" in e else list(at[by]) if kind == "move" else place or at.get(by)
        act = {"i": i, "hour": hour[0], "kind": "book" if kind in BOOK else "broken" if kind in FELL else kind, "by": by, "at": spot, "to": to, "label": label or ", ".join(to)}
        if hour[1] is not None:
            act["till"] = hour[1]
        if e.get("by_orders"):
            act |= {"by_orders": True, "times": e.get("times", 1)}
        if number is not None:
            act["number"] = number
        if kind == "relay":
            if e.get("id") is not None:
                act["id"] = e["id"]
            if e.get("reward") is not None:
                act["reward"] = round(float(e["reward"]) / 100, 2)
            if isinstance(e.get("need"), dict):
                act["need"] = {str(k): round(float(v) / 100, 2) for k, v in e["need"].items()}
            if isinstance(e.get("brought"), dict):
                act["brought"] = {str(who): {str(k): round(float(v) / 100, 2) for k, v in got.items()} for who, got in e["brought"].items() if isinstance(got, dict)}
        elif kind == "inspect":
            if e.get("target"):
                act["target"] = e["target"]
            if e.get("archetype"):
                act["archetype"] = e["archetype"]
        elif kind == "combine":
            act |= {"inputs": list(e.get("inputs") or ()), "outcome": e.get("outcome", "nothing"), "got": round(float(e.get("got") or 0) / 100, 2)}
        elif kind == "signal":
            if e.get("via"):
                act["via"] = list(e["via"])
        elif kind == "sign":
            if e.get("signers"):
                act["signers"] = list(e["signers"])
        elif kind == "anomaly":
            if e.get("id") is not None:
                act["id"] = e["id"]
            if e.get("archetype"):
                act["archetype"] = e["archetype"]
        elif kind == "world_event":
            act["by"] = "The land"
            if e.get("event"):
                act["event"] = e["event"]
        elif kind == "arrival":
            if e.get("reason"):
                act["reason"] = e["reason"]
            if e.get("biome"):
                act["biome"] = e["biome"]
        if "what" in e or kind == "burn":
            act |= {"what": e.get("what", "coal"), "units": round(float(e.get("units", e.get("coal", e.get("got"))) or 0) / 100, 2)}
        if kind in ("smelt", "burn"):
            act["got"] = round(float(e["got"]) / 100, 2)
        if kind == "open":
            act["good"] = bool(e.get("good"))
        if kind == "force":
            act |= {"spent": round(float(e.get("units") or 0) / 100, 2), "did": e.get("did", "")} | ({"late": True} if e.get("late") else {})
            act |= {k: e[k] for k in ("with", "far") if k in e}
            took = re.fullmatch(r"took ([\d.]+) (.+)", act["did"])
            if took and float(took[1]):
                act |= {"what": took[2], "units": float(took[1])}
        if kind in ("co_lock", "co_lock_transfer", "co_lock_drop", "co_lock_pruned"):
            act["custodians"] = list(e.get("custodians") or ())
            if e.get("partner"):
                act["partner"] = e["partner"]
            if e.get("to"):
                act["target_to"] = e["to"]
        elif kind == "sealed_design":
            act["what"] = e.get("thing")
            if e.get("sealed_by"):
                act["sealed_by"] = e["sealed_by"]
        elif kind in ("writing handed", "writing taken", "writing destroyed"):
            act["what"] = f"writing {number}"
        if kind in ("give", "take") and e.get("lost"):
            act["lost"] = round(float(e["lost"]) / 100, 2)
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
    if what == "machine":
        return archive.machine(int(asked.get("number") or 0))
    if what == "day":
        return archive.day(int(asked.get("day") or 0))
    if what == "talk":
        kinds = tuple(k for k in asked.get("kind", "").split(",") if k in (*TALK, "orders", "carried")) or TALK
        day = int(asked["day"]) if asked.get("day") else None
        return archive.talk(asked.get("agent", ""), asked.get("with", ""), day, kinds, asked.get("q", ""), max(0, int(asked.get("offset") or 0)), max(1, min(1000, int(asked.get("limit") or 200))))
    raise KeyError(f"nothing called {what!r}")
