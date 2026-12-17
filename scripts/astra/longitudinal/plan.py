"""Generate a modest exploratory panel. No GPU or distributed execution."""

import json
from pathlib import Path

jobs = []
for seed in range(94101, 94117):
    for name, end, entry, exit_at in [
        ("short", 160, 21, 101),
        ("medium", 1000, 21, 101),
        ("long", 10000, 21, 101),
        ("extended", 11000, 21, 1001),
        ("stable", 20000, 21, 10001),
        ("delayed", 20000, 9921, 10001),
        ("cycles", 9620, 21, 101),
        ("retain", 10000, 21, 101),
    ]:
        jobs.append(
            {
                "seed": seed,
                "case": name,
                "T": end,
                "entry": entry,
                "exit": exit_at,
                "repeat": name == "cycles",
                "arm": "retain" if name == "retain" else "remove",
            }
        )
    for risk in ["fixed", "rise", "surprise"]:
        jobs.append(
            {"seed": seed, "case": risk, "risk": risk, "T": 10000, "exit": 9001, "belief": 0.2}
        )
    for terminal in [True, False]:
        jobs.append(
            {
                "seed": seed,
                "case": "finite" if terminal else "rolling",
                "T": 160,
                "risk": "fixed",
                "belief": 0.2,
                "terminal": terminal,
            }
        )
    if seed <= 94108:
        for n in [8, 32, 128, 512]:
            for degree in [6, 3]:
                jobs.append(
                    {"seed": seed, "case": f"scale{n}d{degree}", "n": n, "degree": degree, "T": 320}
                )
    if seed <= 94104:
        jobs.append({"seed": seed, "case": "deep", "T": 100000})
jobs[0]["record"] = True
Path(__file__).with_name("panel.json").write_text(json.dumps(jobs, indent=1) + "\n")
