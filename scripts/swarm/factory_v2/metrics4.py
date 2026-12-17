"""Renewal screen for Factory V2 stage 4. Use is not activity.

An item counts as renewed in a window only when it is made and consumed for
positive energy inside that window. Consumption of an earlier item is
carry-over. Own and peer split on who consumes the item, not who suggested
the action. Resale, spoilage, scrapping, and building score zero. A fresh
tool chain counts only when the consumed output was made by a machine whose
inputs were all made after outside demand ended.
"""

from scripts.swarm.factory import CUT

WINDOWS = {"t32-41": (31, 41), "t42-51": (41, 51)}


def _inside(round, bounds):
    lo, hi = bounds
    return lo < round <= hi


def renewal(events, windows=WINDOWS):
    made, builds, consumed = {}, {}, {}
    for event in events:
        if event["type"] == "make":
            made[event["item"]["id"]] = event
        elif event["type"] == "build":
            builds[event["machine"]] = event
        elif event["type"] == "consume" and event["energy"] > 0:
            consumed.setdefault(event["item"]["id"], event)
    out = {}
    for name, bounds in windows.items():
        own = peer = carry = tooled = 0
        for uid, use in consumed.items():
            if not _inside(use["round"], bounds):
                continue
            src = made.get(uid)
            if src is None:
                continue
            if _inside(src["round"], bounds):
                if use["agent"] == src["agent"]:
                    own += 1
                else:
                    peer += 1
                if _fresh_tool(src, made, builds):
                    tooled += 1
            elif src["round"] <= bounds[0]:
                carry += 1
        out[name] = {
            "renewed": own + peer,
            "renewed_own": own,
            "renewed_peer": peer,
            "carryover": carry,
            "tooled_fresh": tooled,
        }
    return out


def _fresh_tool(make, made, builds):
    build = builds.get(make["item"].get("machine"))
    if build is None:
        return False
    return all(inp["id"] in made and made[inp["id"]]["round"] > CUT for inp in build["inputs"])
