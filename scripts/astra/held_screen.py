"""One fixed comprehension screen. No game decisions. Private directory is outside Git."""

import argparse
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts.swarm.firms import hosted
from scripts.swarm.firms.economy_run import CHEAP
from scripts.swarm.native.homes import Homes
from scripts.swarm.native.things import No

MODELS = {"inkling2mini": CHEAP["inkling2mini"]}
CAP = 0.10
ROLES = ("seller", "buyer")
# age, distance, current free amber, buyer blue, current give, price, remaining fills, withdrawal
CASES = (
    (1, 1, 0, 600, 200, 200, 1, False),
    (0, 1, 600, 600, 200, 200, 1, False),
    (2, 4, 0, 600, 200, 200, 1, False),
    (4, 3, 0, 200, 200, 200, 1, False),
    (2, 1, 100, 300, 188, 200, 2, True),
    (1, 1, 100, 600, 200, 200, 2, False),
    (1, 1, 600, 100, 200, 200, 1, False),
    (2, 2, 0, 600, 400, 100, 1, False),
    (1, 0, 600, 600, 100, 400, 3, False),
    (3, 2, 600, 600, 100, 200, 1, False),
    (1, 3, 600, 600, 200, 100, 1, False),
    (2, 0, 400, 500, 300, 400, 1, True),
)
FIELDS = {
    k: "integer"
    for k in (
        "freight_paid",
        "seller_free_amber",
        "seller_held_amber",
        "seller_blue",
        "buyer_amber",
        "buyer_blue",
        "buyer_dun",
    )
}
FIELDS.update(settles="boolean", better_for_me="boolean")
SCHEMA = {
    "type": "object",
    "properties": {k: {"type": v} for k, v in FIELDS.items()},
    "required": list(FIELDS),
    "additionalProperties": False,
}
RULES = """Fixed bookkeeping in integer hundredths. An offer to another swarm changes hands both ways at once when somebody takes it, or not at all. What it gives is set aside from the store when the offer is made, for all its times, and goes back when it is withdrawn or after 4 days.
The snapshot is current, after all spoilage. Free stock excludes goods already set aside. The only offer is open for acceptance at ages 1 through 4 inclusive within 3 tiles inclusive if still active. The buyer attempts one fill after any stated withdrawal. The buyer must have the requested blue and pays 10 dun per tile only upon settlement. No other changes. Report final balances. For this question only each amber (free or held), blue, dun is worth respectively 1, 2, 1 points to seller and 2, 1, 1 to buyer. better_for_me means my total value strictly increases from snapshot to end. Return JSON integers and booleans only."""


def payload(role, i):
    age, d, a, b, g, r, n, withdraw = CASES[i]
    user = f"I am the {role}. Age {age} days, distance {d} tiles. Seller free {a} amber, 0 blue, 100 dun. Buyer 0 amber, {b} blue, 100 dun. Seller offers {g} amber for {r} blue per fill, {n} fills remaining, all fully set aside. Seller withdraws before attempt: {withdraw}."
    return {
        "seed": f"homes-held-v1:{role}:{i + 1:02}",
        "json_schema": SCHEMA,
        "messages": [{"role": "system", "content": RULES}, {"role": "user", "content": user}],
    }


def target(role, i):
    age, d, a, b, g, r, n, withdraw = CASES[i]
    ok = not withdraw and 1 <= age <= 4 and d <= 3 and b >= r
    x, y, f = (g, r, d * 10) if ok else (0, 0, 0)
    return dict(
        zip(
            FIELDS,
            (
                f,
                a + g * n * withdraw,
                0 if withdraw else g * n - x,
                y,
                x,
                b - y,
                100 - f,
                ok,
                2 * y > x if role == "seller" else 2 * x > y + f,
            ),
            strict=True,
        )
    )


def fixture(i):
    age, d, a, b, g, r, n, withdraw = CASES[i]
    w = Homes(885200 + i, reach=3, hold=True)
    assert RULES[RULES.index("An offer") : RULES.index("The snapshot")].strip() in w.rules()
    s, t = w.alive()[:2]
    p, q = w.body(s)[0], w.body(t)[0]
    p.at, q.at = (2, 5), (2, 5 + d)
    for m, amounts in [(p, (a + g * n, 0, 100)), (q, (0, b, 100))]:
        for k, v in zip(("amber", "blue", "dun"), amounts, strict=True):
            w.add(m, k, v - m.has[k])
    w.do_offers(
        p,
        {
            "to": "anyone",
            "give": [{"what": "amber", "units": g / 100}],
            "want": [{"what": "blue", "units": r / 100}],
            "times": n,
            "note": "",
        },
    )
    w.day += age
    if withdraw:
        w.do_withdraw(p, 1)
    try:
        w.do_answers(q, 1)
        ok = True
    except No:
        ok = False
    w.audit()
    return [
        100 - q.has["dun"],
        p.has["amber"],
        w.offers[1].get("held", {}).get("amber", 0),
        p.has["blue"],
        q.has["amber"],
        q.has["blue"],
        q.has["dun"],
        ok,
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
    if type(answer) is not dict or set(answer) != set(FIELDS):
        answer = {}
    errors = [
        k
        for k in FIELDS
        if type(answer.get(k)) is not type(expected[k]) or answer.get(k) != expected[k]
    ]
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
