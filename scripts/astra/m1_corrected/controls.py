"""Generate compact offline controls with the same scoring path as the study."""

import json

from scripts.astra.m1.score import fixture

from .cases import plan
from .operator import evaluate


def controls():
    out = {"evidence": "SCRIPTED FIXTURES — NO MODEL CALLS"}
    for maker in ("plant_A", "assembly_firms"):
        questions = {}
        for x in plan("comprehension"):
            k = x["price"]
            margin = 8 - k if x["role"] == "buyer" else k - 1
            questions[x["id"]] = {"raw": json.dumps({"maker": maker, "per_order": margin})}
        out[maker] = evaluate("comprehension", questions)[1]["passed"]
    for name in ("perfect", "acquire", "reject"):
        answers = {x["id"]: {"raw": fixture(x, name)} for x in plan("study")}
        _, result = evaluate("study", answers)
        out[name] = {k: v["valid_difference"] for k, v in result["paired"].items()}
    return out


if __name__ == "__main__":
    print(json.dumps(controls(), indent=2))
