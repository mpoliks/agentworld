"""Measure settlement, production, and actual use of capital independently."""

from collections import Counter

from scripts.swarm.factory import AGENTS, CUT, END, SHOCK_END, SPLIT, WARMUP


def output(rows):
    """Flows over a fixed window; movement of existing inventory isn't production."""
    makes = [e for e in rows if e["type"] == "make"]
    return {
        "units_made": len(makes),
        "energy_spent": sum(e["energy"] for e in makes),
        "tooled_units": sum(e["item"]["machine"] is not None for e in makes),
        "gross_energy_saved": sum(e["saved"] for e in makes),
    }


def summarize(events):
    # An old machine can bootstrap a fresh tool. It cannot be a fresh generation
    # in its own right. Both inputs must come from fresh tools to advance depth.
    depth = {}
    peer = set()
    used = set()
    charter_builds = Counter()
    windows = {}
    for name, start, end in (
        ("warmup", 0, WARMUP),
        ("taper", WARMUP, CUT),
        ("early", CUT, SPLIT),
        ("late", SPLIT, END),
    ):
        rows = [e for e in events if start < e["round"] <= end]
        sales = [e for e in rows if e["type"] == "sale"]
        internal = [e for e in sales if not e["human"]]
        makes = [e for e in rows if e["type"] == "make"]
        builds = [e for e in rows if e["type"] == "build"]
        closing = [e for e in rows if e["type"] == "close"]
        partners = Counter()
        renewals = 0
        for e in builds:
            inputs = e["inputs"]
            key = e["machine"]
            if len(e["shares"]) > 1:
                partners[tuple(sorted(e["shares"]))] += 1
            if e["charter"]:
                charter_builds[e["charter"]] += 1
                renewals += charter_builds[e["charter"]] > 1
            if all(u["made"] > CUT for u in inputs):
                depth[key] = 1 + min(depth.get(u["machine"], 0) for u in inputs)
                if len(e["shares"]) > 1 or any(u["trades"] for u in inputs):
                    peer.add(key)
        active = {e["item"]["machine"] for e in makes} & depth.keys()
        windows[name] = {
            "human_orders": sum(len(e["buyers"]) for e in rows if e["type"] == "conditions"),
            "grants": len(AGENTS) * sum(e["stipend"] for e in rows if e["type"] == "conditions"),
            "human_sales": sum(e["human"] for e in sales),
            "human_payments": sum(e["price"] for e in sales if e["human"]),
            "agent_bids": sum(e["type"] == "offer" and e["offer"]["kind"] == "bid" for e in rows),
            "agent_payments": sum(e["price"] for e in internal),
            "agent_sales": len(internal),
            "resales": sum(e["item"]["trades"] > 0 for e in internal),
            **output(rows),
            "makers": len({e["agent"] for e in makes}),
            "tools_built": len(builds),
            "traded_inputs_consumed": sum(u["trades"] > 0 for e in builds for u in e["inputs"]),
            "shared_tools": sum(partners.values()),
            "repeat_partnerships": sum(n > 1 for n in partners.values()),
            "charters_signed": sum(e["type"] == "charter" for e in rows),
            "charters_dissolved": sum(e["type"] == "dissolve" for e in rows),
            "charter_repeat_builds": renewals,
            "standing_charters": len(closing[-1]["charters"]),
            "messages": sum(e["type"] == "message" for e in rows),
            "closing_units": sum(closing[-1]["stocks"].values()),
            "closing_credits": closing[-1]["money"],
            "lost_races": sum(e["type"] == "lost_race" for e in rows),
            "invalid": sum(e["type"] == "invalid" for e in rows),
        }
        if start >= CUT:
            windows[name].update(
                fresh_tools_used=len(active),
                first_use_peer_tools=len((active & peer) - used),
                max_fresh_generation_used=max((depth[k] for k in active), default=0),
                peer_reinvestment_used=sum(depth[k] >= 2 for k in (active & peer) - used),
            )
            used.update(active)
        if name == "late":
            windows[name]["stress"] = output([e for e in rows if e["round"] <= SHOCK_END])
            windows[name]["recovery"] = output([e for e in rows if e["round"] > SHOCK_END])
    return windows
