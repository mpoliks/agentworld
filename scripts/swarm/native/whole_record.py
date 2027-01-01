"""The plain record of a grown world, or of one of its branches, for whoever wants to check it without running anything.

    python -m scripts.swarm.native.whole_record grown-1201        # outputs/native/whole/grown-1201.json

Every event in its order, with the words, the notes and the programs' code. Left out: what beings thought before they acted, and what
answers cost. The same event is written the same way each time, so a branch begins with exactly the events of the world it came from.
"""

import json
import sys
from collections import Counter
from pathlib import Path

from scripts.swarm.native import cost_ledger, handover

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "outputs" / "native" / "whole"
KEPT_BACK = ("think", "cost", "tokens")


def plain(game):
    log = [{k: v for k, v in e.items() if k not in KEPT_BACK} for e in game["log"]]
    return {
        "name": game["name"],
        "seed": game["seed"],
        "days": game["days"],
        **({"think_scale": game["think_scale"]} if "think_scale" in game else {}),  # only where thinking had another price than usual
        "models": dict(Counter(game["minds"].values())),
        "minds": game["minds"],
        "designs": game["designs"],
        "log": log,
    }


def main(name):
    folder = handover.hr.OUT / f"sandbox-{name}"
    game = json.loads((folder / "game.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.json"
    path.write_text(json.dumps(plain(game), ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{path.relative_to(ROOT)}: {len(game['log'])} events, {path.stat().st_size / 1e6:.1f} MB")
    cost_path = cost_ledger.export_run(name)
    print(f"{cost_path.relative_to(ROOT)}: cost ledger exported")


if __name__ == "__main__":
    main(sys.argv[1])
