"""One-shot adapter. Only use after merge, reservation and account checks.
No credentials or network entry point in this module. Inject a single-call transport.
"""

import json
import math

from .choice import unique
from .pilot import decisions, gates, report
from .summary import summarize

MODEL = "thinkingmachines/inkling-2-mini"
ROUTE = "primeintellect/fp4"
CAP = 0.25
RESERVE = 0.01


def request(text):
    return {
        "model": MODEL,
        "messages": [{"role": "user", "content": text}],
        "temperature": 0,
        "max_tokens": 256,
        "provider": {
            "only": [ROUTE],
            "allow_fallbacks": False,
            "require_parameters": True,
            "max_price": {"prompt": 0.06, "completion": 0.24},
        },
        "usage": {"include": True},
    }


def run(root, send, *, merged_revision, available, route_verified, ids_clear):
    if not (merged_revision and route_verified and ids_clear):
        raise ValueError("Missing clearance")
    if (
        type(available) not in (int, float)
        or not math.isfinite(available)
        or available < 22 * RESERVE
    ):
        raise ValueError("Insufficient verified budget")
    folder = root / "permission-919000"
    folder.mkdir(mode=0o700)
    (folder / "revision").write_text(merged_revision)
    spent = 0.0

    def ask(n, text):
        nonlocal spent
        if spent + RESERVE > min(available, CAP):
            raise ValueError("Budget exhausted")
        payload = request(text)
        if len(json.dumps(payload)) > 4096:
            raise ValueError("Request oversized")
        # Persist an attempt before dispatch. Never repeat an ambiguous request.
        (folder / f"{n}.reserved").write_text(str(RESERVE))
        data = send(payload)
        (folder / f"{n}.raw").write_text(json.dumps(data))
        cost = data.get("usage", {}).get("cost")
        if type(cost) not in (int, float) or not 0 <= cost <= RESERVE:
            raise ValueError("Uncertain billing")
        spent += cost
        if (
            data.get("provider") != "PrimeIntellect"
            or data.get("model") != MODEL
            or data.get("error")
        ):
            raise ValueError("Route or response failure")
        (choice,) = data["choices"]
        if choice.get("finish_reason") != "stop" or choice.get("error"):
            raise ValueError("Incomplete response")
        raw = choice["message"]["content"]
        (folder / f"{n}.json").write_text(raw)
        return raw

    for n, text, key in gates():
        raw = ask(n, text)
        if json.loads(raw, object_pairs_hook=unique) != key:
            raise ValueError("Comprehension failure")
    for n, text, _ in decisions(folder):
        ask(n, text)
    return summarize(report(folder)), spent
