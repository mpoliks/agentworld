"""One-factor and targeted interaction menu. Use fresh seed blocks."""

import json
from pathlib import Path

menu = []


def add(name, **kw):
    menu.append({"name": name, **kw})


add("rotate")
add("fixed", strategy="fixed")
for origin in ["never", "rewire", "random"]:
    add(origin, origin=origin, strategy="fixed")
    add(origin + "Rotate", origin=origin)
for name, value, key in [
    ("slow", 0.01, "rate"),
    ("fast", 0.1, "rate"),
    ("cheap", 0, "cost"),
    ("expensive", 8, "cost"),
    ("noLoss", 0, "loss"),
    ("rapidLoss", 0.02, "loss"),
    ("freeCare", 0, "preserve"),
    ("care", 0.005, "preserve"),
    ("costlyCare", 0.05, "preserve"),
    ("frequent", 25, "period"),
    ("rare", 250, "period"),
    ("one", 1, "size"),
    ("three", 3, "size"),
    ("four", 4, "size"),
    ("blind", True, "blind"),
    ("portable", True, "transfer"),
    ("tight", 0.04, "refill"),
    ("slack", 0.3, "refill"),
]:
    add(name, **{key: value})
for p in [0, 0.2, 0.4, 0.8]:
    add("vol" + str(int(100 * p)), strategy="voluntary", p=p)
add("forcedThird", strategy="add", p=0)
for label, options in [
    ("unlimited", {"cap": 100000, "refill": 100000}),
    ("freeze", {"rate": 0}),
    ("noLoss", {"loss": 0}),
    ("portable", {"transfer": True}),
    ("freeCare", {"preserve": 0}),
    ("blind", {"blind": True}),
]:
    if not any(r["name"] == label for r in menu):
        add(label, **options)
    add(label + "Fixed", strategy="fixed", **options)
add("practice", strategy="practice", cap=100000, refill=100000)
add("frozenPractice", strategy="practice", rate=0, cap=100000, refill=100000)
add("freezeFixedUnlimited", strategy="fixed", rate=0, cap=100000, refill=100000)
add("freezeRotateUnlimited", rate=0, cap=100000, refill=100000)
assert len(menu) == len({r["name"] for r in menu})
for name, seeds in [("bench", [99199]), ("pilot", range(99201, 99213))]:
    jobs = [
        {
            "seed": i,
            "menu": menu,
            "capture": ["fixed", "rotate", "practice", "unlimitedFixed", "vol40"],
            **({"record": True} if i in (99199, 99201) else {}),
        }
        for i in seeds
    ]
    Path(__file__).with_name(name + ".json").write_text(
        json.dumps(jobs, separators=(",", ":")) + "\n"
    )
print(len(menu))
