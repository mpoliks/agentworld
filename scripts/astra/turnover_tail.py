"""Exploratory continuation of pairs still distinct before game 160."""

import sys
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from scripts.astra import hiring_retry as retry
from scripts.astra import hiring_turnover as study
from scripts.astra.turnover_summary import read, write


def run(folder, out):
    summaries = []
    for i in range(retry.N):
        before = read(folder, i, "turnover")
        if before[10, "overlap", "free"][-1]["same_state"]:
            continue

        original = study.step

        def extend(index, head, people, seed, forced, simulate, step=original):
            # Remap the seed before both buyer and helper decisions.
            offset = seed - study.START - index * 320
            actual = (
                study.START + index * 160 + offset
                if offset < 160
                else 1080000 + index * 160 + offset - 160
            )
            return step(index, head, people, actual, forced, simulate)

        with ExitStack() as stack:
            for module in (retry.game, retry.page, retry.players):
                stack.enter_context(patch.object(module, "HEAD", 10))
            stack.enter_context(patch.object(study, "T", 320))
            stack.enter_context(patch.object(study, "step", extend))
            rows = list(study.pair(i, 10, "overlap", retry.play))
        for r in rows[:320]:
            ref = before[10, "overlap", r["arm"]][r["t"] - 1]
            if any(r[k] != v for k, v in ref.items() if k != "helper_total"):
                raise ValueError("prefix mismatch")
        pairs = list(zip(rows[::2], rows[1::2], strict=True))
        summaries.append(
            {
                "history": i,
                "late_delta_games": sum(b["targeted"] - a["targeted"] for a, b in pairs[140:160]),
                "first_equal_before": next((a["t"] for a, b in pairs[160:] if a["same_state"]), ""),
                "further_different_targets": sum(
                    a["targeted"] != b["targeted"] for a, b in pairs[160:]
                ),
            }
        )
    write(out, summaries)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
