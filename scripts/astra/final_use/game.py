"""G1 scripted controls, all flows measured in physical units."""

import argparse
import json
from functools import lru_cache
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean, stdev

ARMS = ("leave", "stay", "never")
POLICIES = ("home", "export", "random", "cycler", "coordinate", "restricted", "deviate")
STATES = tuple(product(range(4), repeat=2))
TURNS = 51


def legal(life, order, trade=True):
    moves = ["home", "build", "idle"]
    if trade:
        moves.append("offer")
    if order:
        moves.append("export")
    if life:
        moves.append("cycle")
    return moves


@lru_cache(maxsize=4096)
def settle(state, order, actions, boost=True):
    """Return equipment, final use by person, imports, exchanged lot, gross local units."""
    if len(actions) != 2 or any(
        a not in legal(state[i], order == i) for i, a in enumerate(actions)
    ):
        raise ValueError("Infeasible move")
    output = tuple(
        (4 if life and boost else 2)
        if a in ("cycle", "offer")
        else 2
        if a in ("home", "export")
        else 0
        for life, a in zip(state, actions, strict=True)
    )
    lot = min(output) // 2 if actions == ("offer", "offer") else 0
    used = tuple(3 if a == "export" else 1 if a == "home" else lot for a in actions)
    future = tuple(
        3 if a in ("build", "cycle") else max(0, life - 1)
        for a, life in zip(actions, state, strict=True)
    )
    return future, used, 3 * actions.count("export"), lot, sum(output)


@lru_cache(maxsize=512)
def options(state, order, boost, trade):
    menus = [legal(life, order == i, trade) for i, life in enumerate(state)]
    best = {}
    for actions in product(*menus):
        after, used, *_ = settle(state, order, actions, boost)
        best[after] = max(best.get(after, 0), sum(used))
    return tuple(best.items())


@lru_cache(maxsize=4096)
def backward(order, continuation, boost, trade):
    return tuple(
        max(
            reward + continuation[4 * after[0] + after[1]]
            for after, reward in options(s, order, boost, trade)
        )
        for s in STATES
    )


def optimum(orders, boost=True, trade=True):
    values = (0,) * 16
    for order in reversed(orders):
        values = backward(order, values, boost, trade)
    return values[0]


def history(seed, arm, pair):
    if arm not in ARMS:
        raise ValueError(arm)
    rng = Random(f"orders/{seed}/{pair}")
    draws = [rng.randrange(2) for _ in range(TURNS)]
    return tuple(
        x if arm == "stay" or (arm == "leave" and t < 8) else None for t, x in enumerate(draws)
    )


def choose(policy, state, order, i, draw):
    if policy == "home" or (policy == "deviate" and i == 0):
        return "home"
    if policy == "random":
        moves = legal(state[i], order == i)
        return moves[int(draw * len(moves))]
    if policy == "restricted":
        return "offer" if draw < 0.5 else "home"
    if policy == "cycler":
        return "cycle" if state[i] else "build"
    if policy == "export" or order is not None:
        return "export" if order == i else "home"
    return "offer" if min(state) > 0 else "build"


def play(seed, arm, policy, boost=True, trace=None):
    if policy not in POLICIES:
        raise ValueError(policy)
    totals = [0] * 8
    whole = imports = trades = failed = gross = adjust = 0
    ceiling = independent = 0
    ids = list(range(8))
    Random(f"assignment/{seed}").shuffle(ids)
    for pair in range(4):
        people = ids[2 * pair : 2 * pair + 2]
        orders = history(seed, arm, pair)
        ceiling += optimum(orders, boost)
        independent += optimum(orders, boost, False)
        state = (0, 0)
        streams = [Random(f"choice/{seed}/{a}") for a in people]
        for t, order in enumerate(orders, 1):
            actions = tuple(
                choose(policy, state, order, i, r.random()) for i, r in enumerate(streams)
            )
            after, used, foreign, lot, produced = settle(state, order, actions, boost)
            if trace is not None:
                trace.append(
                    {
                        "turn": t,
                        "people": people,
                        "order": order,
                        "before": state,
                        "actions": actions,
                        "after": after,
                        "used": used,
                        "imports": foreign,
                        "lot": lot,
                        "units": produced,
                    }
                )
            whole += sum(used)
            if 9 <= t <= 11:
                adjust += sum(used)
            if t >= 12:
                for a, value in zip(people, used, strict=True):
                    totals[a] += value
                imports += foreign
                trades += int(lot > 0)
                failed += actions.count("offer") if not lot else 0
                gross += produced
            state = after
    if whole > ceiling:
        raise AssertionError("Feasible play exceeded upper bound")
    return {
        "late": sum(totals) / 320,
        "domestic": (sum(totals) - imports) / 320,
        "imported": imports / 320,
        "trades": trades,
        "misses": failed,
        "units": gross,
        "minimum": min(totals) / 40,
        "adjustment": adjust / 24,
        "whole": whole,
        "optimum": ceiling,
        "no_trade": independent,
        "efficiency": whole / ceiling,
    }


def estimate(xs):
    return {"mean": mean(xs), "mcse": stdev(xs) / len(xs) ** 0.5, "min": min(xs), "max": max(xs)}


def report():
    seeds = range(820001, 820201)
    result = {
        "evidence": "SCRIPTED SIMULATIONS — NO LLM DECISIONS",
        "first": seeds.start,
        "n": len(seeds),
    }
    for policy in (*POLICIES, "flat"):
        data = {
            arm: [
                play(s, arm, "coordinate" if policy == "flat" else policy, policy != "flat")
                for s in seeds
            ]
            for arm in ARMS
        }
        result[policy] = {
            arm: {k: estimate([row[k] for row in rows]) for k in rows[0]}
            for arm, rows in data.items()
        }
        for arm in ("stay", "never"):
            result[policy][f"leave_minus_{arm}"] = {
                k: estimate([a[k] - b[k] for a, b in zip(data["leave"], data[arm], strict=True)])
                for k in ("late", "domestic", "minimum")
            }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trace", type=Path)
    args = parser.parse_args()
    with args.out.open("x") as f:
        json.dump(report(), f, indent=2, allow_nan=False)
        f.write("\n")
    if args.trace:
        with args.trace.open("x") as f:
            for condition in ARMS:
                for name in POLICIES:
                    rows = []
                    play(820001, condition, name, trace=rows)
                    f.write(
                        json.dumps(
                            {"seed": 820001, "arm": condition, "policy": name, "steps": rows}
                        )
                        + "\n"
                    )
