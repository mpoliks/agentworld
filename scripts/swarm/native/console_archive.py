"""Everything the beings wrote and said, whole, for the World Lab viewer.

The day frames of ``console.py`` carry short pieces so that a world of 200 loads
fast. This module serves the rest on request: the two books each being keeps,
every message, every page. Nothing here is shortened: a piece is given whole, and
a list that is given in parts says how many there are.

The shapes are described in ``dashboard/world_lab/README.md``.
"""

from __future__ import annotations

from collections import Counter

BOOK = ("book", "added to book")
TALK = ("say", "wrote", "give")


class Archive:
    """Reads one history (``minds`` and ``log``) and answers questions about its words."""

    def __init__(self, game: dict) -> None:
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
                died[e["name"]] = e["day"]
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
    if what == "talk":
        kinds = tuple(k for k in asked.get("kind", "").split(",") if k in TALK) or TALK
        day = int(asked["day"]) if asked.get("day") else None
        return archive.talk(asked.get("agent", ""), asked.get("with", ""), day, kinds, asked.get("q", ""), max(0, int(asked.get("offset") or 0)), max(1, min(1000, int(asked.get("limit") or 200))))
    raise KeyError(f"nothing called {what!r}")
