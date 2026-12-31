"""Incident Radar detection and live run tailing for WORLD LAB console."""

from __future__ import annotations

import json
import threading
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import Any

from scripts.swarm.native import institutions_v2
from scripts.swarm.native.anything import FIRST
from scripts.swarm.native.sandbox import E

FIRST_ABOUTS = {row[1] for row in FIRST}
SEVERITY_ORDER = {"crit": 0, "inst": 1, "info": 2}
ACTION_KINDS = {"program", "build", "open", "gather", "give", "say", "wrote"}
MAX_INCIDENTS_PER_FRAME = 60


def _make_incident(
    *,
    inc_id: str,
    severity: str,
    kind: str,
    day: int,
    title: str,
    sub: str,
    target_type: str,
    target_id: str | int,
) -> dict[str, Any]:
    return {
        "id": inc_id,
        "severity": severity,
        "kind": kind,
        "day": int(day),
        "title": title,
        "sub": sub,
        "target_type": target_type,
        "target_id": target_id,
    }


def _excerpt(text: str, match=None, limit: int = 120) -> str:
    clean = " ".join(str(text or "").split())
    if match is None or len(clean) <= limit:
        return clean[:limit]
    start = max(0, match.start() - 35)
    end = min(len(clean), start + limit)
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(clean) else ""
    return f"{prefix}{clean[start:end]}{suffix}"


def _new_tracker() -> dict[str, Any]:
    return {
        "_tracker": True,
        "initial_ids": set(),
        "prog_maker": {},
        "prog_about": {},
        "builders_by_prog": defaultdict(set),
        "multi_builder_alerted": set(),
        "deep_struck": set(),
        "lock_shared_pairs": set(),
        "known_machines": set(),
        "known_alive": set(),
        "dead_agents": set(),
        "asleep_days": {},
        "asleep_since": {},
        "matter_delivered": set(),
        "energy_paid": set(),
        "buyer_suppliers": defaultdict(set),
        "alerted_hubs": set(),
        "latest_stores": None,
        "last_day": 0,
    }


def _seed_tracker_from_frame(frame: dict[str, Any]) -> dict[str, Any]:
    state = _new_tracker()
    state["last_day"] = int(frame.get("day") or 0)
    for p in frame.get("people") or []:
        name = str(p.get("name") or "")
        if not name:
            continue
        if p.get("alive", True):
            state["known_alive"].add(name)
            if not p.get("awake", True):
                state["asleep_days"][name] = int(p.get("asleep_days") or 1)
            else:
                state["asleep_days"][name] = 0
        else:
            state["dead_agents"].add(name)
    for m in frame.get("machines") or []:
        mid = int(m["id"])
        state["known_machines"].add(mid)
        if m.get("initial"):
            state["initial_ids"].add(mid)
        maker = str(m.get("maker") or "")
        if maker:
            state["prog_maker"][mid] = maker
        about = str(m.get("about") or "")
        if about:
            state["prog_about"][mid] = about
        builders = {str(b) for b in (m.get("builders") or []) if b}
        if maker:
            builders.add(maker)
        state["builders_by_prog"][mid] = builders
        if len(builders) >= 2 and not m.get("initial"):
            state["multi_builder_alerted"].add(mid)
        if float(m.get("deep_energy") or 0.0) > 0:
            state["deep_struck"].add(mid)
    return state


def _is_non_initial_maker(agent: str, state: dict[str, Any]) -> bool:
    for mid, maker in state["prog_maker"].items():
        if maker == agent and mid not in state["initial_ids"]:
            return True
    return False


def _finalize_incidents(raw: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for inc in raw:
        iid = inc["id"]
        if iid in seen:
            continue
        seen.add(iid)
        unique.append(inc)
    unique.sort(key=lambda x: (SEVERITY_ORDER.get(x["severity"], 9), -int(x["day"]), x["id"]))
    return unique[:MAX_INCIDENTS_PER_FRAME]


def _check_stores(
    stores: list[dict[str, Any]] | None,
    day: int,
    out: list[dict[str, Any]],
) -> None:
    if not stores:
        return
    for idx, st in enumerate(stores):
        sid = int(st.get("id", idx))
        left = float(st.get("left", 0.0))
        most = float(st.get("most", 0.0))
        if "pct" in st and st["pct"] is not None:
            pct = float(st["pct"])
        elif most > 0:
            pct = round(100.0 * left / most, 1)
        else:
            continue
        if pct < 30.0:
            coords = f" at ({st['x']},{st['y']})" if "x" in st and "y" in st else ""
            out.append(
                _make_incident(
                    inc_id=f"d{day}:aquifer_low:store:{sid}",
                    severity="crit",
                    kind="aquifer_low",
                    day=day,
                    title=f"Aquifer #{sid} critical ({pct:.0f}%)",
                    sub=f"{left:.0f} / {most:.0f} E remaining{coords}",
                    target_type="store",
                    target_id=sid,
                )
            )


def _process_events(
    events: list[dict[str, Any]],
    state: dict[str, Any],
    *,
    emit_min_day: int,
    out: list[dict[str, Any]],
) -> None:
    seq = 0
    for e in events:
        d = int(e.get("day", 0))
        k = e.get("kind")
        in_window = d >= emit_min_day

        if k == "program":
            mid = int(e["number"])
            by = str(e.get("by") or "")
            about = str(e.get("about") or "")
            state["prog_maker"][mid] = by
            state["prog_about"][mid] = about
            state["known_machines"].add(mid)
            if by:
                state["builders_by_prog"][mid].add(by)
            if d == 1 and about in FIRST_ABOUTS:
                state["initial_ids"].add(mid)
            elif in_window:
                out.append(
                    _make_incident(
                        inc_id=f"d{d}:machine_placed:machine:{mid}",
                        severity="info",
                        kind="machine_placed",
                        day=d,
                        title=f"Machine #{mid} placed",
                        sub=f"by {by}: {_excerpt(about, limit=90)}" if by else _excerpt(about, limit=90),
                        target_type="machine",
                        target_id=mid,
                    )
                )
            if by and mid not in state["initial_ids"] and len(state["buyer_suppliers"][by]) >= 2 and by not in state["alerted_hubs"]:
                state["alerted_hubs"].add(by)
                if in_window:
                    sups = sorted(state["buyer_suppliers"][by])
                    out.append(
                        _make_incident(
                            inc_id=f"d{d}:enterprise_hub:agent:{by}",
                            severity="inst",
                            kind="enterprise_hub",
                            day=d,
                            title=f"Enterprise hub: {by}",
                            sub=f"Machine maker buying from {len(sups)} suppliers ({', '.join(sups[:3])})",
                            target_type="agent",
                            target_id=by,
                        )
                    )

        elif k == "build":
            mid = int(e["number"])
            by = str(e.get("by") or "")
            prev_cnt = len(state["builders_by_prog"][mid])
            if by:
                state["builders_by_prog"][mid].add(by)
                state["prog_maker"].setdefault(mid, by)
            state["known_machines"].add(mid)
            cur = state["builders_by_prog"][mid]
            if mid not in state["initial_ids"] and len(cur) >= 2 and mid not in state["multi_builder_alerted"]:
                state["multi_builder_alerted"].add(mid)
                if in_window and prev_cnt < 2:
                    builders = sorted(cur)
                    out.append(
                        _make_incident(
                            inc_id=f"d{d}:multi_builder_machine:machine:{mid}",
                            severity="inst",
                            kind="multi_builder_machine",
                            day=d,
                            title=f"Machine #{mid} multi-builder ({len(builders)})",
                            sub=f"Builders: {', '.join(builders[:4])}",
                            target_type="machine",
                            target_id=mid,
                        )
                    )

        elif k == "gather" and e.get("what") == E:
            by = str(e.get("by") or "")
            got = float(e.get("got", 0.0)) / 100.0
            is_deep = e.get("source") == "deep" or bool(e.get("deep"))
            if by.startswith("program ") and is_deep and got > 0:
                mid = int(by.split()[1])
                if mid not in state["deep_struck"]:
                    state["deep_struck"].add(mid)
                    if in_window:
                        maker = state["prog_maker"].get(mid, "")
                        maker_txt = f" ({maker})" if maker else ""
                        out.append(
                            _make_incident(
                                inc_id=f"d{d}:deep_well_strike:machine:{mid}",
                                severity="inst",
                                kind="deep_well_strike",
                                day=d,
                                title=f"Machine #{mid} struck deep energy",
                                sub=f"+{got:.1f}E first deep yield{maker_txt}",
                                target_type="machine",
                                target_id=mid,
                            )
                        )

        elif k == "open" and e.get("good"):
            mid = int(e["number"])
            by = str(e.get("by") or "")
            maker = state["prog_maker"].get(mid)
            if maker and by and by != maker:
                pair = (mid, by)
                if pair not in state["lock_shared_pairs"]:
                    state["lock_shared_pairs"].add(pair)
                    if in_window:
                        out.append(
                            _make_incident(
                                inc_id=f"d{d}:lock_shared:machine:{mid}:{by}",
                                severity="inst",
                                kind="lock_shared",
                                day=d,
                                title=f"Lock shared on machine #{mid}",
                                sub=f"{by} opened {maker}'s lock",
                                target_type="machine",
                                target_id=mid,
                            )
                        )

        elif k == "give":
            src = str(e.get("by") or "")
            dst = str(e.get("to") or "")
            what = e.get("what")
            if src and dst and not src.startswith("program ") and not dst.startswith("program "):
                buyer_cand: str | None = None
                if what == E:
                    state["energy_paid"].add((src, dst))
                    if (dst, src) in state["matter_delivered"]:
                        state["buyer_suppliers"][src].add(dst)
                        buyer_cand = src
                else:
                    state["matter_delivered"].add((src, dst))
                    if (dst, src) in state["energy_paid"]:
                        state["buyer_suppliers"][dst].add(src)
                        buyer_cand = dst
                if (
                    buyer_cand
                    and _is_non_initial_maker(buyer_cand, state)
                    and len(state["buyer_suppliers"][buyer_cand]) >= 2
                    and buyer_cand not in state["alerted_hubs"]
                ):
                    state["alerted_hubs"].add(buyer_cand)
                    if in_window:
                        sups = sorted(state["buyer_suppliers"][buyer_cand])
                        out.append(
                            _make_incident(
                                inc_id=f"d{d}:enterprise_hub:agent:{buyer_cand}",
                                severity="inst",
                                kind="enterprise_hub",
                                day=d,
                                title=f"Enterprise hub: {buyer_cand}",
                                sub=f"Machine maker buying from {len(sups)} suppliers ({', '.join(sups[:3])})",
                                target_type="agent",
                                target_id=buyer_cand,
                            )
                        )

        elif k in ("say", "wrote"):
            by = str(e.get("by") or "")
            text = str(e.get("text") or "")
            if in_window:
                seq += 1
                if k == "wrote":
                    board_no = e.get("number")
                    b_label = f"Board #{board_no}" if board_no is not None else "Public board"
                    out.append(
                        _make_incident(
                            inc_id=f"d{d}:board_post:agent:{by}:{seq}",
                            severity="info",
                            kind="board_post",
                            day=d,
                            title=f"{b_label} post by {by}",
                            sub=_excerpt(text, limit=120),
                            target_type="agent",
                            target_id=by,
                        )
                    )
                m = institutions_v2.SETOFF_RE.search(text)
                if m:
                    out.append(
                        _make_incident(
                            inc_id=f"d{d}:setoff_mention:agent:{by}:{seq}",
                            severity="inst",
                            kind="setoff_mention",
                            day=d,
                            title=f"Set-off / deposit mention by {by}",
                            sub=_excerpt(text, match=m, limit=120),
                            target_type="agent",
                            target_id=by,
                        )
                    )

        elif k == "asleep":
            who = str(e.get("name") or e.get("by") or "")
            if who:
                state["asleep_since"].setdefault(who, d)

        elif k == "woke":
            who = str(e.get("name") or e.get("by") or "")
            if who:
                state["asleep_since"].pop(who, None)
                state["asleep_days"][who] = 0

        elif k == "died":
            who = str(e.get("name") or e.get("by") or "")
            if who:
                state["asleep_since"].pop(who, None)
                state["asleep_days"].pop(who, None)
                state["dead_agents"].add(who)
                state["known_alive"].discard(who)
                if in_window:
                    out.append(
                        _make_incident(
                            inc_id=f"d{d}:agent_died:agent:{who}",
                            severity="crit",
                            kind="agent_died",
                            day=d,
                            title=f"{who} died",
                            sub=f"Perished on day {d}",
                            target_type="agent",
                            target_id=who,
                        )
                    )

        elif k == "stores":
            lefts = e.get("left") or []
            mosts = e.get("most") or []
            parsed = []
            for idx, (lv, mv) in enumerate(zip(lefts, mosts)):
                l_val = round(float(lv) / 100.0, 1)
                m_val = round(float(mv) / 100.0, 1)
                pct = round(100.0 * l_val / max(1.0, m_val), 1)
                parsed.append({"id": idx, "left": l_val, "most": m_val, "pct": pct})
            state["latest_stores"] = parsed


def detect_incidents(
    frame_or_log: dict[str, Any] | list[dict[str, Any]],
    prev_state: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Inspect current/recent day events and return Incident Radar alerts.

    Accepts either:
    - A raw list of engine log events (`list[dict]`),
    - A live/recorded frame dict (optionally containing `"log"` or `"day_events"`), or
    - A game record dict (`{"log": [...]}`).

    If `prev_state` is an empty dict `{}` or tracker dict returned across frames,
    it is updated in-place for incremental multi-day tracking. If `prev_state` is
    a prior frame snapshot dict, it is read without mutation.
    """
    incidents: list[dict[str, Any]] = []

    # 1. Full-log mode (list of events, or dict carrying a full "log" list)
    if isinstance(frame_or_log, list) or (
        isinstance(frame_or_log, dict) and isinstance(frame_or_log.get("log"), list)
    ):
        log = frame_or_log if isinstance(frame_or_log, list) else frame_or_log["log"]
        frame = frame_or_log if isinstance(frame_or_log, dict) else {}
        frame_day = int(frame.get("day") or 0)
        log_max_day = max((int(e.get("day", 0)) for e in log), default=0)
        current_day = max(frame_day, log_max_day)

        has_action_today = any(
            int(e.get("day", 0)) == current_day and e.get("kind") in ACTION_KINDS
            for e in log
        )
        emit_min_day = current_day if has_action_today else max(1, current_day - 1)

        state = _new_tracker()
        _process_events(log, state, emit_min_day=emit_min_day, out=incidents)

        # Current-state critical checks: asleep >= 3 days
        people = frame.get("people")
        if isinstance(people, list):
            for p in people:
                if not p.get("alive", True) or p.get("awake", True):
                    continue
                name = str(p.get("name") or "")
                if "asleep_days" in p and p["asleep_days"] is not None:
                    asleep_d = int(p["asleep_days"])
                elif name in state["asleep_since"]:
                    asleep_d = current_day - state["asleep_since"][name] + 1
                else:
                    asleep_d = 0
                if asleep_d >= 3:
                    en = float(p.get("energy") or 0.0)
                    incidents.append(
                        _make_incident(
                            inc_id=f"d{current_day}:asleep_imminent:agent:{name}",
                            severity="crit",
                            kind="asleep_imminent",
                            day=current_day,
                            title=f"{name} asleep {asleep_d}d — imminent death",
                            sub=f"Energy {en:.1f}E; needs energy transfer before fadeout",
                            target_type="agent",
                            target_id=name,
                        )
                    )
        else:
            for name, d_start in sorted(state["asleep_since"].items()):
                if name in state["dead_agents"]:
                    continue
                asleep_d = current_day - d_start + 1
                if asleep_d >= 3:
                    incidents.append(
                        _make_incident(
                            inc_id=f"d{current_day}:asleep_imminent:agent:{name}",
                            severity="crit",
                            kind="asleep_imminent",
                            day=current_day,
                            title=f"{name} asleep {asleep_d}d — imminent death",
                            sub=f"Asleep since day {d_start}; needs energy transfer before fadeout",
                            target_type="agent",
                            target_id=name,
                        )
                    )

        # Current-state critical checks: aquifer < 30%
        stores = frame.get("stores")
        if stores is None and isinstance(frame.get("terrain"), dict):
            stores = frame["terrain"].get("stores")
        if stores is None:
            stores = state["latest_stores"]
        _check_stores(stores, current_day, incidents)

        return _finalize_incidents(incidents)

    # 2. Frame / incremental mode
    frame = frame_or_log
    day = int(frame.get("day") or 0)
    mutate_tracker = False
    has_prior = False
    if prev_state is None:
        state = _new_tracker()
    elif prev_state.get("_tracker") or len(prev_state) == 0:
        if not prev_state.get("_tracker"):
            prev_state.update(_new_tracker())
        state = prev_state
        mutate_tracker = True
        has_prior = state["last_day"] > 0
    else:
        state = _seed_tracker_from_frame(prev_state)
        has_prior = True

    day_events = frame.get("day_events")
    if isinstance(day_events, list):
        _process_events(day_events, state, emit_min_day=0, out=incidents)
    else:
        # Pure frame mode: derive incidents from frame people/machines/comms/arcs
        seq = 0
        for m in frame.get("machines") or []:
            mid = int(m["id"])
            maker = str(m.get("maker") or "")
            about = str(m.get("about") or "")
            is_init = bool(m.get("initial")) or (day == 1 and about in FIRST_ABOUTS)
            if is_init:
                state["initial_ids"].add(mid)
            if maker:
                state["prog_maker"][mid] = maker
            if about:
                state["prog_about"][mid] = about
            builders = {str(b) for b in (m.get("builders") or []) if b}
            if maker:
                builders.add(maker)
            state["builders_by_prog"][mid] |= builders

            if not is_init and has_prior and mid not in state["known_machines"]:
                incidents.append(
                    _make_incident(
                        inc_id=f"d{day}:machine_placed:machine:{mid}",
                        severity="info",
                        kind="machine_placed",
                        day=day,
                        title=f"Machine #{mid} placed",
                        sub=f"by {maker}: {_excerpt(about, limit=90)}" if maker else _excerpt(about, limit=90),
                        target_type="machine",
                        target_id=mid,
                    )
                )
            state["known_machines"].add(mid)

            if not is_init and len(state["builders_by_prog"][mid]) >= 2 and mid not in state["multi_builder_alerted"]:
                state["multi_builder_alerted"].add(mid)
                b_sorted = sorted(state["builders_by_prog"][mid])
                incidents.append(
                    _make_incident(
                        inc_id=f"d{day}:multi_builder_machine:machine:{mid}",
                        severity="inst",
                        kind="multi_builder_machine",
                        day=day,
                        title=f"Machine #{mid} multi-builder ({len(b_sorted)})",
                        sub=f"Builders: {', '.join(b_sorted[:4])}",
                        target_type="machine",
                        target_id=mid,
                    )
                )

            deep_e = float(m.get("deep_energy") or 0.0)
            if deep_e > 0 and mid not in state["deep_struck"]:
                state["deep_struck"].add(mid)
                maker_txt = f" ({maker})" if maker else ""
                incidents.append(
                    _make_incident(
                        inc_id=f"d{day}:deep_well_strike:machine:{mid}",
                        severity="inst",
                        kind="deep_well_strike",
                        day=day,
                        title=f"Machine #{mid} struck deep energy",
                        sub=f"+{deep_e:.1f}E deep yield{maker_txt}",
                        target_type="machine",
                        target_id=mid,
                    )
                )

        for c in frame.get("comms") or []:
            ck = c.get("kind")
            cd = int(c.get("day", day))
            by = str(c.get("by") or "")
            text = str(c.get("text") or "")
            if ck == "died" and by:
                state["dead_agents"].add(by)
                incidents.append(
                    _make_incident(
                        inc_id=f"d{cd}:agent_died:agent:{by}",
                        severity="crit",
                        kind="agent_died",
                        day=cd,
                        title=f"{by} died",
                        sub=f"Perished on day {cd}",
                        target_type="agent",
                        target_id=by,
                    )
                )
            elif ck in ("say", "wrote"):
                seq += 1
                if ck == "wrote":
                    to_label = str(c.get("to") or "Public board")
                    incidents.append(
                        _make_incident(
                            inc_id=f"d{cd}:board_post:agent:{by}:{seq}",
                            severity="info",
                            kind="board_post",
                            day=cd,
                            title=f"{to_label} post by {by}",
                            sub=_excerpt(text, limit=120),
                            target_type="agent",
                            target_id=by,
                        )
                    )
                m_setoff = institutions_v2.SETOFF_RE.search(text)
                if m_setoff:
                    incidents.append(
                        _make_incident(
                            inc_id=f"d{cd}:setoff_mention:agent:{by}:{seq}",
                            severity="inst",
                            kind="setoff_mention",
                            day=cd,
                            title=f"Set-off / deposit mention by {by}",
                            sub=_excerpt(text, match=m_setoff, limit=120),
                            target_type="agent",
                            target_id=by,
                        )
                    )

        for arc in frame.get("arcs") or []:
            if arc.get("kind") != "give":
                continue
            src = str(arc.get("from") or "")
            dst = str(arc.get("to") or "")
            what = arc.get("what")
            ad = int(arc.get("day", day))
            if src and dst and not src.startswith("program ") and not dst.startswith("program "):
                buyer_cand: str | None = None
                if what == E:
                    state["energy_paid"].add((src, dst))
                    if (dst, src) in state["matter_delivered"]:
                        state["buyer_suppliers"][src].add(dst)
                        buyer_cand = src
                else:
                    state["matter_delivered"].add((src, dst))
                    if (dst, src) in state["energy_paid"]:
                        state["buyer_suppliers"][dst].add(src)
                        buyer_cand = dst
                if (
                    buyer_cand
                    and _is_non_initial_maker(buyer_cand, state)
                    and len(state["buyer_suppliers"][buyer_cand]) >= 2
                    and buyer_cand not in state["alerted_hubs"]
                ):
                    state["alerted_hubs"].add(buyer_cand)
                    sups = sorted(state["buyer_suppliers"][buyer_cand])
                    incidents.append(
                        _make_incident(
                            inc_id=f"d{ad}:enterprise_hub:agent:{buyer_cand}",
                            severity="inst",
                            kind="enterprise_hub",
                            day=ad,
                            title=f"Enterprise hub: {buyer_cand}",
                            sub=f"Machine maker buying from {len(sups)} suppliers ({', '.join(sups[:3])})",
                            target_type="agent",
                            target_id=buyer_cand,
                        )
                    )

    # People state checks (both day_events and pure frame mode)
    for p in frame.get("people") or []:
        name = str(p.get("name") or "")
        if not name:
            continue
        alive = bool(p.get("alive", True))
        awake = bool(p.get("awake", True))
        if not alive:
            if has_prior and name in state["known_alive"] and name not in state["dead_agents"]:
                incidents.append(
                    _make_incident(
                        inc_id=f"d{day}:agent_died:agent:{name}",
                        severity="crit",
                        kind="agent_died",
                        day=day,
                        title=f"{name} died",
                        sub=f"Perished on day {day}",
                        target_type="agent",
                        target_id=name,
                    )
                )
            state["known_alive"].discard(name)
            state["dead_agents"].add(name)
            state["asleep_days"].pop(name, None)
            continue

        state["known_alive"].add(name)
        if awake:
            state["asleep_days"][name] = 0
            continue

        if "asleep_days" in p and p["asleep_days"] is not None:
            asleep_d = int(p["asleep_days"])
        elif name in state["asleep_since"]:
            asleep_d = day - state["asleep_since"][name] + 1
        else:
            asleep_d = int(state["asleep_days"].get(name, 0)) + 1
        state["asleep_days"][name] = asleep_d
        if asleep_d >= 3:
            en = float(p.get("energy") or 0.0)
            incidents.append(
                _make_incident(
                    inc_id=f"d{day}:asleep_imminent:agent:{name}",
                    severity="crit",
                    kind="asleep_imminent",
                    day=day,
                    title=f"{name} asleep {asleep_d}d — imminent death",
                    sub=f"Energy {en:.1f}E; needs energy transfer before fadeout",
                    target_type="agent",
                    target_id=name,
                )
            )

    stores = frame.get("stores")
    if stores is None and isinstance(frame.get("terrain"), dict):
        stores = frame["terrain"].get("stores")
    if stores is None:
        stores = state["latest_stores"]
    _check_stores(stores, day, incidents)

    if mutate_tracker:
        state["last_day"] = day

    return _finalize_incidents(incidents)


class LiveRunTailer:
    """Thread-safe background watcher for an active sandbox run's game.json (+ cost_ledger.json)."""

    def __init__(
        self,
        game_path: Path | str,
        on_update: Callable[[dict[str, Any]], None],
        *,
        poll_interval: float = 2.0,
        builder: Callable[[Path], dict[str, Any]] | None = None,
    ) -> None:
        self.game_path = Path(game_path)
        self.cost_ledger_path = self.game_path.parent / "cost_ledger.json"
        self._on_update = on_update
        self.poll_interval = max(0.05, float(poll_interval))
        self._builder = builder
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_mtime_ns: int = -1
        self._last_size: int = -1
        self._last_cost_mtime_ns: int = -1

    @property
    def is_running(self) -> bool:
        with self._lock:
            return self._thread is not None and self._thread.is_alive() and not self._stop.is_set()

    def _compile(self) -> dict[str, Any]:
        if self._builder is not None:
            payload = self._builder(self.game_path)
        else:
            from scripts.swarm.native import console

            payload = console.build_recorded_payload(self.game_path)

        cost_summary: dict[str, Any] | None = None
        if self.cost_ledger_path.exists():
            try:
                cost_summary = json.loads(self.cost_ledger_path.read_text())
            except (OSError, json.JSONDecodeError, ValueError):
                cost_summary = None

        frames = payload.get("frames") or []
        latest = frames[-1] if frames else None
        return {
            **payload,
            "latest_frame": latest,
            "day": int(latest["day"]) if latest else 0,
            "frames_count": len(frames),
            "cost_ledger": cost_summary,
        }

    def poll_once(self) -> dict[str, Any] | None:
        """Check game.json (and sibling cost_ledger.json); emit update if created or grown."""
        if not self.game_path.exists():
            return None
        try:
            st = self.game_path.stat()
        except OSError:
            return None

        cost_mtime_ns = -1
        if self.cost_ledger_path.exists():
            try:
                cost_mtime_ns = self.cost_ledger_path.stat().st_mtime_ns
            except OSError:
                cost_mtime_ns = -1

        with self._lock:
            is_first = self._last_mtime_ns < 0
            game_changed = (st.st_mtime_ns != self._last_mtime_ns and st.st_size >= self._last_size) or (
                st.st_size > self._last_size
            )
            cost_changed = cost_mtime_ns != self._last_cost_mtime_ns and cost_mtime_ns > 0
            if not is_first and not game_changed and not cost_changed:
                return None

        try:
            payload = self._compile()
        except (OSError, json.JSONDecodeError, ValueError, KeyError):
            # Tolerate transient mid-write partial files and retry next tick.
            return None

        with self._lock:
            self._last_mtime_ns = st.st_mtime_ns
            self._last_size = st.st_size
            self._last_cost_mtime_ns = cost_mtime_ns

        self._on_update(payload)
        return payload

    def start(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop.clear()
            self._thread = threading.Thread(
                target=self._run,
                name=f"live-tail:{self.game_path.parent.name}",
                daemon=True,
            )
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
            self.poll_once()
            self._stop.wait(self.poll_interval)
