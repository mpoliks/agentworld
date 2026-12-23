"""Describe the moves in the Ability 2 games. Reads saved games only; no model.

Protocol and results: docs/plans/ability_market.md

    .venv/bin/python -m scripts.swarm.factory_v2.ability_market_moves
"""

import json
import re
from collections import Counter

from scripts.swarm.factory_v2.ability_market import SEEDS, folder
from scripts.swarm.factory_v2.baselines import ceiling, game

GAMES = (("qwen4", "off"), ("qwen4", "on"), ("gptoss", "on"))
FULL = re.compile(r"Storage: 6 of 6 slots used")


def window(turn):
    start = 12 + (turn - 12) // 10 * 10
    return f"t{start}-{start + 9}"


def describe(model, mode):
    moves, full, seen, replies = {}, Counter(), Counter(), Counter()
    for seed in SEEDS:
        for path in sorted((folder(model, mode, seed) / f"s{seed}").glob("*/[0-9]*.json")):
            turn = int(path.stem)
            for actions, _, info in json.loads(path.read_text())["turns"].values():
                replies["all"] += 1
                replies["unusable"] += bool(info.get("error"))
                replies["tokens_2000_or_more"] += (info.get("completion_tokens") or 0) >= 2000
                if turn < 12:
                    continue
                w = window(turn)
                moves.setdefault(w, Counter()).update(a.get("op") for a in actions)
                seen[w] += 1
                full[w] += bool(FULL.search(info["observation"]))
    return {
        "moves_by_window": {w: dict(moves[w].most_common()) for w in sorted(moves)},
        "storage_full_share": {w: round(full[w] / seen[w], 3) for w in sorted(seen)},
        "offers_to_buy": sum(c["bid"] for c in moves.values()),
        "replies": dict(replies),
    }


def main():
    out = {f"{m}-{mode}": describe(m, mode) for m, mode in GAMES}
    out["baselines_made_then_used"] = {
        p: sum(game((p, "leave", s))["made_then_used"] for s in SEEDS) / len(SEEDS)
        for p in ("random", "careful", "cycler")
    }
    out["ceiling_made_then_used"] = ceiling()
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
