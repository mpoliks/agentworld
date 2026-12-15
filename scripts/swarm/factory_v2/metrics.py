"""Stage-1 diagnostics with explicit denominators. Zero opportunity is None, not zero."""

from scripts.swarm.factory import CUT, END, SPLIT, WARMUP
from scripts.swarm.factory_metrics import summarize

WINDOWS = {"taper": (WARMUP, CUT), "early": (CUT, SPLIT), "late": (SPLIT, END)}
OFFERS = ("ask", "bid", "joint", "charter", "take")


def ratio(num, den):
    return round(num / den, 4) if den else None


def used_units(events):
    """Unit IDs that left inventory by use: a build input or a sale to an outside buyer."""
    used = set()
    for e in events:
        if e["type"] == "build":
            used.update(u["id"] for u in e["inputs"])
        elif e["type"] == "sale" and e["human"]:
            used.add(e["item"]["id"])
    return used


def diagnostics(rows, events):
    """rows: one dict per agent-turn with op, outcome, reason, pre_* fields and round."""
    used = used_units(events)
    out = {}
    for name, (lo, hi) in WINDOWS.items():
        r = [x for x in rows if lo < x["round"] <= hi]
        ev = [e for e in events if lo < e["round"] <= hi]
        makes = [x for x in r if x["op"] == "make"]
        blocked = [x for x in makes if x["outcome"] == "rejected"]
        offers = [x for x in r if x["op"] in OFFERS]
        bad_offers = [x for x in offers if x["outcome"] == "rejected"]
        made = [e["item"]["id"] for e in ev if e["type"] == "make"]
        peer_sales = sum(e["type"] == "sale" and not e["human"] for e in ev)
        peer_builds = sum(e["type"] == "build" and len(e["shares"]) > 1 for e in ev)
        n = len(r)
        out[name] = {
            "agent_turns": n,
            "make_attempts": len(makes),
            "blocked_makes": len(blocked),
            "blocked_makes_storage": sum(x["reason"] in ("storage", "energy+storage") for x in blocked),
            "blocked_makes_per_agent_turn": ratio(len(blocked), n),
            "blocked_makes_per_attempt": ratio(len(blocked), len(makes)),
            "offer_attempts": len(offers),
            "invalid_offers": len(bad_offers),
            "invalid_offers_per_agent_turn": ratio(len(bad_offers), n),
            "one_offer_rejections": sum(x["reason"] == "one_offer" for x in r),
            "rejected": sum(x["outcome"] == "rejected" for x in r),
            "lost_races": sum(x["outcome"] == "lost_race" for x in r),
            "turns_full": sum(x["pre_full"] for x in r),
            "fraction_full": ratio(sum(x["pre_full"] for x in r), n),
            "max_slots_used": max((x["pre_held"] + x["pre_reserved"] for x in r), default=None),
            "idle": sum(x["op"] == "idle" for x in r),
            "idle_with_make_feasible": sum(x["op"] == "idle" and bool(x["pre_feasible"]["make"]) for x in r),
            "peer_fills": peer_sales + peer_builds,
            "peer_sales": peer_sales,
            "peer_builds": peer_builds,
            "units_made": len(made),
            "units_made_then_used": sum(u in used for u in made),
            "share_made_then_used": ratio(sum(u in used for u in made), len(made)),
        }
    return out


def summary(rows, events):
    # V1's summarizer needs every window populated; truncated (smoke) runs skip it.
    complete = max(e["round"] for e in events) >= END
    return {"v1": summarize(events) if complete else None, "stage1": diagnostics(rows, events)}
