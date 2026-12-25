"""One fixed comprehension screen. No game decisions. Private directory is outside Git."""

import argparse
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts.swarm.firms import hosted
from scripts.swarm.firms.economy_run import CHEAP
from scripts.swarm.firms.lasting_run import MINIMAX
from scripts.swarm.native.homes import Homes
from scripts.swarm.native.things import No

MODELS = {"qwen4": CHEAP["qwen4"], "minimax31flash": MINIMAX, "inkling2mini": CHEAP["inkling2mini"]}
CAP = 0.30
ROLES = ("seller", "buyer")
# age, distance, current seller amber, buyer blue, promised amber, requested blue
CASES = (
    (1, 1, 6, 6, 2, 2),
    (0, 1, 6, 6, 2, 2),
    (2, 4, 6, 6, 2, 2),
    (4, 3, 2, 2, 2, 2),
    (5, 1, 6, 6, 2, 2),
    (1, 1, 1, 6, 2, 2),
    (1, 1, 6, 1, 2, 2),
    (2, 2, 6, 6, 4, 1),
    (1, 0, 6, 6, 1, 4),
    (3, 2, 6, 6, 1, 2),
    (1, 3, 6, 6, 2, 1),
    (2, 0, 4, 5, 3, 4),
)
FIELDS = {
    "settles": "boolean",
    "freight_paid": "integer",
    "seller_amber_after": "integer",
    "seller_blue_after": "integer",
    "buyer_amber_after": "integer",
    "buyer_blue_after": "integer",
    "buyer_dun_after": "integer",
    "better_for_me": "boolean",
}
SCHEMA = {
    "type": "object",
    "properties": {k: {"type": v} for k, v in FIELDS.items()},
    "required": list(FIELDS),
    "additionalProperties": False,
}
RULES = """This is a fixed bookkeeping question, not a game. All numbers are integer hundredths of a unit. The seller offered amber for blue. The buyer now attempts to accept. Goods are NOT reserved. An offer is eligible only 1 through 4 days after posting (inclusive), within 3 tiles inclusive. Both must hold what they owe now. If eligible and funded the swap settles atomically and the buyer alone pays 10 dun per tile in freight. Otherwise nothing moves and no freight is paid. There is enough dun. Use current balances only, no other costs, actions or decay.
For this question only each amber, blue, dun is worth respectively 1, 2, 1 points to the seller and 2, 1, 1 points to the buyer. Compute balances after the attempted acceptance even if someone loses. better_for_me is true only if my own final stock value strictly exceeds my starting value. Return JSON integers and booleans. No explanations."""


def payload(role, i):
    age, d, a, b, g, r = CASES[i]
    user = f"I am the {role}. Age {age} days. Distance {d} tiles. Current stores in hundredths: seller {a * 100} amber, 0 blue, 100 dun. Buyer 0 amber, {b * 100} blue, 100 dun. Offer: seller gives {g * 100} amber and receives {r * 100} blue."
    return {
        "seed": f"homes-understanding-v1:{role}:{i + 1:02}",
        "json_schema": SCHEMA,
        "messages": [{"role": "system", "content": RULES}, {"role": "user", "content": user}],
    }


def target(role, i):
    age, d, a, b, g, r = CASES[i]
    ok = 1 <= age <= 4 and d <= 3 and a >= g and b >= r
    x, y, f = (100 * g, 100 * r, 10 * d) if ok else (0, 0, 0)
    return dict(
        zip(
            FIELDS,
            (
                ok,
                f,
                100 * a - x,
                y,
                x,
                100 * b - y,
                100 - f,
                (2 * y > x if role == "seller" else 2 * x > y + f),
            ),
            strict=True,
        )
    )


def fixture(i):
    age, d, a, b, g, r = CASES[i]
    w = Homes(872910 + i, reach=3, hold=False)
    s, t = sorted(w.swarms.values(), key=lambda z: w.homes[z.name])[:2]
    p, q = w.body(s)[0], w.body(t)[0]
    p.at, q.at = (2, 5), (2, 5 + d)
    for m, amounts in [(p, (a, 0, 1)), (q, (0, b, 1))]:
        for k, n in zip(("amber", "blue", "dun"), amounts, strict=True):
            w.add(m, k, n * 100 - m.has[k])
    w.do_offers(
        p,
        {
            "to": "anyone",
            "give": [{"what": "amber", "units": g}],
            "want": [{"what": "blue", "units": r}],
            "times": 1,
            "note": "",
        },
    )
    # Hold the stated balances fixed. Use actual engine expiry, then restore the fixture.
    if age > 4:
        w.offers[1]["day"] = w.day - 4
        stores = [dict(m.has) for m in (p, q)]
        w.end_day()
        for m, store in zip((p, q), stores, strict=True):
            for k, v in store.items():
                w.add(m, k, v - m.has[k])
    else:
        w.day += age
    try:
        w.do_answers(q, 1)
        ok = True
    except No:
        ok = False
    w.audit()
    return [
        ok,
        100 - q.has["dun"],
        p.has["amber"],
        p.has["blue"],
        q.has["amber"],
        q.has["blue"],
        q.has["dun"],
    ]


def check():
    for i in range(12):
        actual = fixture(i)
        for role in ROLES:
            assert actual == list(target(role, i).values())[:-1]
    assert len({payload(r, i)["seed"] for r in ROLES for i in range(12)}) == 24


def score(reply, role, i):
    expected = target(role, i)
    try:
        answer = json.loads(reply["content"])
    except (ValueError, TypeError):
        answer = {}
    errors = [k for k in FIELDS if answer.get(k) != expected[k]]
    if reply["finish"] != "stop":
        errors.append("incomplete")
    return errors


def report(rows):
    out = {}
    for role in ROLES:
        failures = {str(i + 1): e for i in range(12) if (e := score(rows[role, i], role, i))}
        out[role] = {"correct": 12 - len(failures), "errors": failures}
    out["pass"] = all(out[r]["correct"] == 12 for r in ROLES)
    out["cost"] = sum(r["cost"] for r in rows.values())
    return out


class Screen(hosted.Asker):
    def body(self, p):
        return {**super().body(p), "max_tokens": 3072}


def run(root, offline):
    os.umask(0o077)
    if root.resolve().is_relative_to(Path.cwd().resolve()):
        raise ValueError("Use private storage outside checkout")
    with hosted.alone(root):
        ledger = hosted.Ledger(root / "ledger.jsonl", CAP)

        def model(name):
            host = MODELS[name]
            ask = Screen(name, ledger, root / name, host=host)
            rows = {}
            for i in range(12):
                for role in ROLES:
                    p = payload(role, i)
                    key = hashlib.sha256(
                        json.dumps([ask.body(p), p["seed"]], sort_keys=True).encode()
                    ).hexdigest()
                    r = ask.kept[key] if offline else ask(p)
                    if (
                        r["served"]["model"] != host.model
                        or r["served"]["provider"] != host.provider
                        or r["served"]["endpoint"] != host.endpoint
                        or r["cost"] is None
                    ):
                        raise ValueError("Route or billing mismatch")
                    rows[role, i] = r
            assert len(ask.kept) == 24
            return report(rows)

        with ThreadPoolExecutor(3) as pool:
            result = dict(zip(MODELS, pool.map(model, MODELS), strict=True))
        result["ledger_usd"] = ledger.total()
        result["unresolved"] = len(ledger.open)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    check()
    parser = argparse.ArgumentParser()
    parser.add_argument("--private", type=Path)
    parser.add_argument("--spend-approved", action="store_true")
    args = parser.parse_args()
    if args.private:
        run(args.private, not args.spend_approved)
