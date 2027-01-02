"""Offline mechanical stress only. Run with python -m scripts.swarm.native.open_world_stress OUT."""
import argparse
import json
import random
import time
from collections import Counter
from pathlib import Path
from statistics import mean

from scripts.swarm.native.open_world import OpenWorldGround
from scripts.swarm.native.sandbox import E


def exercise(w, rng, counts):
    a, b, c, d, f = rng.sample(w.awake(), 5)
    for p in (a, b, c, d, f):
        p.at = (25, 25)
        w.bring(p, E, 4000)
    for m in ["copper", "clay", "herbs", "salt", "sulfur", "coal", "quartz", "ore", "resin", "iron"]:
        w.bring(a, m, 1200)

    def act(p, verb, to="", what="", text="", units=1):
        reply = w.act(p.name, {"do": verb, "to": to, "what": what, "text": text, "units": units})
        assert "unclear" not in reply, (w.seed, w.day, verb, reply)
        counts[verb + (" refused" if reply.startswith("Not done") else "")] += 1
        return reply

    act(a, "inspect")
    act(a, "combine", what="herbs and salt", units=2)
    act(a, "use", what="tonic")
    act(a, "combine", what="coal and sulfur", text="black dust", units=3)
    for material in ("ore", "quartz", "iron", "resin"):
        if w.custom_compounds:
            first = next(iter(w.custom_compounds))
            act(a, "combine", what=f"{first} and {material}", text="grey blend", units=0.5)
            if len(w.custom_compounds) > 1:
                counts["recursive"] += 1
                break
    if not w.custom_compounds:
        for i, (x, y) in enumerate(sorted(w.world_recipes)):
            if x in w.matter and y in w.matter and w.world_recipes[x, y]:
                w.bring(a, x, 500)
                w.bring(a, y, 500)
                act(a, "combine", what=f"{x} and {y}", text="first blend", units=2)
                if w.custom_compounds:
                    break
    if w.custom_compounds and not counts["recursive"]:
        first = next(iter(w.custom_compounds))
        for m in sorted(w.matter):
            if m != first and w._reaction_for(first, m)[1]:
                w.bring(a, m, 200)
                w.bring(a, first, 200)
                act(a, "combine", what=f"{first} and {m}", text="second blend")
                if len(w.custom_compounds) > 1:
                    counts["recursive"] += 1
                    break
    act(a, "make", "1 copper", "disc", "seal: copper disc")
    z = w.stand(a, "test wire")
    z.body["copper"] = 2400
    w.made["copper"] += 2400
    z.does["wire"] = 1.0
    w.bring(z, E, 2000)
    for post in (True, False):
        act(a, "write", "new", "clay", "receipt")
        scroll = f"writing {max(w.writings)}"
        act(a, "give", b.name, scroll)
        act(b, "sign", scroll, text="confirmed")
        if post:
            act(b, "post", scroll)
        else:
            act(b, "give", z.name, scroll)
            act(a, "take", z.name, scroll)
            act(a, "give", z.name, scroll)
            act(a, "take", z.name, scroll)
            assert "no more" in act(a, "remove", scroll)
            counts["retired after retrieval"] += 1
    f.at = (31, 25)
    f.lets.setdefault(z.n, {})[E] = 300
    for verb in ("give", "take"):
        before = f.has[E]
        answer = w.program_act(z, {"do": verb, "what": E, "units": 1, "to": f.name})
        assert f.has[E] - before == (88 if verb == "give" else -100), answer
        counts["wire " + verb] += 1
    act(a, "lock", z.name, text="co-lock " + b.name)
    act(a, "lock", z.name, text="co-lock transfer " + c.name)
    assert w._custodians(z) == {b.name, c.name}
    act(c, "lock", z.name, text="co-lock drop")
    act(b, "lock", z.name)
    act(b, "lock", z.name, text="co-lock " + c.name)
    c.gone, c.awake = "died", False
    w.fall(c)
    assert w._custodians(z) == {b.name}
    w.may(b, z)
    act(d, "merge", a.name)
    act(a, "merge", d.name)
    assert d.gone == "merged"
    verbs = [k[3:].replace("_", " ") for k in dir(w) if k.startswith("do_") and k != "do_step"]
    rng.shuffle(verbs)
    for verb in verbs:
        # Bounded invalid requests for code paths. Real programs tested separately on Linux.
        target = rng.choice(("program 9999", "nobody"))
        act(f, verb, target, "ore", "x" * 6001 if verb == "test" else "", 0)



def run(seed, n, days=60):
    start = time.monotonic()
    pair = [OpenWorldGround(seed, people=n) for _ in range(2)]
    for w, scale in zip(pair, (1.0, 0.25), strict=True):
        w.think_scale = scale
    rngs = [random.Random(f"stress:{seed}:{n}") for _ in pair]
    totals = [Counter(), Counter()]
    curve = []
    for day in range(1, days + 2):
        a, b = pair
        for w in pair:
            assert w.day == day
            w.audit()
            for at, site in w.sites.items():
                if site["what"] == E:
                    assert 0 <= w.depth(at) <= 12
            for z in w.programs.values():
                if z.lock.startswith("joint:"):
                    holders = w._custodians(z)
                    assert holders and all(not w.people[h].gone for h in holders)
        for key in ("sites", "of", "stores", "regional_drifts", "world_events", "world_recipes",
                    "custom_compounds", "arrivals", "temperaments", "log"):
            assert getattr(a, key) == getattr(b, key), (seed, n, day, key)
        assert a.biomes.anchors == b.biomes.anchors
        for key in ("relays", "anomalies"):
            assert [vars(x) for x in getattr(a, key).values()] == [vars(x) for x in getattr(b, key).values()]
        assert [(p.name, p.at, p.has) for p in a.people.values()] == [(p.name, p.at, p.has) for p in b.people.values()]
        if day <= 14:
            depths = [a.depth(at) for at, site in a.sites.items() if site.get("deep")]
            curve.append([mean(depths), *[mean(x > threshold for x in depths) for threshold in (1, 1.5, 2, 3)]])
        if day > days:
            break
        for w, rng, counts in zip(pair, rngs, totals, strict=True):
            i = len(w.log)
            if day == 1:
                exercise(w, rng, counts)
            for p in rng.sample(w.awake(), min(6, len(w.awake()))):
                verb = rng.choice(("inspect", "combine", "give", "take", "use", "lock", "post", "sign", "make"))
                result = w.act(p.name, {"do": verb, "what": "ore and resin", "units": rng.choice([0, 1, 3]),
                                        "to": "program 1", "text": "test"})
                counts["random " + verb] += 1
                assert "unclear" not in result, (seed, day, verb)
            w.end_day()
            assert not any(e.get("why") == "unclear" for e in w.log[i:])
    return {"seed": seed, "n": n, "days": days, "seconds": time.monotonic() - start, "curve": curve,
            "counts": dict(totals[0]), "events": dict(Counter(e["event"] for e in a.log if e["kind"] == "world_event"))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--seed", type=int, nargs="+", default=range(5401, 5417))
    parser.add_argument("--people", type=int, nargs="+", default=[50, 150])
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for seed in args.seed:
        for n in args.people:
            path = args.out / f"{seed}-{n}.json"
            if not path.exists():
                row = run(seed, n)
                path.with_suffix(".tmp").write_text(json.dumps(row))
                path.with_suffix(".tmp").replace(path)
                print(seed, n, round(row["seconds"], 2), flush=True)
