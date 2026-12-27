"""What did agents mean by the hours in an offer of several days' work?

The world reads "promise 40 hours from day 52 to 58" as 40 hours on every one of those days. Whoever
wrote it may have meant 40 in all. The price tells: this lists every such offer that agents made, with
its pay as a part of the going wage, read both ways. The going wage is the one of that day, in the
nation of whoever offers.

    python -m scripts.swarm.transition.meant today=i4-2-today free=i4-2-free led=i4-2-free-led --records
"""

import argparse
import json
import re
import tempfile
from math import log
from pathlib import Path

from scripts.swarm.transition import replay

WORK = re.compile(r"promise ([\d.]+) hours from day (\d+) to (\d+)")
SIDES = re.compile(r"you give them (.*?), and they give you (.*?)\. Up to ")
PAY = re.compile(r"([\d.]+) (coin|grain)(?: from day (\d+) to (\d+) every (\d+))?")


def offers(run):
    """Every offer of work on two days or more, with its pay for an hour over the going wage: as the world reads it, and as a total."""
    home = {s: n for n, seats in run["nations"].items() for s in seats}
    for d in run["days"]:
        for s in d.get("steps", ()):
            for came in s.get("came") or ():
                sides = SIDES.search(came) if came.startswith("offer ") else None
                works = [WORK.search(x) for x in sides.groups()] if sides else [None, None]
                if (works[0] is None) == (works[1] is None):
                    continue
                hires = works[0] is None
                work, pay = works[hires], PAY.search(sides[2 - hires])
                if not pay or int(work[3]) <= int(work[2]):
                    continue
                hours, days = float(work[1]), int(work[3]) - int(work[2]) + 1
                grain, wage = d["rates"][home[s["seat"]]][:2]
                worth = float(pay[1]) * (grain if pay[2] == "grain" else 1) * ((int(pay[4]) - int(pay[3])) // int(pay[5]) + 1 if pay[3] else 1)
                yield {"day": d["day"], "who": s["seat"], "hires": hires, "said": f"{pay[0]} for {work[0]}", "as read": worth / (hours * days) / wage, "as a total": worth / hours / wage}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--dear", type=float, default=0.25)
    parser.add_argument("--records", action="store_true", help="from the published answers")
    a = parser.parse_args()
    for r in a.runs:
        label, name = r.split("=")
        arm = label.rpartition("-")[2]
        with tempfile.TemporaryDirectory() as to:
            run = json.loads(json.dumps(replay.write(Path(to), label, name, replay.MODELS[label.removesuffix(arm)], replay.ARMS[arm], a.seed, a.dear, a.records), default=str))
        found = list(offers(run))
        total = sum(abs(log(o["as a total"])) < abs(log(o["as read"])) for o in found)
        print(f"{name}: {len(found)} offers of several days' work, {total} of them nearer the going wage as a total")
        for o in found:
            print(f"  day {o['day']} {o['who']} {'hires' if o['hires'] else 'offers to work'}: {o['said']} | {o['as read']:.2f} of the going wage as read, {o['as a total']:.2f} as a total")


if __name__ == "__main__":
    main()
