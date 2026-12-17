"""Exact link-count recursion and an independent path check on the original N1."""

import inspect
import json
import sys
import time
from pathlib import Path
from types import FunctionType

from scripts.astra.passive import market as m

rules = m.Rules()
# Change only the loop bound in a private copy. Match every original frame first.
scope = vars(m).copy()
source = inspect.getsource(m.simulate)
assert source.count("range(1, 161)") == 1
scope["range"] = lambda *args: range(1, 5001) if args == (1, 161) else range(*args)
extended = FunctionType(m.simulate.__code__, scope)


def advance(dist, h):
    out = [0.0] * 7
    value = 0
    for k, mass in enumerate(dist):
        if not mass:
            continue
        offline = 0.35**6
        for direct, service, p in [
            (False, False, offline),
            (False, h >= 0, 0.35**k - offline),
            (True, h >= 0, 1 - 0.35**k),
        ]:
            if p == 0:
                continue
            route, keep, build, cost = m.policy(rules, h, "rational")[k, direct, service]
            value += mass * p * (18 * (route != "idle") - cost)
            for j, q in enumerate(m.binom(k - keep, 0.85)):
                out[keep + build + j] += mass * p * q
    assert abs(sum(out) - 1) < 1e-9
    return out, value


def exact():
    report = {}
    for exposure in [80, 980, 9980]:
        base = served = [0, 0, 1, 0, 0, 0, 0]
        rows = []
        for t in range(1, exposure + 221):
            age = t - 20 - exposure
            base, b = advance(base, -1)
            served, a = advance(served, -1 if t <= 20 or age > 0 else 0 if t <= 80 else 3)
            if age in [0, 1, 2, 5, 10, 20, 40, 60, 100, 200]:
                rows.append(
                    {
                        "age": age,
                        "gap": a - b,
                        "reference": b,
                        "links": sum(j * p for j, p in enumerate(served)),
                        "tv": sum(abs(x - y) for x, y in zip(base, served, strict=True)) / 2,
                    }
                )
        report[exposure] = rows
    return report


def path(seed):
    start = time.monotonic()
    runs = [extended(seed, rules, "rational", arm) for arm in ("remove", "never")]
    checks = [m.simulate(seed, rules, "rational", arm) for arm in ("remove", "never")]
    gaps = []
    switches = 0
    synchronized = None
    for a, b in zip(*runs, strict=True):
        t = a["t"]
        if t <= 160:
            assert a == next(checks[0]) and b == next(checks[1])
        if t > 100:
            same = all(x[6] == y[6] for x, y in zip(a["agents"], b["agents"], strict=True))
            if synchronized is not None:
                assert same
            if same and synchronized is None:
                synchronized = t - 100
            gaps.append(
                sum(x[10] - y[10] for x, y in zip(a["agents"], b["agents"], strict=True)) / 8
            )
        if t > 120:
            switches += sum(x[2] != x[6] for x in a["agents"])
    return {
        "seed": seed,
        "early": sum(gaps[:20]) / 20,
        "last": sum(gaps[-20:]) / 20,
        "post": sum(gaps) / 4900,
        "switches": switches,
        "synchronized": synchronized,
        "seconds": time.monotonic() - start,
    }


if __name__ == "__main__":
    dst = Path(sys.argv[1])
    dst.mkdir(exist_ok=True)
    data = exact()
    print(data[80][-1], flush=True)
    for seed in range(94101, 94109):
        if (dst / "STOP").exists():
            break
        dest = dst / f"{seed}.json"
        if not dest.exists():
            tmp = dest.with_suffix(".tmp")
            tmp.write_text(json.dumps(path(seed)))
            tmp.replace(dest)
            print(seed, flush=True)
    (dst / "exact.json").write_text(json.dumps(data, indent=2) + "\n")
