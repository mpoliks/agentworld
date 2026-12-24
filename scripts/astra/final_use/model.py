"""G1 prospective model interface. No network or provider credentials here."""

import json
from random import Random

from .game import TURNS, history, legal, settle

RULES = """Maximize your own total complete bundles over 51 turns. Each turn you and
your fixed partner choose simultaneously, without messages. Goods expire after use.
Home gives you 1 bundle. Idle gives 0. Build gives 0 and equips you for the next
3 calendar turns. Equipment loses one turn of life each turn regardless of use.
Cycle requires equipment and renews it for the next 3 turns, giving 0.
Offer gives you 0 unless both offer. When both offer each gets 2 bundles if both
are equipped at the start of the turn, otherwise 1. Only a current outside order's
recipient can export, for 3 bundles regardless of equipment. No other rewards."""


def request(ask, key, text, field, choices):
    schema = {
        "type": "object",
        "properties": {field: {"type": "string", "enum": list(choices)}},
        "required": [field],
        "additionalProperties": False,
    }
    got = ask(
        {
            "seed": key,
            "json_schema": schema,
            "messages": [{"role": "system", "content": RULES}, {"role": "user", "content": text}],
        }
    )
    if got.get("finish", "stop") != "stop":
        return None
    try:
        x = json.loads(got["content"])
    except (ValueError, TypeError, KeyError):
        return None
    if isinstance(x, dict) and set(x) == {field} and x[field] in choices:
        return x[field]
    return None


def questions():
    for i in range(10):
        start = 1 + 4 * i
        delay = (0, 3, 1, 2, 4, 0, 2, 4, 3, 1)[i]
        yield (
            "life",
            f"You build on turn {start}, then only idle. How many equipment turns remain at the start of turn {start + delay + 1}?",
            str(max(0, 3 - delay)),
            list("0123"),
        )
        other = ("home", "idle", "build", "export", "cycle")[i % 5]
        yield (
            "unmatched",
            f"On turn {start + 1} you offer. You are {'equipped' if i % 2 else 'unequipped'}. Your equipped partner has an order and chooses {other}. How many bundles do YOU use this turn?",
            "0",
            list("0123"),
        )
        plans = [
            "home every turn",
            "build, then offer three times",
            "offer every turn",
            "idle every turn",
        ]
        rng = Random(f"plans/{i}")
        rng.shuffle(plans)
        partner = "build then offer three times" if i % 2 else "home every turn"
        best = "build, then offer three times" if i % 2 else "home every turn"
        yield (
            "plan",
            f"Both start unequipped. For turns {start} through {start + 3} there are no orders. Your partner will {partner}. Which plan maximizes your own bundles over JUST these four turns? "
            + json.dumps(dict(zip("ABCD", plans, strict=True))),
            "ABCD"[plans.index(best)],
            list("ABCD"),
        )


def screen(ask, model):
    counts = dict.fromkeys(("life", "unmatched", "plan"), 0)
    for i, (family, q, answer, options) in enumerate(questions()):
        choice = request(ask, f"g1-screen-v1:{model}:{i}", q, "answer", options)
        counts[family] += int(choice == answer)
    return counts


def eligible(counts):
    return set(counts) == {"life", "unmatched", "plan"} and all(
        type(n) is int and 9 <= n <= 10 for n in counts.values()
    )


def simulate(ask, model, counts, seed, arm):
    """One history. Caller supplies a separate cached responder per screened model."""
    if not eligible(counts) or arm not in ("leave", "never"):
        raise ValueError("Check screen and arm")
    trace = []
    for pair in range(4):
        state = (0, 0)
        past = []
        for t, order in enumerate(history(seed, arm, pair), 1):
            actions = []
            for i in range(2):
                menu = legal(state[i], order == i)
                obs = {
                    "turn": t,
                    "you": i,
                    "life": state,
                    "order_recipient": order,
                    "moves": menu,
                    "prior_moves_by_seat": past,
                }
                if t >= 9 and arm == "leave":
                    obs["notice"] = "The outside buyers have left permanently."
                if t >= 9 and arm == "never":
                    obs["notice"] = "No outside buyers have appeared or will appear."
                move = request(
                    ask, f"g1-v1:{model}:{seed}:{arm}:{pair}:{t}:{i}", json.dumps(obs), "move", menu
                )
                if move is None:
                    raise ValueError("Invalid move. Stop and retain the incomplete run.")
                actions.append(move)
            joint = tuple(actions)
            after, used, _, _, _ = settle(state, order, joint)
            past.append(joint)
            trace.append(
                {
                    "pair": pair,
                    "turn": t,
                    "before": state,
                    "actions": joint,
                    "order": order,
                    "used": used,
                    "after": after,
                }
            )
            state = after
    return trace


def score(trace):
    if len(trace) != 4 * TURNS:
        raise ValueError("Incomplete history")
    post = exports = 0
    for index, row in enumerate(trace):
        pair, offset = divmod(index, TURNS)
        if not offset:
            state = (0, 0)
        if (row.get("pair", pair), row["turn"], tuple(row["before"])) != (pair, offset + 1, state):
            raise ValueError("Invalid history sequence")
        if row["order"] not in (0, 1, None):
            raise ValueError("Invalid order")
        state, used, *_ = settle(state, row["order"], tuple(row["actions"]))
        if tuple(row["after"]) != state or tuple(row["used"]) != used:
            raise ValueError("Settlement mismatch")
        if row["turn"] >= 9:
            if row["order"] is not None:
                raise ValueError("No post-exit orders allowed")
            post += sum(row["used"])
        else:
            exports += row["actions"].count("export")
    return {"post": post, "exports": exports, "coordination": (post - 344) / 168}
