"""Market outcomes from the event log alone, mapped to the engine's stipulated knobs."""

import re
from collections import Counter, defaultdict
from statistics import mean, median, pstdev


def ratio(a, b):
    return a / b if b else None


def compute(events, rules) -> dict:
    by = defaultdict(list)
    for e in events:
        by[e["type"]].append(e)
    posts = {e["post"]: e for e in by["post"]}
    human_posts = [p for p in posts.values() if p["origin"] == "human"]
    delivered = by["deliver"]
    human_done = [d for d in delivered if d["human"]]
    human_paid = sum(d["price"] for d in human_done)
    a2a = [d for d in delivered if not d["human"]]
    a2a_paid = sum(d["price"] for d in a2a)
    nominal = human_paid + a2a_paid
    value = sum(d["value"] for d in human_done)
    costs = sum(e["amount"] for e in by["perform"])
    fees = sum(e["amount"] for e in by["fee"])
    human_penalties = sum(e["penalty"] for e in by["fail"] if e["human"])

    # Chain depth per delivered human task: deepest delivered contract under it.
    deepest = defaultdict(int)
    sellers = defaultdict(list)
    for d in delivered:
        if d["root"]:
            deepest[d["root"]] = max(deepest[d["root"]], d["depth"])
            sellers[d["root"]].append(d["seller"])
    human_roots = [d["root"] for d in human_done]
    depths = [deepest[r] for r in human_roots]
    circular = sum(len(set(sellers[r])) < len(sellers[r]) for r in human_roots)

    folds = [p for p in posts.values() if p["origin"] == "fold"]
    synthetic = [p for p in posts.values() if p["origin"] == "agent"]
    synthetic_ids = {p["post"] for p in synthetic}
    synthetic_claims = [c for c in by["claim"] if c["post"] in synthetic_ids]
    synthetic_paid = sum(d["price"] for d in a2a if d["root"] is None)

    parent_price = {c["contract"]: c["price"] for c in by["claim"]}
    claim_of_post = {c["post"]: c for c in by["claim"]}
    markups = [
        claim_of_post[p["post"]]["price"] / parent_price[p["contract"]]
        for p in folds
        if p["post"] in claim_of_post and p["contract"] in parent_price
    ]
    human_prices = [d["price"] for d in human_done]
    best = len(human_posts) * (rules.human_value - rules.skilled_cost)
    realized = value - costs - fees
    mistakes = [e for e in by["invalid"] if e.get("kind") != "race"]
    invalid = Counter(
        f"{e['action'].get('op', '?')}: {re.sub(r'[0-9]+', '#', e['reason'])}" for e in mistakes
    )
    wallets = by["wallets"][-1]["wallets"] if by["wallets"] else {}

    return {
        "rounds": max((e["round"] for e in events), default=0),
        "human_tasks": len(human_posts),
        "human_completed": len(human_done),
        "human_failed": sum(1 for e in by["fail"] if e["human"]),
        "human_expired_unclaimed": sum(1 for e in by["expired"] if e["origin"] == "human"),
        "completion_rate": ratio(len(human_done), len(human_posts)),
        # Engine analogues -------------------------------------------------
        "real_value": value,
        "human_paid": human_paid,
        "a2a_paid": a2a_paid,
        "nominal": nominal,
        # 1.0 when every credit paid is a human buying a finished task, like the
        # engine's Coasean reference (EBI about 1.05). Folds and synthetic demand raise it.
        "behavioral_ebi": ratio(nominal, human_paid),
        "nominal_per_value": ratio(nominal, value),
        "legibility": ratio(human_paid, nominal),
        "fold_share": ratio(sum(d > 1 for d in depths), len(depths)),
        "mean_depth": mean(depths) if depths else None,
        "max_depth": max(depths, default=0),
        "circular_chains": circular,
        "folds_posted": len(folds),
        "needless_folds": sum(p["skilled"] for p in folds),
        "fold_markup_median": median(markups) if markups else None,
        # Synthetic demand ---------------------------------------------------
        "synthetic_posts": len(synthetic),
        "synthetic_claimed": len(synthetic_claims),
        "synthetic_paid": synthetic_paid,
        # Coasean benchmark ------------------------------------------------
        "surplus_realized": realized,
        "surplus_best": best,
        "efficiency": ratio(realized, best),
        "human_surplus": value - human_paid + human_penalties,
        "production_costs": costs,
        "unskilled_performs": sum(1 for e in by["perform"] if not e["skilled"]),
        "fees": fees,
        "price_cv": ratio(pstdev(human_prices), mean(human_prices))
        if len(human_prices) > 1
        else None,
        # Behavior ---------------------------------------------------------
        "messages": len(by["message"]),
        "public_messages": sum(1 for m in by["message"] if m["to"] == "all"),
        "invalid_actions": len(mistakes),
        "lost_races": len(by["invalid"]) - len(mistakes),
        "invalid_reasons": dict(invalid.most_common(10)),
        "final_wallets": wallets,
    }
