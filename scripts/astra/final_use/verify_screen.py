"""Reconstruct submitted requests and verify the aggregate without contacting a provider."""

import hashlib
import json
import sys
from pathlib import Path
from statistics import median

from scripts.swarm.firms import hosted
from scripts.swarm.firms.economy_run import CHEAP

from scripts.astra.final_use.model import RULES, questions
from scripts.astra.final_use.screen_run import LIMIT, MODELS


def verify(root):
    report = json.loads((root / "screen.json").read_text())
    ledger = hosted.Ledger(root / "ledger.jsonl", 1)
    assert report["ledger_usd"] == ledger.total() <= 1
    for name in MODELS:
        host = CHEAP[name]
        rows = [
            json.loads(line) for line in (root / name / "replies.jsonl").read_text().splitlines()
        ]
        replies = {r["request"]: r["reply"] for r in rows}
        assert len(rows) == len(replies) == 30
        correct = dict.fromkeys(("life", "unmatched", "plan"), 0)
        wrong = []
        for i, (family, q, target, options) in enumerate(questions()):
            schema = {
                "type": "object",
                "properties": {"answer": {"type": "string", "enum": options}},
                "required": ["answer"],
                "additionalProperties": False,
            }
            payload = {
                "messages": [{"role": "system", "content": RULES}, {"role": "user", "content": q}],
                "json_schema": schema,
            }
            req = hosted.body(host, payload) | {"max_tokens": LIMIT}
            key = json.dumps([req, f"g1-screen-v1:{name}:{i}"], sort_keys=True)
            r = replies.pop(hashlib.sha256(key.encode()).hexdigest())
            assert all(
                r["served"][f] == getattr(host, f)
                for f in ("model", "provider", "endpoint", "precision")
            )
            if r["finish"] == "stop" and json.loads(r["content"] or "null") == {"answer": target}:
                correct[family] += 1
            else:
                wrong.append((i, family, r["finish"]))
        assert not replies and correct == report[name]["counts"]
        assert (min(correct.values()) >= 9) == report[name]["pass"]
        print(
            name,
            correct,
            wrong,
            "median seconds",
            median(r["reply"]["seconds"] for r in rows),
            "sum prompt",
            sum(r["reply"]["prompt_tokens"] for r in rows),
            "retries",
            sum(len(r["reply"]["retries"]) for r in rows),
        )


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
