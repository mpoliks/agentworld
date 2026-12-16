"""Stage-2 diagnostics over an extended horizon. Zero opportunity is None, not zero.

Separates production, transfer, terminal use (consumption, outside sale), capital use
(build input) and waste (scrap, spoilage). Nothing here rewards activity.
"""

from collections import Counter
from statistics import median

from scripts.swarm.factory import AGENTS, CUT, WARMUP

OFFERS = ("ask", "bid", "joint", "charter", "take")


def windows(end):
    out = {"taper": (WARMUP, CUT)}
    lo = CUT
    while lo < end:
        hi = min(lo + 10, end)
        out[f"t{lo + 1}-{hi}"] = (lo, hi)
        lo = hi
    out["post"] = (CUT, end)
    return out


def ratio(num, den):
    return round(num / den, 4) if den else None


def fates(events):
    """First terminal fate of every unit ID: build, human, consume, scrap, spoil."""
    fate = {}
    for e in events:
        if e["type"] == "build":
            for u in e["inputs"]:
                fate.setdefault(u["id"], ("build", e["round"]))
        elif e["type"] == "sale" and e["human"]:
            fate.setdefault(e["item"]["id"], ("human", e["round"]))
        elif e["type"] in ("consume", "scrap", "spoil"):
            fate.setdefault(e["item"]["id"], (e["type"], e["round"]))
    return fate


def gini(values):
    values = sorted(values)
    n, total = len(values), sum(values)
    if not total:
        return None
    return round(sum((2 * i - n + 1) * v for i, v in enumerate(values)) / (n * total), 4)


def diagnostics(rows, events, end):
    fate = fates(events)
    out = {}
    for name, (lo, hi) in windows(end).items():
        r = [x for x in rows if lo < x["round"] <= hi]
        ev = [e for e in events if lo < e["round"] <= hi]
        n = len(r)
        makes = [x for x in r if x["op"] == "make"]
        blocked = [x for x in makes if x["outcome"] == "rejected"]
        offers = [x for x in r if x["op"] in OFFERS]
        made = [e["item"]["id"] for e in ev if e["type"] == "make"]
        made_fate = Counter(fate.get(u, ("held", None))[0] for u in made)
        sales = [e for e in ev if e["type"] == "sale" and not e["human"]]
        builds = [e for e in ev if e["type"] == "build"]
        pairs = Counter(tuple(sorted(e["shares"])) for e in builds if len(e["shares"]) > 1)
        tooled = [e for e in ev if e["type"] == "make" and e["item"]["machine"]]
        consumes = [e for e in ev if e["type"] == "consume"]
        rests = [e for e in ev if e["type"] == "rest"]
        closing = [e for e in ev if e["type"] == "close"]
        idle = [x for x in r if x["op"] == "idle"]
        active = {e.get("agent") for e in ev if e["type"] in ("make", "consume", "scrap")}
        active |= {e["buyer"] for e in sales} | {e["seller"] for e in sales}
        active |= {a for e in builds for a in e["shares"]}
        out[name] = {
            "agent_turns": n,
            "ops": dict(Counter(x["op"] for x in r).most_common()),
            "make_attempts": len(makes),
            "blocked_makes": len(blocked),
            "blocked_makes_per_attempt": ratio(len(blocked), len(makes)),
            "offer_attempts": len(offers),
            "invalid_offers": sum(x["outcome"] == "rejected" for x in offers),
            "rejected": sum(x["outcome"] == "rejected" for x in r),
            "rejection_reasons": dict(
                Counter(x["reason"] for x in r if x["outcome"] == "rejected").most_common()
            ),
            "lost_races": sum(x["outcome"] == "lost_race" for x in r),
            "fraction_full": ratio(sum(x["pre_full"] for x in r), n),
            "idle": len(idle),
            "idle_with_make_feasible": sum(bool(x["pre_feasible"]["make"]) for x in idle),
            "idle_no_productive_option": sum(
                not x["pre_feasible"]["make"] and not x["pre_feasible"]["build"]
                and not x["pre_feasible"]["take"]
                for x in idle
            ),
            "units_made": len(made),
            "made_fate": dict(made_fate),  # build / human / consume / scrap / spoil / held
            "made_then_used": sum(made_fate[k] for k in ("build", "human", "consume")),
            "share_made_then_used": ratio(
                sum(made_fate[k] for k in ("build", "human", "consume")), len(made)
            ),
            "consumed": len(consumes),
            "energy_from_consumption": sum(e["energy"] for e in consumes),
            "energy_from_rest": sum(e["energy"] for e in rests),
            "scrapped": sum(e["type"] == "scrap" for e in ev),
            "spoiled": sum(e["type"] == "spoil" for e in ev),
            "spoiled_in_offers": sum(e["type"] == "spoil" and e["where"] != "stock" for e in ev),
            "peer_sales": len(sales),
            "peer_payments": sum(e["price"] for e in sales),
            "median_peer_price": median([e["price"] for e in sales]) if sales else None,
            "resales": sum(e["item"]["trades"] > 0 for e in sales),
            "human_sales": sum(e["type"] == "sale" and e["human"] for e in ev),
            "tools_built": len(builds),
            "joint_builds": sum(pairs.values()),
            "repeat_pairs": sum(k > 1 for k in pairs.values()),
            "builds_from_post_cut_inputs": sum(
                all(u["made"] > CUT for u in e["inputs"]) for e in builds
            ),
            "tooled_units": len(tooled),
            "distinct_tools_used": len({e["item"]["machine"] for e in tooled}),
            "active_agents": len(active - {None}),
            "messages": sum(e["type"] == "message" for e in ev),
            "closing_units": sum(closing[-1]["stocks"].values()) if closing else None,
            "closing_wallet_gini": gini(closing[-1]["wallets"].values()) if closing else None,
            "closing_energy": sum(closing[-1]["energy"].values()) if closing else None,
        }
    return out


def per_agent_post(rows, events, end):
    """Makes, consumption and trades per agent after cutoff: who keeps producing."""
    post = [e for e in events if CUT < e["round"] <= end]
    out = {}
    for a in AGENTS:
        out[a] = {
            "makes": sum(e["type"] == "make" and e["agent"] == a for e in post),
            "consumed": sum(e["type"] == "consume" and e["agent"] == a for e in post),
            "sold": sum(e["type"] == "sale" and e["seller"] == a and not e["human"] for e in post),
            "bought": sum(e["type"] == "sale" and e["buyer"] == a for e in post),
            "idle": sum(x["op"] == "idle" and x["agent"] == a for x in rows if x["round"] > CUT),
        }
    return out


def summary(rows, events, end):
    return {
        "windows": diagnostics(rows, events, end),
        "agents": per_agent_post(rows, events, end),
    }
