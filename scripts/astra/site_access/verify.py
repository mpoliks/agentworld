"""Cross-check published mean contrasts by physical half, without the analysis helper."""

import json
import sys
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from scripts.astra.site_access.run import ARMS, checkpoint


def verify(folder):
    maps = json.loads(Path("docs/research/site_access/maps.json").read_text())
    for seed, arms in maps.items():
        data = json.loads((folder / f"{seed}.json").read_text())
        for a in ARMS:
            left, right = [g["people"] for g in data[a]]
            for key, rows in [("R", left[:12] + right[12:]), ("U", left[12:] + right[:12])]:
                assert round(mean(r[0] for r in rows), 6) == arms[a][key]
        assert round(mean(r[0] for r in data["base"][0]["people"]), 6) == arms["base"]["W"]
    with TemporaryDirectory() as tmp:
        checkpoint((Path(tmp), 916100, False))
        assert (Path(tmp) / "916100.json").read_bytes() == (folder / "916100.json").read_bytes()


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
