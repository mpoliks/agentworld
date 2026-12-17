"""Bundle recorded access probes and a hypothetical withdrawal calculator."""

import hashlib
import json
import sys
from pathlib import Path

raw, target = map(Path, sys.argv[1:])
template = Path(__file__).with_name("viewer.html").read_text()
names = [
    "rotate",
    "fixed",
    "neverRotate",
    "slow",
    "rapidLoss",
    "freeCare",
    "tight",
    "three",
    "vol40",
    "practice",
    "unlimited",
]
data = {}
for f in sorted(raw.glob("?????.json")):
    obj = json.loads(f.read_text())
    seed = obj["config"]["seed"]
    data[seed] = {}
    for path in obj["result"]:
        key = path["c"]["name"]
        if key in names:
            data[seed][key] = [
                [
                    x["money"],
                    x["primary"],
                    [[p["j"], p["K"], int(p["access"]), p["R"], p["T"]] for p in x["choices"]],
                ]
                for x in path["probes"]
            ]
            assert all(p["tech"] for x in path["probes"] for p in x["choices"])
    assert len(data[seed]) == len(names)
assert len(data) == 12
with target.open("x") as out:
    out.write(template.replace("/*DATA*/", json.dumps(data, separators=(",", ":"))))
print(hashlib.sha256(target.read_bytes()).hexdigest())
