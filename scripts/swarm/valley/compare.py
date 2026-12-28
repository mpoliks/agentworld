"""The same world played twice, side by side over the same days, from the published records. Costs nothing (docs/plans/valley.md).

    python -m scripts.swarm.valley.compare                     # the four worlds against the two that go on, days 21 to 60
    python -m scripts.swarm.valley.compare --until 40          # up to an earlier day

The game was mended afterwards (the tenth review), so this needs the code of commit f5a26b6 for days up to 60, or 5f9dece for all days.

Every history is played again from what was answered in it, and has to come out the same to the last entry in the books.
"""

import argparse
import gzip
import json
import re
from concurrent.futures import ProcessPoolExecutor

from scripts.swarm.valley import first, forms, live, reading, view

OLD, NEW = "who_needs_it", "goes_on"  # the page said that nobody is told which day is the last, and that the valley has no last day
NAMED = {"people kept on", "people hired for a job"}  # kinds of deal that are work and no paper


def read(stage, version):
    return json.loads(gzip.decompress((live.PUBLISHED / stage / f"mistral5flash_{version.replace(' ', '_')}_207.json.gz").read_bytes()))


def row(stage, version, until):
    x, since = read(stage, version), first.BEFORE + 1
    g = view.rebuild(x)[0].g
    turns = [t for t in x["turns"] if t["day"] <= until]
    spoke = {t["who"] for t in turns if re.search(r"(?i)\bengine", t["think"] or "")}
    out = {"answers": len(turns), "thoughts that name an engine": sum(bool(re.search(r"(?i)\bengine", t["think"] or "")) for t in turns), "people who thought of one": len(spoke)}
    out["engines made"] = [(e["day"], e["who"]) for e in x["log"] if e["kind"] == "made" and e["shape"] == "engine" and e["day"] <= until]
    r = reading.report(g, since, until)
    out |= {k: r[k] for k in ("grain a day", "stuff a day", "made a day", "talk a day", "work for others a day", "in a firm", "deals a day", "broken", "life", "worst", "best", "rests on paper")}
    paper = [(d.born, k) for n, d in g.deals.items() if since <= d.born <= until for k in sorted(set(forms.kinds(g, n)) - NAMED)]
    return out | {"loans, shares and other paper": paper}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--until", type=int, default=60)
    a = p.parse_args()
    todo = [(s, v, a.until) for v in live.STAGES[NEW]["versions"] for s in (OLD, NEW)]
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(row, *zip(*todo, strict=True)))
    print(f"{'days 21 to ' + str(a.until):32}", *(f"{s} | {v.split()[0]}".rjust(24) for s, v, _ in todo))
    for k in rows[0]:
        show = [", ".join(f"{w} {d}" for d, w in r[k]) or "none" if isinstance(r[k], list) else str(r[k]) for r in rows]
        print(f"{k:32}", *(s.rjust(24) for s in show))


if __name__ == "__main__":
    main()
