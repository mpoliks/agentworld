"""Audit recipient timing in public Crews records. No world execution or log mutation."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from scripts.swarm.native import institutions_v2 as v2


def classify(log):
    """Classify direct recipient exposure in event order, separating daily order totals."""
    moves = defaultdict(list)
    flags = {}
    for i, e in enumerate(log):
        key = e["day"], e.get("to") if e["kind"] == "give" else e.get("on")
        if e["kind"] == "move":
            moves[e["day"], e["by"]].append((e["hour"], e["till"]))
        elif e["kind"] in {"give", "blow"} and moves.get(key):
            spans = moves[key]
            t = e["hour"]
            if e.get("by_orders"):
                # The tally is appended at night. Only the first and last tick are known.
                if any(t < b and e["till"] - 1 >= a for a, b in spans):
                    flags[i] = "order_overlap"
            elif any(a < t < b for a, b in spans):
                flags[i] = "walking"
            elif any(t in (a, b) for a, b in spans):
                flags[i] = "boundary"
            elif t < spans[-1][0]:
                flags[i] = "queued"
    return flags


def audit(game):
    log = game["log"]
    flags = classify(log)
    gives = v2.History(game).gives
    matched = v2.swaps(gives)
    rows = {}
    categories = set()
    for level in ("original", "walking", "boundary", "queued", "order_overlap"):
        categories.add(level)
        omit = {i for i, flag in flags.items() if flag in categories and log[i]["kind"] == "give"}
        retained = [(a, b) for a, b in matched if not {a["event"], b["event"]} & omit]
        reduced = dict(game, log=[e for i, e in enumerate(log) if i not in omit])
        score = v2.score(reduced, audit_limit=1000)
        f = score["firms"]
        rows[level] = dict(
            omitted=len(omit), original_swaps_retained=len(retained), rematched=f["total_swaps"],
            recurring=f["recurring_supplier_pairs_count"], hubs=f["enterprise_hubs_count"],
            hubs_using_inputs=f["enterprise_hubs_that_built_in_what_they_bought"],
            split=[x["machine"] for x in f["partner_split_machines"]],
            funded=[x["machine"] for x in f["co_funded_machines"]],
            debt_pairs=score["credit"]["debt_pairs_total"],
        )
    return dict(seed=game["seed"], days=game["days"], gives=len(gives),
                flags=dict(Counter(log[i]["kind"] + "_" + flag for i, flag in flags.items())), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    for path in parser.parse_args().files:
        print(path.name, json.dumps(audit(json.loads(path.read_text()))))
