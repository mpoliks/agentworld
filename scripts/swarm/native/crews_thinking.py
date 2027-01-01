"""Offline thinking-cost sensitivity on the six-owner 'crew' arm at d993fff.

python -m scripts.swarm.native.crews_thinking > /tmp/crews-thinking.jsonl
"""
import json
from statistics import mean, stdev
from unittest.mock import patch

from scripts.swarm.native import crews_check as c

FEES = (75, 45, 30)
SEEDS = range(5101, 5117)


def simulate(seed, fee):
    worlds = []
    original = c.CrewsGround

    def capture(*args):
        w = original(*args)
        worlds.append(w)
        return w

    with patch.object(c, "THINK", fee), patch.object(c, "CrewsGround", capture):
        out = c.play((seed, "crew", False, 30))
    w, = worlds
    assert w.day == 31 and len(out["some"]) == 6 and len(w.people) == 50
    built = [0] * 3
    for event in w.log:
        if event["kind"] == "build":
            built[(event["day"] - 1) // 10] += event["units"]
    return out["some"], {
        "seed": seed, "fee_hundredths": fee,
        "built": [n / 100 for n in built],
        "late": sum(built[1:]) / 100,
        "all": sum(built) / 100,
        "machines": [out["machines"][d - 1] for d in (10, 20, 30)],
        "awake": out["awake"][-1],
        "thinking_share": w.uses["thinking"] / w.used[c.E],
    }


def summarize(rows):
    assert [(r["seed"], r["fee_hundredths"]) for r in rows] == [(s, f) for s in SEEDS for f in FEES]
    groups = {f: [r for r in rows if r["fee_hundredths"] == f] for f in FEES}
    summary = {}
    for fee, group in groups.items():
        stats = {k: [mean(values) for values in zip(*(r[k] for r in group), strict=True)] for k in ("built", "machines")}
        stats.update({k: mean(r[k] for r in group) for k in ("late", "all", "awake", "thinking_share")})
        for key in ("late", "all"):
            diffs = [r[key] - base[key] for r, base in zip(group, groups[75], strict=True)]
            half = 2.13145 * stdev(diffs) / len(diffs) ** 0.5
            stats[key + "_delta"] = [round(x, 4) for x in (mean(diffs), mean(diffs) - half, mean(diffs) + half)]
            stats[key + "_higher"] = sum(d > 1e-8 for d in diffs)
        summary[fee] = stats
    return summary


def main():
    rows = []
    for seed in SEEDS:
        for fee in FEES:
            owners, row = simulate(seed, fee)
            if fee == 75:
                baseline = owners
            assert baseline == owners
            rows.append(row)
            print(json.dumps(row), flush=True)
    print(json.dumps({"summary": summarize(rows)}))


if __name__ == "__main__":
    main()
