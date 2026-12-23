"""F8 step 1: the rules check again, on the rewrite chosen by the trials, then the 1b interviews.

Protocol: docs/plans/factory_v2_purpose.md, third amendment. The questions, agents, request seeds and
pass marks are those of `interview.py`; only the rules text differs. Parts 1c and 1d were already
asked in `interview3.py`, so they are left out. Batches f8-ask4-<model>.

    python -m scripts.swarm.factory_v2.interview4 --launch gemma4 --operator-approved
    python -m scripts.swarm.factory_v2.interview4 --score gemma4 qwen4
"""

import argparse
import json

from scripts.swarm.factory_v2 import interview as iv
from scripts.swarm.factory_v2 import interview2 as iv2
from scripts.swarm.factory_v2 import interview3 as iv3

SOURCE = "scripts/swarm/factory_v2/interview4.py"
CHOSEN = "both"


def plan(snaps):
    change = iv3.WORDINGS[CHOSEN]
    clear = {k: {a: (change(s), seen) for a, (s, seen) in people.items()} for k, people in snaps.items()}
    return iv.gate_cells(clear), iv.paused_cells(clear)


def use():
    iv.plan = plan
    iv.folder = lambda model, out=iv.OUT: out / f"f8-ask4-{model}"
    iv.SOURCES = tuple(dict.fromkeys((*iv.SOURCES, iv2.SOURCE, iv3.SOURCE, SOURCE)))


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--launch", choices=iv.GAMES)
    action.add_argument("--score", nargs="+", choices=iv.GAMES)
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    use()
    if args.launch:
        iv.launch(args.launch, args.operator_approved)
    else:
        rows = {m: [iv.row(c, r) for c, r in iv.load(m) if c["part"] == "gate"] for m in args.score}
        print(json.dumps({m: iv.gate(x) for m, x in rows.items()}, indent=2))


if __name__ == "__main__":
    main()
