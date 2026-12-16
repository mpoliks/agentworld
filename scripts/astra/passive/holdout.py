"""Fresh internal replication. Run from the frozen implementation."""

import sys
from pathlib import Path

from scripts.astra.passive.batch import run

SEEDS = range(76001, 76033)
SETTINGS = ("base", "stable", "cheap", "highfee")


if __name__ == "__main__":
    run(Path(sys.argv[1]), SEEDS, SETTINGS)
