"""One observation per map. Compare identical people under reversed assignments."""

import json
import sys
from math import isclose, sqrt
from pathlib import Path
from statistics import mean, stdev

from scripts.astra.site_access.run import ARMS


def summarize(data):
    assert set(data) == set(ARMS) | {"base"}
    out = {}
    for arm, games in data.items():
        assert len(games) == (1 if arm == "base" else 2)
        assert all(len(game["people"]) == 24 for game in games)
        rows = {}
        for role in ["R", "U"]:
            x = [
                games[0 if arm == "base" else (i // 12) ^ int(role == "U")]["people"][i]
                for i in range(24)
            ]
            assert all(0 <= v[0] <= 120 and v[1] in (0, 1) and v[2] >= 0 and v[3] >= 0 for v in x)
            if role == "U" or arm == "base":
                assert not any(v[2] for v in x)
            rows[role] = mean(v[0] for v in x)
            for label, j in [("alive", 1), ("payments", 2), ("placements", 3)]:
                rows[role + "_" + label] = mean(v[j] for v in x)
            rows[role + "_paid"] = mean(v[2] > 0 for v in x)
            rows[role + "_builder"] = mean(v[3] > 0 for v in x)
        rows.update(G=rows["R"] - rows["U"], W=(rows["R"] + rows["U"]) / 2)
        assert isclose(rows["W"], mean(v[0] for g in games for v in g["people"]))
        for j, key in enumerate(["deep_grant", "deep_new", "gross", "spent"]):
            rows[key] = mean(g["energy"][j] for g in games)
        out[arm] = rows
    return out


def contrasts(m):
    def sub(a, b):
        return {k: x - b[k] for k, x in a.items()}

    result = {
        a + "-" + b: sub(m[a], m[b])
        for a, b in [("PO", "IO"), ("IB", "IO"), ("PB", "PO"), ("PB", "IB"), ("PB", "IO")]
        + [(a, "base") for a in ARMS]
    }
    result["interaction"] = sub(result["PB-PO"], result["IB-IO"])
    for k, target in result["PB-base"].items():
        assert isclose(
            sum(result[label][k] for label in ("IO-base", "PO-IO", "IB-IO", "interaction")),
            target,
            abs_tol=1e-8,
        )
    return result


def estimate(xs):
    n = len(xs)
    m, se = mean(xs), stdev(xs) / sqrt(n)
    return [round(x, 5) for x in (m, se, m - 1.96 * se, m + 1.96 * se)] + [
        sum(x > 1e-9 for x in xs),
        sum(abs(x) <= 1e-9 for x in xs),
    ]


def report(folder, out):
    data = {
        s: summarize(json.loads((folder / f"{s}.json").read_text())) for s in range(916100, 916124)
    }
    allrows = [m | contrasts(m) for m in data.values()]
    table = {
        a: {k: estimate([m[a][k] for m in allrows]) for k in row} for a, row in allrows[0].items()
    }
    out.mkdir()
    for label, obj in [
        ("estimates", table),
        (
            "maps",
            {
                s: {
                    a: {k: round(v, 6) for k, v in r.items() if k in ("R", "U", "W", "G")}
                    for a, r in m.items()
                }
                for s, m in data.items()
            },
        ),
    ]:
        (out / f"{label}.json").write_text(json.dumps(obj, indent=2) + "\n")


if __name__ == "__main__":
    report(Path(sys.argv[1]), Path(sys.argv[2]))
