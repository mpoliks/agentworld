"""Why do the swarms not trade? Write-up: docs/research/why_no_trade.md. Needs the private replies of the game hive-many.

python -m scripts.swarm.native.trade_probe --worth                  # free: what 30 units more of each raw thing are worth to a swarm
python -m scripts.swarm.native.trade_probe --ask --spend-approved   # the same mornings shown to several models; stops before $0.40
"""

import argparse
import json
import pickle
import random
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from scripts.paired_pilot import write_json
from scripts.swarm.firms import hosted
from scripts.swarm.firms import lasting_run as lr
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.hive import Hive
from scripts.swarm.native.suite import seen_by
from scripts.swarm.native.things import RAW, SEE, dist

OUT = hr.OUT / "trade-probe"
NEED = {"amber": 3600, "dun": 20000, "blue": 4000, "chalk": 2000}
ARMS = {
    "member": ("inkling2mini", "qwen4", "gemma4", "minimax31flash"),
    "member, in need": ("inkling2mini", "qwen4", "minimax31flash"),
    "planner, in need": ("inkling2mini", "qwen4", "minimax31flash"),
}


def replay():
    """The game again from its cached replies: every order given, and every morning."""
    kept = OUT / "replay.pkl"
    if kept.exists():
        return pickle.loads(kept.read_bytes())  # our own file only
    OUT.mkdir(parents=True, exist_ok=True)
    w, orders = Hive(1), defaultdict(list)
    mornings, act = {1: pickle.dumps(w)}, w.act

    def noted(name, said, turns=0.0):
        orders[w.day].append((name, said, turns))
        act(name, said, turns)

    def save():
        del w.act
        mornings[w.day] = pickle.dumps(w)
        w.act = noted

    w.act = noted
    none = hosted.Ledger(
        OUT / "nothing.jsonl", 0.0
    )  # a reply that is not in the cache stops the replay, so nothing is paid
    hr.play(w, hr.cr.Talker(hr.MODEL, none, hr.OUT / "hive-many" / hr.MODEL), 30, False, save, 8)
    kept.write_bytes(pickle.dumps((dict(orders), mornings)))
    return dict(orders), mornings


def play_on(blob, orders, swarm, thing=None):
    w, n = pickle.loads(blob), 0
    if thing:
        w.add(w.body(w.swarms[swarm])[0], thing, 3000)
    while w.day <= 30:
        for name, said, turns in orders[w.day]:
            if w.people[name].awake:
                w.act(name, said, turns)
        w.end_day()
        n += sum(p.swarm.name == swarm for p in w.awake())
    return n


def worth(day):
    orders, mornings = replay()
    names = list(pickle.loads(mornings[day]).swarms)
    return {
        s: {r: play_on(mornings[day], orders, s, r) - base for r in RAW}
        for s in names
        for base in [play_on(mornings[day], orders, s)]
    }


def bare(w, members):
    for x in w.sites.values():
        if x.kind == "amber" and any(dist(x.at, p.at) <= SEE for p in members):
            x.kind = "dun"


def views():
    _, mornings = replay()
    for day in (3, 8, 14, 20, 25, 27):
        w, rng = pickle.loads(mornings[day]), random.Random(day)
        near = [
            p for p in w.awake() if any(q.swarm is not p.swarm and q.awake for q in w.near(p, SEE))
        ]
        for s in w.swarms:
            some = [p for p in near if p.swarm.name == s]
            for name in [p.name for p in rng.sample(some, min(1, len(some)))]:
                v = pickle.loads(mornings[day])
                yield day, name, "member", v.rules() + hr.HOW, v.view(name), hr.SAY
                v = pickle.loads(mornings[day])
                swarm = v.people[name].swarm
                for t in v.types:
                    if t in swarm.has:
                        swarm.has[t] = NEED.get(t, 0)
                bare(v, [v.people[name]])
                blob = pickle.dumps(v)
                yield day, name, "member, in need", v.rules() + hr.HOW, v.view(name), hr.SAY
                v = pickle.loads(blob)
                body = [p for p in v.body(v.people[name].swarm) if p.awake]
                bare(v, body)
                yield (
                    day,
                    name,
                    "planner, in need",
                    v.rules(True) + hr.HOW_ONE,
                    seen_by(v, body[0].swarm, body),
                    hr.ORDERS,
                )


def ask():
    hr.cr.er.CHEAP.setdefault("minimax31flash", lr.MINIMAX)
    ledger = hosted.Ledger(OUT / "ledger.jsonl", 0.40)
    talk = {m: hr.cr.Talker(m, ledger, OUT / m) for m in ARMS["member"]}

    def one(job):
        model, (day, name, arm, rules, view, schema) = job
        seed = f"who:{day}:{name}" + ("" if arm == "member" else f":{arm}")
        row = {"model": model, "arm": arm, "day": day, "name": name}
        try:
            got = talk[model](
                {
                    "json_schema": schema,
                    "seed": seed,
                    "messages": [
                        {"role": "system", "content": rules},
                        {"role": "user", "content": view},
                    ],
                }
            )
            said = json.loads(got["content"])
        except (ValueError, RuntimeError) as e:
            return row | {"unread": f"{type(e).__name__}"}
        orders = said.get("orders", [said])
        return row | {
            "offers": [o for r in orders for o in r.get("offers") or []],
            "said": [r["say"] for r in orders if r.get("say")],
        }

    jobs = [(m, v) for v in views() for m in ARMS[v[2]]]
    with ThreadPoolExecutor(14) as pool:
        return list(pool.map(one, jobs))


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--worth", action="store_true")
    parser.add_argument("--ask", action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    path = hr.ROOT / "outputs/native/why_no_trade.json"
    kept = json.loads(path.read_text()) if path.exists() else {}
    if a.worth:
        replay()
        with ProcessPoolExecutor(3) as pool:
            kept["worth"] = dict(zip(("8", "14", "20"), pool.map(worth, (8, 14, 20)), strict=True))
        print(json.dumps(kept["worth"]))
    if a.ask:
        if not a.spend_approved:
            raise SystemExit("This may spend money: add --spend-approved")
        kept["asked"] = ask()
        read, offered = Counter(), Counter()
        for r in kept["asked"]:
            read[r["model"], r["arm"]] += "offers" in r
            offered[r["model"], r["arm"]] += bool(r.get("offers"))
        print("\n".join(f"{m}, {arm}: {offered[m, arm]} of {n}" for (m, arm), n in read.items()))
    write_json(path, kept)


if __name__ == "__main__":
    main()
