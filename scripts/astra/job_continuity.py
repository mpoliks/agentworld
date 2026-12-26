"""Read job deliveries outside the simulator. No prompts, network or engine writes."""

import json
import sys
from collections import Counter
from pathlib import Path


def continuity(data, days):
    start = data["since"]
    end = start + days
    if (
        data.get("trouble")
        or days < 11
        or [r["day"] for r in data["days"] if r["day"] >= start] != list(range(start, end))
    ):
        raise ValueError("Incomplete history or stop")
    written = {
        r["contract"]: r for r in data["log"] if r["kind"] == "written" and start <= r["day"] < end
    }
    # Only contracts fulfilled with the original counterparty on a dated deal.
    deals = {
        n: (r["by"], r["taker"])
        for r in data["log"]
        if r["kind"] == "deal" and start <= r["day"] < end
        for n in r["made"]
    }
    groups = {}
    totals = Counter()
    for r in data["jobs"]:
        if not start <= r["day"] < end:
            continue
        n = r["contract"]
        a, b = r["by"], r["to"]
        c = written.get(n)
        if c is None:
            totals["unlinked_hours"] += r["hours"]
            continue
        if c["last"] - c["first"] + 1 < 5:
            totals["short_hours"] += r["hours"]
            continue
        if c["by"] != a or set(deals.get(n, ())) != {a, b}:
            totals["other_hours"] += r["hours"]
            continue
        if not c["first"] <= r["day"] <= c["last"]:
            raise ValueError("Delivery outside term")
        groups.setdefault((a, b), {}).setdefault(n, []).append(r)
    for contracts in groups.values():
        previous = None
        for n in sorted(contracts, key=lambda k: (written[k]["first"], k)):
            c = written[n]
            label = (
                "first"
                if previous is None
                else "overlap"
                if c["first"] <= previous
                else "adjacent"
                if c["first"] == previous + 1
                else "return"
            )
            previous = max(previous or c["last"], c["last"])
            totals[label] += 1
            totals[label + "_hours"] += sum(x["hours"] for x in contracts[n])
    totals["pairs"] = len(groups)
    return dict(totals)


if __name__ == "__main__":
    print(
        json.dumps(
            continuity(json.loads(Path(sys.argv[1]).read_text()), int(sys.argv[2])), sort_keys=True
        )
    )
