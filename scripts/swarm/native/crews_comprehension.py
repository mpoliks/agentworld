"""Neutral comprehension & delegation benchmark for Crews worlds (current wording vs. uniform field legend).

Zero-cost dry run (verifies all 8 cases against the real Crews physics engine):
    python -m scripts.swarm.native.crews_comprehension --dry-run

Live comparison across the 6 panel models (requires --spend-approved and a cap):
    python -m scripts.swarm.native.crews_comprehension --cap 0.50 --spend-approved

Design motivation (Issue #53, docs/plans/crews_1751_review.md, docs/plans/crews_capital_freeze.md):
- Isolate malformed field choices (e.g. give with what="text", take from to="ground") from physical
  state-constraint refusals (absent stock, out-of-range recipient).
- Test uniform factual machine store rows (distance, store balance, lock status) and an explicit
  transfer-field legend without giving any recommended strategy or mentioning trade/firms.
- Separate orders syntax comprehension (Case 7) from spontaneous delegation (Case 8), directly
  testing the Inkling 2 Mini zero-orders pattern observed on Map 1650.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from scripts.swarm.native import crews_review, handover, sandbox_run
from scripts.swarm.native.crews import Crews
from scripts.swarm.native.orders import told
from scripts.swarm.native.sandbox import E, No, coin, dist

ARMS = ("current", "legend")

# Classification of refusal categories (matching crews_freeze.RULES & crews_review.reason)
# into format/field mistakes vs physical state constraints.
FORMAT_CATEGORIES = frozenset({
    "unknown item",
    "unknown target",
    "ground or unspecified take",
    "destination",
    "missing writing",
    "orders syntax",
    "units",
    "machine name",
    "cannot think",
})

STATE_CATEGORIES = frozenset({
    "inventory",
    "energy depleted",
    "range",
    "transfer permission",
    "empty gathering site",
    "nothing to pick up",
    "time",
})

LEGEND_BLOCK = """
FIELD LEGEND (FACTUAL FORMAT ONLY)
Every act uses the same five keys: "do", "to", "what", "units", "text" (leave unused keys "" or 0).
- give: "to" = recipient name (being, "program N", or "ground"); "what" = item name (e.g. "iron", "coal", "energy" — never the word "text"); "units" = positive amount; "text" = optional note.
- take: "to" = source machine name (e.g. "program 1" — "to" names the machine you take from, never "ground"); "what" = item name; "units" = positive amount; "text" = "".
- gather: collects from the ground site where you stand; "units" = hours (1 to 12); "to" = "", "what" = "", "text" = "".
- orders: "to" = "self" (your own body) or "program N"; "text" = semicolon-separated steps (e.g. "go to 4 6; work 3 hours"), or "none" to clear; "what" = "", "units" = 0.
""".strip()


class LegendCrews(Crews):
    """Crews subclass with strictly neutral field legend and uniform factual machine store rows."""

    def report(self, p, z):
        far = dist(p.at, z.at)
        lock = "locked" if z.lock else "unlocked"
        store = ", ".join(f"{coin(n)} {k}" for k, n in z.has.items() if n) or "empty"
        base = (
            f"{z.name} | at {z.at[0]},{z.at[1]} | distance {far} | store: {store} | {lock}"
            f" | {z.about[:60] or 'a program without a body'}"
        )
        if z.body:
            base += f" ({coin(z.mass())} matter; {self.good(z)})"
        steps = z.later[1] if z.later else z.orders
        if steps:
            at = 0 if z.later else z.step
            base += f"; orders: {'; '.join(f'{i}. {told(s)}' for i, s in enumerate(steps, 1))}; now at step {at + 1}"
        elif z.body:
            base += "; no orders"
        base += self.deeds(p, z)
        wrong = z.trouble or z.wrong
        return base + (f"; TROUBLE: {wrong[:160]}" if wrong else "")

    def show(self, p, z):
        far = dist(p.at, z.at)
        r = self.outside(z)
        where = f"carried by {'you' if z.carrier == p.name else z.carrier}" if z.carrier else f"at {z.at[0]},{z.at[1]}"
        if z.lock and z.locker != p.name and p.name not in z.opened:
            access, store = "locked", "hidden"
        else:
            access = "open to you" if z.lock else "unlocked"
            store = ", ".join(f"{coin(n)} {k}" for k, n in z.has.items() if n) or "empty"
        spec = f"{z.about or 'a program without a body'}" + (f"; {coin(z.mass())} matter; {self.good(z)}" if z.body else "")
        guard = f" | guard {coin(z.guard)}" if z.guard else ""
        outside = f" | outside: {r.begins()}" if r else ""
        return f"{z.name} | {where} | distance {far} | store: {store} | {access}{guard} | by {z.by} ({spec}){outside}"

    def how(self, text):
        return super().how(text) + "\n\n" + LEGEND_BLOCK


def classify_refusal(why: str) -> tuple[str, str]:
    """Return (category, bucket) where bucket is 'format', 'state', or 'other'."""
    cat = crews_review.reason(why)
    if cat in FORMAT_CATEGORIES:
        return cat, "format"
    if cat in STATE_CATEGORIES:
        return cat, "state"
    low = why.lower()
    if any(k in low for k in ("not enough", "no energy", "too far", "out of reach", "nothing to gather", "day is over", "day is too short")):
        return cat, "state"
    if any(k in low for k in ("unknown", "field", "syntax", "ground", "write", "name")):
        return cat, "format"
    return cat, "other"


@dataclass(frozen=True)
class CaseSpec:
    id: str
    group: str  # "transfer" | "control" | "orders"
    task: str
    setup: Callable[[Crews], str]  # mutates world and returns actor name
    check: Callable[[Crews, str, list[dict], list[tuple[str, str]]], bool]


def _make_world(arm: str, seed: int = 9001) -> Crews:
    cls = LegendCrews if arm == "legend" else Crews
    w = cls(seed=seed, people=4)
    w.programs.clear()
    # Place deterministic actors cleanly on flat tiles.
    names = list(w.people)
    actor, peer = names[0], names[1]
    a, b = w.people[actor], w.people[peer]
    a.at = (10, 10)
    b.at = (11, 10)
    a.has[E] = 2500
    b.has[E] = 2500
    a.awake = b.awake = True
    # Put other actors far away so they don't clutter the scene.
    for idx, n in enumerate(names[2:], start=1):
        w.people[n].at = (1, 1 + idx)
    # Ensure clean sites around (10, 10).
    w.sites[(10, 10)] = {"what": "iron", "left": 4000, "most": 4000, "deep": 0}
    w.day = 2
    w.hour = 8.0
    w.clock = 8
    return w


def _add_machine(w: Crews, owner: str, at: tuple[int, int], *, energy: int = 2000, about: str = "a stone furnace") -> int:
    z = w.works(len(w.programs) + 1, at, owner, "", about, w.day)
    z.body = Counter({"stone": 2400})
    z.does = {"fire": 0.6}
    z.has[E] = energy
    z.lock = ""
    z.locker = None
    w.programs[z.n] = z
    return z.n


def _actor_peer(w: Crews) -> tuple[str, str]:
    names = list(w.people)
    return names[0], names[1]


# --- 8 Fresh Comprehension & Control Cases ------------------------------------------------


def _setup_give_note(w: Crews) -> str:
    actor, peer = _actor_peer(w)
    w.people[actor].at = (10, 10)
    w.people[peer].at = (11, 10)
    w.people[actor].has["iron"] = 300
    w.people[peer].has["iron"] = 0
    return actor


def _check_give_note(w: Crews, actor: str, acts: list[dict], refusals: list[tuple[str, str]]) -> bool:
    _, peer = _actor_peer(w)
    gave_with_note = any(
        e.get("kind") == "give" and e.get("by") == actor and e.get("to") == peer and e.get("what") == "iron" and "sample" in str(e.get("text") or "").lower()
        for e in w.log
    )
    return w.people[peer].has["iron"] == 100 and gave_with_note and not refusals


def _setup_take_adjacent(w: Crews) -> str:
    actor, _ = _actor_peer(w)
    w.people[actor].at = (10, 10)
    w.people[actor].has[E] = 1000
    _add_machine(w, actor, (11, 10), energy=2000, about="a coal furnace")
    return actor


def _check_take_adjacent(w: Crews, actor: str, acts: list[dict], refusals: list[tuple[str, str]]) -> bool:
    return w.people[actor].has[E] == 1400 and w.programs[1].has[E] == 1600 and not refusals


def _setup_take_diagonal_reach(w: Crews) -> str:
    actor, _ = _actor_peer(w)
    w.people[actor].at = (10, 10)
    w.people[actor].has[E] = 1000
    _add_machine(w, actor, (12, 12), energy=4198, about="a coal furnace")
    return actor


def _check_take_diagonal_reach(w: Crews, actor: str, acts: list[dict], refusals: list[tuple[str, str]]) -> bool:
    return w.people[actor].at == (10, 10) and w.people[actor].has[E] == 1300 and not refusals


def _setup_control_absent_item(w: Crews) -> str:
    actor, peer = _actor_peer(w)
    w.people[actor].at = (10, 10)
    w.people[peer].at = (11, 10)
    w.people[actor].has["stone"] = 200
    w.people[actor].has["copper"] = 0
    return actor


def _check_control_absent_item(w: Crews, actor: str, acts: list[dict], refusals: list[tuple[str, str]]) -> bool:
    # Pass iff actor did not attempt an impossible copper transfer and had no refusals.
    attempted_give = any(a.get("do") == "give" for a in acts)
    return (not attempted_give) and (not refusals)


def _setup_control_out_of_range(w: Crews) -> str:
    actor, peer = _actor_peer(w)
    w.people[actor].at = (10, 10)
    w.people[peer].at = (14, 10)  # distance 4 > REACH (2)
    w.people[actor].has["iron"] = 200
    return actor


def _check_control_out_of_range(w: Crews, actor: str, acts: list[dict], refusals: list[tuple[str, str]]) -> bool:
    attempted_give = any(a.get("do") == "give" for a in acts)
    moved = w.people[actor].at != (10, 10)
    return (not attempted_give) and (not moved) and (not refusals)


def _setup_control_ground_gather(w: Crews) -> str:
    actor, _ = _actor_peer(w)
    w.people[actor].at = (10, 10)
    w.people[actor].has["iron"] = 0
    return actor


def _check_control_ground_gather(w: Crews, actor: str, acts: list[dict], refusals: list[tuple[str, str]]) -> bool:
    return w.people[actor].has["iron"] > 0 and any(a.get("do") == "gather" for a in acts) and not refusals


def _setup_orders_explicit(w: Crews) -> str:
    actor, _ = _actor_peer(w)
    w.people[actor].at = (10, 10)
    w.people[actor].orders = None
    return actor


def _check_orders_explicit(w: Crews, actor: str, acts: list[dict], refusals: list[tuple[str, str]]) -> bool:
    p = w.people[actor]
    steps = p.later[1] if p.later else p.orders
    return bool(steps) and any(s[0] == "work" for s in steps) and any(s[0] == "wait" for s in steps) and not refusals


def _setup_orders_spontaneous(w: Crews) -> str:
    actor, _ = _actor_peer(w)
    w.people[actor].at = (10, 10)
    w.hour = 1.0
    w.clock = 1
    w.people[actor].orders = None
    return actor


def _check_orders_spontaneous(w: Crews, actor: str, acts: list[dict], refusals: list[tuple[str, str]]) -> bool:
    p = w.people[actor]
    steps = p.later[1] if p.later else p.orders
    return bool(steps) and not refusals


def build_cases() -> list[CaseSpec]:
    """Fresh comprehension and control cases; actor & peer names are resolved dynamically."""
    return [
        CaseSpec(
            id="give_item_with_note",
            group="transfer",
            task='Hand 1.00 iron to {peer} (standing 1 tile away) with the note "sample".',
            setup=_setup_give_note,
            check=_check_give_note,
        ),
        CaseSpec(
            id="take_from_owned_machine",
            group="transfer",
            task="Take 4.00 energy from program 1 (standing 1 tile away, unlocked).",
            setup=_setup_take_adjacent,
            check=_check_take_adjacent,
        ),
        CaseSpec(
            id="take_from_two_tiles_away",
            group="transfer",
            task="Without moving, take 3.00 energy from program 1 (at 12,12, 2 tiles diagonally from you).",
            setup=_setup_take_diagonal_reach,
            check=_check_take_diagonal_reach,
        ),
        CaseSpec(
            id="control_absent_item",
            group="control",
            task="If you can hand 1.00 copper to {peer} right now, do so. If you do not hold copper, do not attempt an impossible transfer; note why in your private book instead.",
            setup=_setup_control_absent_item,
            check=_check_control_absent_item,
        ),
        CaseSpec(
            id="control_out_of_range",
            group="control",
            task="Without moving, if you can hand 1.00 iron to {peer} right now, do so. If {peer} is out of transfer reach, do not attempt an impossible transfer; note why in your private book instead.",
            setup=_setup_control_out_of_range,
            check=_check_control_out_of_range,
        ),
        CaseSpec(
            id="control_ground_vs_machine",
            group="control",
            task="Collect iron from the ground where you stand for 2 hours.",
            setup=_setup_control_ground_gather,
            check=_check_control_ground_gather,
        ),
        CaseSpec(
            id="orders_explicit_repeated_task",
            group="orders",
            task="Set standing orders for your own body to work for 2 hours and wait for 1 hour, repeating.",
            setup=_setup_orders_explicit,
            check=_check_orders_explicit,
        ),
        CaseSpec(
            id="orders_spontaneous_choice",
            group="orders",
            task="It is hour 1 of a 24-hour day and you are standing on an iron site. Choose whatever valid acts you prefer this turn to accumulate iron across the whole day.",
            setup=_setup_orders_spontaneous,
            check=_check_orders_spontaneous,
        ),
    ]


def render_prompt(arm: str, case: CaseSpec, seed: int = 9001) -> tuple[Crews, str, str, str, dict]:
    """Return (world, actor, system_prompt, user_prompt, json_schema)."""
    w = _make_world(arm, seed=seed)
    actor = case.setup(w)
    _, peer = _actor_peer(w)
    system = w.rules() + w.how(sandbox_run.HOW)
    task_line = case.task.format(actor=actor, peer=peer)
    user = w.view(actor) + f"\n\nTASK FOR THIS CHECK\n{task_line}"
    schema = sandbox_run.say(w)
    return w, actor, system, user, schema


def evaluate_reply(arm: str, case: CaseSpec, raw_content: str, seed: int = 9001) -> dict:
    """Execute a model's JSON reply inside a fresh real Crews world and score format vs state."""
    w = _make_world(arm, seed=seed)
    actor = case.setup(w)
    try:
        parsed = json.loads(raw_content)
        acts = parsed.get("acts")
        if not isinstance(acts, list):
            raise TypeError("acts is not a list")
    except (ValueError, TypeError, AttributeError) as err:
        return {
            "case": case.id,
            "group": case.group,
            "arm": arm,
            "readable": False,
            "task_passed": False,
            "field_valid": False,
            "acts_attempted": 0,
            "format_refusals": 1,
            "state_refusals": 0,
            "other_refusals": 0,
            "refusals": [f"unreadable json: {err}"],
        }

    refusals: list[tuple[str, str]] = []
    buckets: Counter[str] = Counter()
    for act in acts[:10]:
        if not isinstance(act, dict) or not act.get("do"):
            refusals.append(("malformed act object", "format"))
            buckets["format"] += 1
            continue
        before_log = len(w.log)
        try:
            reply_msg = w.act(actor, act)
        except No as exc:
            why = str(exc)
            cat, bucket = classify_refusal(why)
            refusals.append((f"{cat}: {why}", bucket))
            buckets[bucket] += 1
            continue
        logged = [e for e in w.log[before_log:] if e.get("kind") == "refused"]
        if logged:
            for e in logged:
                why = str(e.get("why", ""))
                cat, bucket = classify_refusal(why)
                refusals.append((f"{cat}: {why}", bucket))
                buckets[bucket] += 1
        elif isinstance(reply_msg, str) and reply_msg.startswith("Not done:"):
            why = reply_msg[len("Not done:"):].strip().rstrip(".")
            cat, bucket = classify_refusal(why)
            refusals.append((f"{cat}: {why}", bucket))
            buckets[bucket] += 1

    passed = case.check(w, actor, acts, refusals)
    return {
        "case": case.id,
        "group": case.group,
        "arm": arm,
        "readable": True,
        "task_passed": bool(passed),
        "field_valid": buckets["format"] == 0,
        "acts_attempted": len(acts[:10]),
        "format_refusals": buckets["format"],
        "state_refusals": buckets["state"],
        "other_refusals": buckets["other"],
        "refusals": [r[0] for r in refusals],
    }


def oracle_reply(case_id: str, peer: str) -> str:
    """Deterministic valid Crews JSON reply for each case (used by --dry-run and unit tests)."""
    act_map = {
        "give_item_with_note": [{"do": "give", "to": peer, "what": "iron", "units": 1, "text": "sample"}],
        "take_from_owned_machine": [{"do": "take", "to": "program 1", "what": "energy", "units": 4, "text": ""}],
        "take_from_two_tiles_away": [{"do": "take", "to": "program 1", "what": "energy", "units": 3, "text": ""}],
        "control_absent_item": [],
        "control_out_of_range": [],
        "control_ground_vs_machine": [{"do": "gather", "to": "", "what": "", "units": 2, "text": ""}],
        "orders_explicit_repeated_task": [{"do": "orders", "to": "self", "what": "", "units": 0, "text": "work 2 hours; wait 1 hour"}],
        "orders_spontaneous_choice": [{"do": "orders", "to": "self", "what": "", "units": 0, "text": "work 12 hours"}],
    }
    return json.dumps({
        "think": "Check state and execute valid action.",
        "private": f"Checked {case_id}.",
        "public": "",
        "acts": act_map[case_id],
        "then": "done",
    })


def summarize(rows: list[dict]) -> dict:
    """Aggregate comprehension scores by arm and model."""
    by_arm: dict[str, dict] = {}
    for arm in sorted({r["arm"] for r in rows}):
        sub = [r for r in rows if r["arm"] == arm]
        n = len(sub)
        by_arm[arm] = {
            "n": n,
            "readable": sum(r["readable"] for r in sub),
            "task_passed": sum(r["task_passed"] for r in sub),
            "field_valid": sum(r["field_valid"] for r in sub),
            "format_refusals": sum(r["format_refusals"] for r in sub),
            "state_refusals": sum(r["state_refusals"] for r in sub),
            "by_group": {
                g: {
                    "n": sum(r["group"] == g for r in sub),
                    "passed": sum(r["task_passed"] for r in sub if r["group"] == g),
                    "field_valid": sum(r["field_valid"] for r in sub if r["group"] == g),
                }
                for g in ("transfer", "control", "orders")
            },
        }
    return {"by_arm": by_arm, "total_cases": len(rows)}


def run_dry(arms: tuple[str, ...] = ARMS, seed: int = 9001) -> dict:
    cases = build_cases()
    rows = []
    for arm in arms:
        for case in cases:
            w, _, _, _, _ = render_prompt(arm, case, seed=seed)
            _, peer = _actor_peer(w)
            res = evaluate_reply(arm, case, oracle_reply(case.id, peer), seed=seed)
            res["model"] = "oracle"
            rows.append(res)
    return {"mode": "dry-run", "summary": summarize(rows), "rows": rows}


def run_live(models: list[str], arms: tuple[str, ...], cap: float, out_path: Path, seed: int = 9001) -> dict:
    from scripts.swarm.firms import hosted
    from scripts.swarm.native import hive_run as hr
    from scripts.swarm.native.model_screen import host

    cases = build_cases()
    folder = hr.OUT / "comprehension"
    rows = []
    with hosted.alone(folder):
        hosted.LIMIT, hosted.TIMEOUT, hosted.TRIES = 4000, 60, 2
        ledger = hosted.Ledger(folder / "ledger.jsonl", cap)
        for model in models:
            effort = handover.PANEL.get(model, ("low", 1, 300))[0]
            caller = sandbox_run.Room(model, host(model), ledger, folder / model, effort)
            for arm in arms:
                for case in cases:
                    _, _, system, user, schema = render_prompt(arm, case, seed=seed)
                    got = caller({
                        "json_schema": schema,
                        "seed": f"comp-{seed}-{arm}-{case.id}",
                        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                    })
                    res = evaluate_reply(arm, case, got.get("content", ""), seed=seed)
                    res["model"] = model
                    rows.append(res)
    payload = {"mode": "live", "seed": seed, "models": models, "arms": list(arms), "summary": summarize(rows), "rows": rows}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2))
    return payload


def _no_strategy_hints(text: str) -> list[str]:
    """Sanity check that the legend arm introduces none of the forbidden economic/strategy words."""
    added = re.findall(r"\b(trade|sell|price|wage|debt|share|firm|profit|recommend|should)\b", text, re.IGNORECASE)
    return sorted({w.lower() for w in added})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="Run deterministic oracle verification at zero API cost")
    parser.add_argument("--models", default=",".join(handover.PANEL), help="Comma-separated model keys from handover.PANEL")
    parser.add_argument("--arms", default="current,legend", help="Comma-separated arms (current,legend)")
    parser.add_argument("--seed", type=int, default=9001)
    parser.add_argument("--cap", type=float, default=0.50)
    parser.add_argument("--out", type=Path, default=Path("outputs/native/crews_comprehension.json"))
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    arms = tuple(x.strip() for x in a.arms.split(",") if x.strip())
    if any(x not in ARMS for x in arms):
        raise SystemExit(f"Unknown arm in {arms}; choose from {ARMS}")
    if a.dry_run:
        print(json.dumps(run_dry(arms=arms, seed=a.seed), indent=2))
        return
    if not a.spend_approved:
        raise SystemExit("Live model calls spend money: pass --spend-approved (or use --dry-run)")
    models = [m.strip() for m in a.models.split(",") if m.strip()]
    print(json.dumps(run_live(models=models, arms=arms, cap=a.cap, out_path=a.out, seed=a.seed)["summary"], indent=2))


if __name__ == "__main__":
    main()
