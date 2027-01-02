"""What the World Lab viewer points out, day by day, and the watcher that follows a running world.

An alert says what the history shows and no more. Where the scorecard (``institutions_v2.py``) counts the same thing, the rule is the same,
so that the number of alerts of a kind over a whole history is the number on the scorecard:

========================  ===================================================================
``enterprise_hub``        ``firms.enterprise_hubs``
``multi_builder_machine`` ``firms.multi_builder_machines``
``deep_well_strike``      ``continuity.wells``
``setoff_mention``        ``credit.setoff_and_deposit_candidates_count``: a search for words, which nobody has checked
========================  ===================================================================

What a machine does by order (``crews.py``) is no gift and no swap. A machine that is built by a machine belongs to the being whose orders
the builder follows, if the history says whose they are (``institutions_v2.Followers``).
"""

from __future__ import annotations

import json
import threading
import traceback
from collections import defaultdict
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from scripts.swarm.native import institutions_v2
from scripts.swarm.native.anything import FIRST
from scripts.swarm.native.console_archive import shorten
from scripts.swarm.native.industry_counts import NEAR
from scripts.swarm.native.sandbox import FADE, E
from scripts.swarm.native.shared import DEPTH

FIRST_ABOUTS = {row[1] for row in FIRST}
SEVERITY_ORDER = {"crit": 0, "inst": 1, "info": 2}
MOST_ALERTS = 60  # in one frame; ``incidents_total`` says how many there were
LOW = 30.0  # per cent of an energy store
LAST = round(1 / FADE)  # the morning asleep on which one is gone for good
LONG = 3  # mornings asleep from which on it is pointed out


def _excerpt(text: str, match=None, limit: int = 120) -> str:
    """A piece of a text, whole words only, around what was found in it."""
    clean = " ".join(str(text or "").split())
    start = 0
    if match is not None and len(clean) > limit:
        found = clean.find(" ".join(match.group(0).split()))
        start = clean.rfind(" ", 0, max(0, found - 35)) + 1
    piece, cut = shorten(clean[start:], limit)
    return f"{'... ' if start else ''}{piece}{' ...' if cut else ''}"


class Radar:
    """Reads a history day by day, in order, and says of each day what is worth a look.

    ``day`` in an alert is the day on which the thing happened, or on which a state began that still lasts. The ``id`` of a lasting state
    stays the same from day to day. ``i`` is the place of the event in the history, where one event stands behind the alert.
    """

    def __init__(self, beings: Iterable[str] = ()) -> None:
        self.beings = set(beings)
        self.follow = institutions_v2.Followers()
        self.maker: dict[int, str] = {}
        self.locker: dict[int, str] = {}
        self.first: set[int] = set()  # the machines that were there at the beginning
        self.builders: dict[int, set[str]] = defaultdict(set)
        self.working: set[int] = set()  # new machines that have brought in energy or matter
        self.lifted: set[int] = set()
        self.opened: set[tuple[int, str]] = set()
        self.open_gifts: list[tuple[int, str, str, str]] = []  # day, giver, taker, thing: not yet answered
        self.suppliers: dict[str, set[str]] = defaultdict(set)
        self.hubs: set[str] = set()
        self.low: dict[int, int] = {}  # of each store that is low: since which day
        self.payouts: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.concentrated: set[int] = set()

    def day(self, day: int, rows: Iterable[tuple[int, dict]], asleep: dict[str, int] | None = None, stores: list[dict] | None = None) -> list[dict[str, Any]]:
        """All alerts of a day, the most serious first. ``asleep``: for how many mornings each sleeper has not woken, as it stands at the end of the day."""
        out: list[dict[str, Any]] = []

        def tell(severity: str, kind: str, target_type: str, target: str | int, title: str, sub: str, *, i: int | None = None, since: int | None = None) -> None:
            alert = {"id": f"{kind}:{target_type}:{target}" if since is not None else f"d{day}:{kind}:{target_type}:{target}" + (f":{i}" if i is not None else ""), "severity": severity, "kind": kind, "day": since if since is not None else day, "title": title, "sub": sub, "target_type": target_type, "target_id": target}
            out.append(alert if i is None else {**alert, "i": i})

        for i, e in rows:
            self._event(day, i, e, tell)
        for who, mornings in sorted((asleep or {}).items()):
            if LONG <= mornings < LAST:
                left = LAST - mornings
                tell("crit", "asleep_imminent", "agent", who, f"{who} has not woken for {mornings} mornings", f"Gone for good {'tomorrow morning' if left == 1 else f'in {left} mornings'} unless somebody gives them enough energy", since=day - mornings + 1)
        for s in stores or []:
            sid, pct = int(s["id"]), float(s["pct"])
            if pct >= LOW:
                self.low.pop(sid, None)
                continue
            since = self.low.setdefault(sid, day)
            tell("crit", "aquifer_low", "store", sid, f"Energy store {sid} is {pct:.0f}% full", f"{s['left']:,.0f} of {s['most']:,.0f} energy is left, {DEPTH * (1 - pct / 100):.1f} deep", since=since)
        out.sort(key=lambda a: (SEVERITY_ORDER[a["severity"]], -a["day"], a["id"]))
        return out

    def _event(self, day: int, i: int, e: dict, tell: Callable[..., None]) -> None:
        kind, by, number = e.get("kind"), str(e.get("by") or ""), e.get("number")
        self.follow.read(i, e)
        owner = self.follow.owner(by) or by
        if kind == "program":
            self.maker[number] = self.locker[number] = owner
            if e.get("day") == 1 and e.get("about") in FIRST_ABOUTS:
                self.first.add(number)
                return
            tell("info", "machine_placed", "machine", number, f"Machine {number} begun", f"by {by}{f', which follows the orders of {owner}' if owner != by else ''}: {_excerpt(e.get('about'), limit=90)}", i=i)
        elif kind == "build":
            self.maker.setdefault(number, owner)
            before = len(self.builders[number])
            if owner in self.beings and e.get("units", 0) > 0:
                self.builders[number].add(owner)
            if number not in self.first and before == 1 and len(self.builders[number]) == 2:
                tell("inst", "multi_builder_machine", "machine", number, f"Machine {number} has a second builder", f"Built by {' and '.join(sorted(self.builders[number]))}", i=i)
        elif kind in ("gather", "burn", "smelt") and by.startswith("program ") and e.get("got", 0) > 0:
            n = int(by.split()[1])
            if n in self.first:
                return
            self.working.add(n)
            if kind == "gather" and e.get("what") == E and (e.get("source") == "deep" or e.get("deep")) and n not in self.lifted:
                self.lifted.add(n)
                tell("inst", "deep_well_strike", "machine", n, f"Machine {n} brought up energy from the deep", f"{e['got'] / 100:.2f} energy, for the first time. Begun by {self.maker.get(n) or 'somebody'}", i=i)
            self._hub(self.maker.get(n, ""), tell, i)
        elif kind == "lock":
            self.locker[number] = by
        elif kind == "co_lock":
            cust = ", ".join(e.get("custodians") or ())
            tell("inst", "co_lock", "machine", number, f"Machine {number} jointly locked", f"Shared lock held by {cust}", i=i)
        elif kind == "co_lock_transfer":
            cust = ", ".join(e.get("custodians") or ())
            tell("inst", "co_lock_transfer", "machine", number, f"Machine {number} lock seat transferred", f"{by} passed their seat to {e.get('to')} ({cust})", i=i)
        elif kind == "co_lock_drop":
            cust = ", ".join(e.get("custodians") or ()) or "open"
            tell("info", "co_lock_drop", "machine", number, f"{by} stepped down from machine {number}'s lock", f"Remaining holders: {cust}", i=i)
        elif kind == "sealed_design":
            thing = e.get("thing") or "item"
            tell("inst", "sealed_design", "agent", by, f"{by} stamped an unforgeable mark: {thing}", f"Only {e.get('sealed_by') or by} (or their machines) can make more of {thing}", i=i)
        elif kind == "writing handed":
            to_name = str(e.get("to") or "")
            if to_name.startswith("program ") and to_name.split()[-1].isdigit():
                n = int(to_name.split()[-1])
                tell("inst", "vault_scroll", "machine", n, f"Writing {number} deposited in machine {n}", f"Handed over by {by}", i=i)
            elif by.startswith("program ") and by.split()[-1].isdigit():
                n = int(by.split()[-1])
                tell("inst", "vault_scroll", "machine", n, f"Machine {n} handed out writing {number}", f"Delivered to {to_name}", i=i)
        elif kind == "writing destroyed" and by.startswith("program ") and by.split()[-1].isdigit():
            n = int(by.split()[-1])
            tell("inst", "vault_scroll", "machine", n, f"Machine {n} retired writing {number}", "Held writing removed by program", i=i)
        elif kind == "open" and e.get("good"):
            if by != self.maker.get(number) and (number, by) not in self.opened:
                self.opened.add((number, by))
                lock = self.locker.get(number)
                tell("inst", "lock_shared", "machine", number, f"{by} can open machine {number}", f"They knew the word. {'The lock is their own' if lock == by else f'The lock is from {lock}'}", i=i)
        elif kind in ("give", "take"):
            if kind == "give":
                self._gift(day, i, e, tell)
            other = str(e.get("to" if kind == "give" else "of") or "")
            lost = int(e.get("lost") or 0)
            units = int(e.get("units") or 0)
            if lost > 0 and e.get("what") == E:
                m_src = by if by.startswith("program ") else other if other.startswith("program ") else ""
                if m_src and m_src.split()[-1].isdigit():
                    m_num = int(m_src.split()[-1])
                    peer = other if by == m_src else by
                    tell("info", "wire_clearing", "machine", m_num, f"Wire transfer via machine {m_num}", f"{units / 100:.2f} energy delivered ({lost / 100:.2f} lost on the line) between {m_src} and {peer}", i=i)
            if kind == "take" and other.startswith("program ") and other.split()[-1].isdigit() and by in self.beings and e.get("what") == E:
                n = int(other.split()[-1])
                self.payouts[n][by] += units
                self._check_concentration(n, tell, i)
            elif kind == "give" and by.startswith("program ") and by.split()[-1].isdigit() and other in self.beings and e.get("what") == E:
                n = int(by.split()[-1])
                self.payouts[n][other] += units
                self._check_concentration(n, tell, i)
        elif kind in ("say", "wrote"):
            text = str(e.get("text") or "")
            if kind == "wrote":
                tell("info", "board_post", "agent", by, f"{by} wrote on page {number}", _excerpt(text), i=i)
            found = institutions_v2.SETOFF_RE.search(text)
            if found:
                tell("info", "setoff_mention", "agent", by, f"{by} may speak of a set-off or a deposit", f"Found by words, not checked: {_excerpt(text, found)}", i=i)
        elif kind == "died":
            tell("crit", "agent_died", "agent", e["name"], f"{e['name']} is gone for good", "In the night, after five mornings without enough energy to wake", i=i)

    def _gift(self, day: int, i: int, e: dict, tell: Callable[..., None]) -> None:
        """A gift that answers one of the last days with something else is a swap. Who paid energy in it has a supplier.

        Each gift counts once, and the oldest open one is answered first. That gives the same pairs as ``industry_counts.swaps``.
        """
        a, z, what = e.get("by"), e.get("to"), e.get("what")
        if a not in self.beings or z not in self.beings:
            return
        logged = int(e.get("day", day))
        self.open_gifts = [g for g in self.open_gifts if g[0] >= logged - NEAR]
        answered = next((g for g in self.open_gifts if g[1] == z and g[2] == a and g[3] != what), None)
        if answered is None:
            self.open_gifts.append((logged, a, z, what))
            return
        self.open_gifts.remove(answered)
        if E in (what, answered[3]):
            buyer, seller = (a, z) if what == E else (z, a)
            self.suppliers[buyer].add(seller)
            self._hub(buyer, tell, i)

    def _check_concentration(self, n: int, tell: Callable[..., None], i: int) -> None:
        if n in self.first or n in self.concentrated or len(self.builders[n]) < 2:
            return
        tot = sum(self.payouts[n].values())
        if tot < 2000:
            return
        top_who, top_amt = max(self.payouts[n].items(), key=lambda kv: kv[1])
        if top_amt / tot >= 0.90:
            self.concentrated.add(n)
            tell("inst", "concentrated_payout", "machine", n, f"Machine {n} payouts concentrated in {top_who}", f"{len(self.builders[n])} builders; {top_amt / 100:.2f} of {tot / 100:.2f} energy ({100 * top_amt / tot:.0f}%) went to {top_who}", i=i)

    def _hub(self, who: str, tell: Callable[..., None], i: int) -> None:
        """A being whose own new machine works and who has bought matter for energy, from however many: the scorecard's rule."""
        sold = sorted(self.suppliers.get(who, ()))
        if who in self.hubs or not sold or not any(self.maker.get(n) == who and self.builders[n] for n in self.working):
            return
        self.hubs.add(who)
        tell("inst", "enterprise_hub", "agent", who, f"Enterprise hub: {who}", f"Their own machine works, and they have bought matter for energy from {len(sold)} {'other' if len(sold) == 1 else 'others'} ({', '.join(sold[:4])}{', ...' if len(sold) > 4 else ''})", i=i)


class LiveRunTailer:
    """Watches the ``game.json`` of a run (and the ``cost_ledger.json`` beside it) in a thread of its own.

    ``on_update`` gets the compiled world whenever one of the two files has changed. A file that is being written cannot be read for a moment;
    that is tried again and said to nobody. If it stays as it is and still cannot be read, or anything else goes wrong, ``on_error`` hears of it
    once, and the watching goes on.
    """

    def __init__(
        self,
        game_path: Path | str,
        on_update: Callable[[dict[str, Any]], None],
        *,
        poll_interval: float = 2.0,
        builder: Callable[[Path], dict[str, Any]] | None = None,
        on_error: Callable[[str], None] | None = None,
    ) -> None:
        self.game_path = Path(game_path)
        self.cost_ledger_path = self.game_path.parent / "cost_ledger.json"
        self._on_update = on_update
        self._on_error = on_error
        self.poll_interval = max(0.05, float(poll_interval))
        self._builder = builder
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._seen: tuple = ()
        self._unread: tuple = ()
        self._last_error = ""

    @property
    def is_running(self) -> bool:
        with self._lock:
            return self._thread is not None and self._thread.is_alive() and not self._stop.is_set()

    def _stamps(self) -> tuple:
        """When the two files were last written, and how long they are."""
        out = []
        for p in (self.game_path, self.cost_ledger_path):
            try:
                st = p.stat()
                out.append((st.st_mtime_ns, st.st_size))
            except OSError:
                out.append(None)
        return tuple(out)

    def _compile(self) -> dict[str, Any]:
        if self._builder is not None:
            payload = self._builder(self.game_path)
        else:
            from scripts.swarm.native import console

            payload = console.build_recorded_payload(self.game_path)
        try:
            cost = json.loads(self.cost_ledger_path.read_text())
        except (OSError, ValueError):
            cost = None
        frames = payload.get("frames") or []
        latest = frames[-1] if frames else None
        return {**payload, "latest_frame": latest, "day": int(latest["day"]) if latest else 0, "frames_count": len(frames), "cost_ledger": cost}

    def poll_once(self) -> dict[str, Any] | None:
        """Compile the world and pass it on, if something has been written since the last time."""
        stamps = self._stamps()
        with self._lock:
            if stamps[0] is None or stamps == self._seen:
                return None
        try:
            payload = self._compile()
        except (OSError, json.JSONDecodeError):
            if stamps == self._unread:
                raise  # it is not being written, and cannot be read
            self._unread = stamps
            return None  # the next look may find it whole
        with self._lock:
            self._seen = stamps
        self._on_update(payload)
        return payload

    def start(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop.clear()
            self._thread = threading.Thread(target=self._run, name=f"live-tail:{self.game_path.parent.name}", daemon=True)
            self._thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        with self._lock:
            self._stop.set()
            t = self._thread
        if t is not None and t.is_alive() and t is not threading.current_thread():
            t.join(timeout=timeout)
        with self._lock:
            if self._thread is t:
                self._thread = None

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.poll_once()
                self._last_error = ""
            except Exception as e:  # noqa: BLE001  whatever it is, the watching must go on, and somebody must hear of it
                said = f"{type(e).__name__}: {e}"
                if said != self._last_error:
                    self._last_error = said
                    traceback.print_exc()
                    if self._on_error:
                        self._on_error(said)
            self._stop.wait(self.poll_interval)
