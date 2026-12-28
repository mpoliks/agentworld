"""Reconstruct the public A1 observation layer without touching the study."""
import json
import subprocess
import sys
from pathlib import Path
from random import Random

from expedition import history, launch, settle

root = Path(__file__).resolve().parent


def events(seed, rough):
    rng = Random(seed)
    codes = []
    for _ in range(64):
        clear = rng.random() < .5
        p = .85 if clear and not rough else .35
        win = rng.random() < p
        code = ("W" if win else "L") if launch(p) else "S"
        codes.append(code)
        for share, cargo in [(True, {"W": (3, 3)}), (False, {"W": (6, 0)})]:
            assert settle(launch(p), win, share) == dict(cargo, L=(0, 0), S=(2, 2))[code]
    w, loss = codes.count("W"), codes.count("L")
    assert history(seed, rough) == tuple(n / 64 for n in (
        2*w-4*loss, w-2*loss, w-2*loss, loss, loss, w+loss, 4*w-2*loss, -2*(w+loss)))
    return "".join(codes)


assert subprocess.check_output([sys.executable, root / "expedition.py"]) == (root / "A1.txt").read_bytes()
data = dict(version=1, study="A1", origin="scripted-reconstruction",
            runs={str(i): events(i, False) for i in range(51000, 51128)})
assert all(events(i, True) == "S"*64 for i in range(51000, 51128))
page = (root / "shell.html").read_text().replace("__DATA__", json.dumps(data))
target = root / "index.html"
if "--check" in sys.argv:
    assert target.read_text() == page
else:
    target.write_text(page)
