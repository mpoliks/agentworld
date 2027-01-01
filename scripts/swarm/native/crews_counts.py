"""Counts what came about in a world of crews from its committed history, for docs/findings. Nothing is asked of a model.

python -m scripts.swarm.native.crews_counts outputs/native/whole/crews-bare-free-live-shared-1650.json [--svg docs/findings/img/energy.svg]
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

E = "energy"
ACTS = ("gather", "smelt", "burn", "give", "build", "take", "move", "make", "invent", "program")


def machine(name):
    return str(name).startswith("program ")


def by_day(log):
    """One row for each day that is over: what the next morning finds, and what came in."""
    rows = []
    mornings = {e["day"]: e for e in log if e["kind"] == "day"}
    for day in sorted(d - 1 for d in mornings):
        held = sorted((r[2] / 100 for r in mornings[day + 1]["people"].values()), reverse=True)
        came, acts = Counter(), Counter()
        for e in log:
            if e["day"] != day:
                continue
            who = "machines" if machine(e.get("by")) else "hands"
            if (
                e["kind"] == "gather"
                and e["what"] == E
                or e["kind"] == "burn"
                and who == "machines"
            ):
                came[who] += e["got"] / 100
            if e["kind"] in ACTS:
                way = who if who == "machines" else "orders" if e.get("by_orders") else "hands"
                long = e["kind"] in ("gather", "move") and way == "hands"
                acts[way] += (
                    max(1, round(e.get("till", e["hour"]) - e["hour"]))
                    if long
                    else e.get("times", 1)
                )
            acts["refused"] += e["kind"] == "refused"
        rows.append(
            {
                "day": day,
                "awake": sum(bool(r[1]) for r in mornings[day + 1]["people"].values()),
                "held": round(sum(held)),
                "ten richest": round(sum(held[:10])),
                "the rest": round(sum(held[10:])),
                "hands bring": round(came["hands"]),
                "machines bring": round(came["machines"]),
                "done by hand": acts["hands"],
                "by body orders": acts["orders"],
                "by machines": acts["machines"],
                "refused": acts["refused"],
            }
        )
    return rows


def trade(log, minds):
    """Who sold matter to whom for energy: both must have changed hands between the same two beings."""
    gave = defaultdict(Counter)
    days = defaultdict(set)
    for e in log:
        if e["kind"] == "give" and e["by"] in minds and e["to"] in minds:
            gave[e["by"], e["to"]][e["what"]] += e["units"] / 100
            if e["what"] == E:
                days[e["by"], e["to"]].add(e["day"])
    rows = [
        {
            "seller": s,
            "buyer": b,
            "paid": round(gave[b, s][E], 1),
            "on days": len(days[b, s]),
            "for": {k: round(n, 1) for k, n in c.items() if k != E},
        }
        for (s, b), c in list(gave.items())
        if set(c) - {E} and gave[b, s][E]
    ]
    return sorted(rows, key=lambda r: -r["paid"]), len(
        {tuple(sorted((r["seller"], r["buyer"]))) for r in rows}
    )


def idle(log):
    """Energy that lies in machines on the last morning."""
    last = [e for e in log if e["kind"] == "day"][-1]
    return {int(n): row[1][E] / 100 for n, row in last["programs"].items() if row[1].get(E)}


def svg(rows, start):
    """Energy held by the ten richest of each morning, and by everybody else."""
    wide, high, left, top, right, low = 760, 380, 52, 64, 168, 44
    most = 1000
    x = lambda d: left + (wide - left - right) * (d - 1) / (len(rows))
    y = lambda v: top + (high - top - low) * (1 - v / most)
    lines = [
        ("The ten richest", "#257de0", [start[0], *(r["ten richest"] for r in rows)]),
        ("Everybody else", "#f47230", [start[1], *(r["the rest"] for r in rows)]),
    ]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {high}" width="{wide}" height="{high}" font-family="system-ui, sans-serif" role="img" aria-label="Energy held each morning by the ten richest and by everybody else">',
        f'<rect width="{wide}" height="{high}" fill="#ffffff"/>',
        '<text x="16" y="26" font-size="16" font-weight="600" fill="#191919">The ten richest keep what they have; everybody else runs out</text>',
        '<text x="16" y="46" font-size="12" fill="#666666">Energy held by beings each morning, map 1650. Who is among the ten richest can change from day to day.</text>',
    ]
    for v in range(0, most + 1, 250):
        out.append(
            f'<line x1="{left}" x2="{wide - right}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#e6e6e6"/><text x="{left - 8}" y="{y(v) + 4:.1f}" font-size="11" text-anchor="end" fill="#666666">{v}</text>'
        )
    for d in (1, *range(5, len(rows) + 1, 5), len(rows) + 1):
        if d != len(rows):
            out.append(
                f'<text x="{x(d):.1f}" y="{high - 22}" font-size="11" text-anchor="middle" fill="#666666">{"day " if d == 1 else ""}{d}</text>'
            )
    for name, color, values in lines:
        out.append(
            f'<polyline fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" points="{" ".join(f"{x(k + 1):.1f},{y(v):.1f}" for k, v in enumerate(values))}"/>'
        )
        end = len(values)
        out.append(
            f'<circle cx="{x(end):.1f}" cy="{y(values[-1]):.1f}" r="4" fill="{color}" stroke="#ffffff" stroke-width="2"/><text x="{x(end) + 12:.1f}" y="{y(values[-1]) + 4:.1f}" font-size="13" fill="#191919">{name}: {values[-1]}</text>'
        )
    return "\n".join([*out, "</svg>"]) + "\n"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("history", type=Path)
    parser.add_argument("--svg", type=Path)
    a = parser.parse_args()
    game = json.loads(a.history.read_text())
    log, rows = game["log"], by_day(game["log"])
    print(" | ".join(rows[0]))
    for r in rows:
        print(" | ".join(str(v) for v in r.values()))
    sales, pairs = trade(log, game["minds"])
    print(f"\n{pairs} pairs swapped energy for matter. The largest:")
    for r in sales[:12]:
        print(f"{r['buyer']} paid {r['seller']} {r['paid']} on {r['on days']} days for {r['for']}")
    lies = idle(log)
    print(
        f"\n{sum(lies.values()):.0f} energy lies in machines: {dict(sorted(lies.items(), key=lambda r: -r[1])[:6])}"
    )
    burnt = defaultdict(list)
    for e in log:
        if e["kind"] == "burn":
            burnt[e["by"]].append((e["day"], e["got"] / 100))
    print(
        "coal burnt:",
        {
            k: f"{sum(n for _, n in v):.0f} energy on {len({d for d, _ in v})} days"
            for k, v in burnt.items()
        },
    )
    print("died:", [(e["name"], e["day"]) for e in log if e["kind"] == "died"])
    if a.svg:
        a.svg.parent.mkdir(parents=True, exist_ok=True)
        begun = sum(e["kind"] == "began" for e in log)
        a.svg.write_text(svg(rows, (250, 25 * begun - 250)))  # everybody begins with 25


if __name__ == "__main__":
    main()
