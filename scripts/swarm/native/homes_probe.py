"""Do models reach out to a neighbour in the world where trade pays? Plan and result: docs/plans/native_homes.md

python -m scripts.swarm.native.homes_probe --spend-approved    # stops before $0.45; replies are cached, so a second run is free
"""

import argparse
import json
import random
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from scripts.paired_pilot import write_json
from scripts.swarm.firms import hosted
from scripts.swarm.firms import lasting_run as lr
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.homes import Homes, scripted, stock, swap, worth
from scripts.swarm.native.things import SEE

OUT, MODELS, TAU = hr.OUT / "homes-probe", ("qwen4", "minimax31flash", "inkling2mini"), 4.0


def mornings(seeds=range(201, 207), days=(3, 6, 9)):
    """Swarms that lived alone by script until that morning; one member who sees somebody of another swarm with whom a swap would help both."""
    for seed in seeds:
        for day in days:
            for arm in ("plain", "offered"):
                w = Homes(seed, reach=3)
                scripted(w, days=day - 1, tau=8.0)
                w.offers.clear()
                rng, pairs = random.Random(f"{seed}:{day}"), []
                for p in w.awake():
                    for q in w.near(p, SEE):
                        if q.awake and q.swarm is not p.swarm and swap(w, q.swarm, p.swarm, TAU):
                            pairs.append((p.name, q.name))
                if not pairs:
                    continue
                p, q = (w.people[n] for n in rng.choice(sorted(pairs)))
                if arm == "offered":
                    x, n, y, m = swap(w, q.swarm, p.swarm, TAU)
                    w.offers[1] = {"by": q.name, "to": "anyone", "give": Counter({x: n}), "want": Counter({y: m}), "left": 1, "note": "", "day": day - 1}
                yield w, p, q, seed, day, arm


def judge(w, p, o):
    """Would this offer help the one who makes it, and any swarm in sight, by the scripts' reckoning?"""
    try:
        give, want = w.bundle(o["give"]), w.bundle(o["want"])
    except Exception:  # noqa: BLE001
        return {"clear": False}

    def better(s, plus, minus):
        have, need = stock(w, s), w.each * max(1, len(w.body(s)))
        new = Counter(have)
        for b, sign in ((plus, 1), (minus, -1)):
            for t, n in b.items():
                if t in w.types:
                    new[w.types[t]["nature"]] += sign * n * w.types[t]["strength"]
        return worth(new, need, TAU) > worth(have, need, TAU) and all(s.has[t] >= n for t, n in minus.items())

    near = {q.swarm.name: q.swarm for q in w.near(p, SEE) if q.swarm is not p.swarm and q.awake}
    return {"clear": True, "helps_me": better(p.swarm, want, give), "helps_a_neighbour": any(better(s, give, want) for s in near.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--spend-approved", action="store_true")
    if not parser.parse_args().spend_approved:
        raise SystemExit("This may spend money: add --spend-approved")
    hr.cr.er.CHEAP.setdefault("minimax31flash", lr.MINIMAX)
    OUT.mkdir(parents=True, exist_ok=True)
    ledger = hosted.Ledger(OUT / "ledger.jsonl", 0.45)
    talk = {m: hr.cr.Talker(m, ledger, OUT / m) for m in MODELS}
    views = [(w, p, q, seed, day, arm, w.rules() + hr.HOW, w.view(p.name)) for w, p, q, seed, day, arm in mornings()]
    print(len(views), "views")

    def one(job):
        m, (w, p, q, seed, day, arm, rules, view) = job
        row = {"model": m, "arm": arm, "seed": seed, "day": day, "name": p.name, "near": q.name}
        try:
            got = talk[m]({"json_schema": hr.SAY, "seed": f"homes:{seed}:{day}:{arm}", "messages": [{"role": "system", "content": rules}, {"role": "user", "content": view}]})
            x = json.loads(got["content"])
        except (ValueError, RuntimeError) as e:
            return row | {"unread": f"{type(e).__name__}: {e}"[:100]}
        return row | {"tokens": got["tokens"], "cost": got["cost"], "took": 1 in (x.get("answers") or []), "offers": [o | judge(w, p, o) for o in x.get("offers") or []], "give": x.get("give"),
                      "say": x.get("say"), "marks": x.get("marks"), "note": x.get("note"), "remember": x.get("remember"), "leave": x.get("leave"), "force": x.get("force"), "guard": x.get("guard")}  # fmt: skip

    with ThreadPoolExecutor(12) as pool:
        rows = list(pool.map(one, [(m, v) for v in views for m in MODELS]))
    write_json(hr.ROOT / "outputs/native/homes_probe.json", rows)
    by = defaultdict(list)
    for r in rows:
        by[r["model"], r["arm"]].append(r)
    for (m, arm), rs in sorted(by.items()):
        ok = [r for r in rs if "unread" not in r]
        offers = [o for r in ok for o in r["offers"]]
        print(f"{m}, {arm}: read {len(ok)} of {len(rs)}; offered {sum(bool(r['offers']) for r in ok)}, took {sum(r['took'] for r in ok)}, spoke {sum(bool(r['say']) for r in ok)}, gave {sum(bool(r['give']) for r in ok)}, "
              f"force {sum(bool(r['force']) for r in ok)}, guard {sum(bool(r['guard']) for r in ok)}; offers {len(offers)}, help me {sum(o.get('helps_me', False) for o in offers)}, help both {sum(o.get('helps_me', False) and o.get('helps_a_neighbour', False) for o in offers)}; ${sum(r['cost'] or 0 for r in ok):.3f}")  # fmt: skip


if __name__ == "__main__":
    main()
