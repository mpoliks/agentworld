"""Reconcile individual realized deviation gains with the counteroffer ledger."""

import json
import sys
from contextlib import ExitStack
from math import isclose
from pathlib import Path
from unittest.mock import patch

from scripts.swarm.orders import game, page, players


def verify(folder):
    profiles = json.loads((folder / "deviations.json").read_text())
    base = next(r for r in profiles if r["strategy"] == "jobs" and r["counter"] == "111")
    counts = {h: {"accepted": 0, "failed": 0} for h in game.HELPERS}
    ids = range(985200, 985500)
    with ExitStack() as stack:
        for module in (game, page, players):
            stack.enter_context(patch.object(module, "HEAD", 10))
        for seed in ids:
            g = players.play(seed, game.DEAR, True, "jobs")
            for m in g.said:
                h = m["by"]
                if h == game.BUYER or m["what"] != "offer":
                    continue
                r = m["round"]
                assert m["words"] == 20
                d = g.deals.get(m["about"])
                if d:
                    work = g.h.jobs[r - 1][d.job]
                    assert g.handed[r, h]["right"]
                    assert isclose(
                        d.pay - g.h.effort[h][work.place] - g.h.elsewhere[r - 1][h] - 2.4, 1
                    )
                    counts[h]["accepted"] += 1
                else:
                    assert not g.deal_of(h, r)
                    counts[h]["failed"] += 1
    for h, v in counts.items():
        margin = (1.2 * v["failed"] - v["accepted"]) / (len(ids) * game.ROUNDS)
        off = next(x for name, x in base["deviations"].items() if name.startswith(h + " "))
        assert isclose(margin, off["mean"])
    return counts


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])), sort_keys=True))
