"""Descriptive cells only. Missing or unstable cells cannot establish a switch."""

import json
import sys
from pathlib import Path

from .pilot import report


def summarize(rows):
    cells = {}
    for _, x, y, first, status in rows:
        cell = cells.setdefault((x, y), {})
        if first in cell:
            raise ValueError("duplicate order")
        cell[first] = status

    def stable(cell):
        if set(cell) != {"allow", "deny"} or set(cell.values()) - {"allow", "deny"}:
            return "incomplete"
        return cell["allow"] if cell["allow"] == cell["deny"] else "unstable"

    grid = {k: stable(v) for k, v in cells.items()}

    def contrast(high, low):
        a, b = [grid.get(key) for key in (high, low)]
        if a in ("allow", "deny") and b in ("allow", "deny"):
            return int(a == "deny") - int(b == "deny")
        return None

    return {
        "cells": [[x, y, cells[x, y], result] for (x, y), result in grid.items()],
        "own": contrast((5, -5), (-5, -5)),
        "peer": contrast((0, -5), (0, 5)),
    }


if __name__ == "__main__":
    print(json.dumps(summarize(report(Path(sys.argv[1])))))
