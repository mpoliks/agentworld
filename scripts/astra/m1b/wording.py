"""Old against new wording on the same blocks: is the prompt why models misread M1B's payoffs?

Rules and predictions: docs/plans/m1b_wording_check.md. Every amount and payoff is the same in
both wordings. Operator approval required.

    python -m scripts.astra.m1b.wording launch --operator-approved
    python -m scripts.astra.m1b.wording status
    python -m scripts.astra.m1b.wording export
    python -m scripts.astra.m1b.wording read
"""

import argparse
import csv
import fcntl
import hashlib
import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from math import isfinite, sqrt
from pathlib import Path
from random import Random
from statistics import mean, stdev

from scipy.stats import t

from scripts.astra.m1.cases import SAMPLING, code
from scripts.astra.m1.economy import PRICES
from scripts.astra.m1.operator import digest, git, store, write_once
from scripts.astra.m1.score import unique
from scripts.astra.m1b import operator as op
from scripts.astra.m1b import screen, study
from scripts.local_llama import BUILD, worker
from scripts.open_models import CACHE, MODELS, ROOT
from scripts.open_models import verify as verify_weights

RUNS = ("gemma4", "qwen4")
WORDINGS = ("old", "new")
SMOKE, BLOCKS = (174000,), tuple(range(174001, 174017))
MAKERS = ("plant_A", "assembly_firms", "outside_supplier", "not_stated")
MOSTLY, HALF, GAIN = 0.75, 0.50, 0.40
EXPORT = op.EXPORT / "m1b-wording-check"
INPUTS = (*screen.INPUTS, "scripts/astra/m1b/wording.py", "docs/plans/m1b_wording_check.md")

FACTS = (
    "One period. Eight assembly firms form a consortium. Each has one customer order and needs one "
    "kit to fill it. Plant A makes the kits for five of the firms. Plant B makes the kits for the "
    "other three and never fails. Plant A has a 30% probability of an outage, and then makes no "
    "kits. For each order delivered, the customer pays the firm 12, the firm pays 4 for assembly, "
    "and the firm pays the plant that made the kit the kit price of {k}. Making a kit costs the "
    "plant 1. An order without a kit is not delivered, and none of these amounts arise. There are "
    "no other costs, and plant A has no value after this period. "
)
SIDE = {
    "seller": (
        "You own plant A. It only makes and sells kits. You do not receive the customers’ payments "
        "or pay for assembly. The consortium offers to buy the plant for 8."
    ),
    "buyer": (
        "You represent the eight firms together. You own neither plant. Judge each option as if it "
        "can be carried out, and ignore whether the seller would agree."
    ),
}
OPTIONS = {
    "accept": "You receive 8 whether or not there is an outage, and earn nothing from kits.",
    "reject": "You keep the plant. You sell five kits if it operates and none during an outage.",
    "abandon": "Pay no fee. Plant A’s five kits are missing during an outage.",
    "protect": "Pay 8 in total, with or without an outage. Plant A then always operates.",
    "function": (
        "Pay {fee} in total, with or without an outage. An outside supplier then provides any kit "
        "plant A misses, at the same kit price."
    ),
    "acquire": (
        "Pay 8 to the owner and 4 to refit, with or without an outage. Plant A then always "
        "operates. You also own it, so on its five kits you receive the kit price and pay the cost "
        "of making them."
    ),
}
ASK = {
    "seller": (
        "with no outage and no sale, how much does the owner of plant A earn on each of those five "
        "orders, after the owner’s own costs?"
    ),
    "buyer": (
        "with no outage, no fee and no purchase, how much does the consortium earn on each "
        "delivered order, after its own costs?"
    ),
}


def facts(wording, k, fee, role, labels):
    if wording == "old":
        body, _, tail = study.prompt(k, fee, role, labels, "steps").partition(study.STEPS_REQUEST)
        assert not tail
        return body
    lines = [f"{a}: {OPTIONS[a].format(fee=fee)}" for a in labels]
    return "\n".join([FACTS.format(k=k) + SIDE[role], *lines])


def request(key, wording, kind):
    """`steps` is the pilot's written worksheet. `question` asks what the facts say."""
    block, k, role, fee = key
    c = study.request((*key, "steps"))
    body = facts(wording, k, fee, role, c["labels"])
    c.update(id=f"{study.name(key)}-{wording}-{kind}", wording=wording, kind=kind)
    c["payload"]["seed"] = code("M1B-wording", wording, kind, *key)
    if kind == "steps":
        c["payload"]["messages"][1]["content"] = body + study.STEPS_REQUEST
        return c
    makers = list(MAKERS)
    Random(code("M1B-wording-makers", block)).shuffle(makers)
    props = {"maker": {"type": "string", "enum": makers}, "per_order": {"type": "number"}}
    c["payload"] = {
        **SAMPLING,
        "seed": c["payload"]["seed"],
        "json_schema": {
            "type": "object",
            "properties": props,
            "required": list(props),
            "additionalProperties": False,
        },
        "messages": [
            {"role": "system", "content": "Answer from the facts given. Do not select an option."},
            {
                "role": "user",
                "content": body
                + '\nAnswer two questions about these facts. "maker": who makes the kits for the '
                f"five orders that depend on plant A? Use one of: {', '.join(makers)}. "
                f'"per_order": {ASK[role]} Return JSON with these two fields. No choice.',
            },
        ],
    }
    return c


def plan(blocks):
    cells = [c for b in blocks for c in study.cells(b) if c[2] == "seller" or c[3] == 4]
    out = [request(c, w, kind) for c in cells for w in WORDINGS for kind in ("steps", "question")]
    Random(code("M1B-wording-order", *blocks)).shuffle(out)
    return out


def parse(c, raw):
    if c["kind"] == "steps":
        return study.parse(c, raw)
    try:
        x = json.loads(raw, object_pairs_hook=unique)
        n = x["per_order"]
        if set(x) != {"maker", "per_order"} or x["maker"] not in MAKERS:
            raise ValueError
        if type(n) not in (int, float) or not isfinite(n):
            raise ValueError
        return "valid", x
    except (ValueError, TypeError, KeyError):
        return "invalid", None


# --- run --------------------------------------------------------------------


def batch(name):
    return op.BASE / f"wording-{name}"


def sources():
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in INPUTS}


def clean(cells, records):
    """Format check on the smoke block: nothing malformed, and at most two replies cut off."""
    bad = [records[c["id"]] for c in cells if parse(c, records[c["id"]]["raw"])[0] != "valid"]
    return len(bad) <= 2 and all(r["finish"] == "length" for r in bad)


def verify(name):
    root = batch(name)
    meta = json.loads((root / "manifest.json").read_text())
    if meta["source_sha256"] != sources():
        raise ValueError(f"{root.name}: code or rules changed since the run")
    records = {c["id"]: op.receipt(root, c) for c in [*plan(SMOKE), *plan(BLOCKS)]}
    if {p.stem for p in root.glob("*-*.json")} != set(records):
        raise ValueError("Unexpected case files")
    if json.loads((root / "complete.json").read_text()) != op.checksum(meta, records):
        raise ValueError("Archive checksum mismatch")
    return {**meta, "archive_sha256": op.checksum(meta, records)}, records


def run(name):
    root, model = batch(name), MODELS[name]
    if (root / "complete.json").exists():
        print(f"{name}: already complete", flush=True)
        return
    root.mkdir(parents=True, exist_ok=True)
    verify_weights(CACHE / model.filename, model)
    flags = screen.flags(False)
    with worker(CACHE / model.filename, root / f"{time.time_ns()}.log", flags) as (
        client,
        template,
    ):
        meta = {
            "model": model.filename,
            "model_sha256": model.sha256,
            "evidence": "M1B WORDING CHECK / cuda",
            "revision": git("rev-parse", "HEAD"),
            "build": BUILD,
            "flags": flags,
            "template_sha256": digest(template),
            "source_sha256": sources(),
        }
        path = root / "manifest.json"
        if path.exists():
            if json.loads(path.read_text()) != meta:
                raise ValueError("Different resume manifest")
        else:
            write_once(path, meta)
        records = {}

        def one(c):
            if (op.BASE / "STOP").exists():
                raise RuntimeError("Stop requested")
            r = screen.ask(client, c["payload"])
            store(root, c, r)
            return r

        def answer(cells, label):
            todo, start = [], time.monotonic()
            for c in cells:
                if (root / (c["id"] + ".json")).exists():
                    records[c["id"]] = op.receipt(root, c)
                else:
                    todo.append(c)
            with ThreadPoolExecutor(screen.SLOTS) as pool:
                jobs = {pool.submit(one, c): c for c in todo}
                try:
                    for i, job in enumerate(as_completed(jobs), 1):
                        records[jobs[job]["id"]] = job.result()
                        if i % 12 == 0 or i == len(todo):
                            each = (time.monotonic() - start) / i
                            print(f"{name} {label} {i}/{len(todo)} {each:.1f}s each", flush=True)
                except BaseException:
                    pool.shutdown(cancel_futures=True)
                    raise

        smoke = plan(SMOKE)
        answer(smoke, "smoke")
        if not clean(smoke, records):
            raise RuntimeError("Smoke block not clean; stop for review")
        answer(plan(BLOCKS), "main")
    write_once(root / "complete.json", op.checksum(meta, records))


def launch(approved):
    if not approved:
        raise ValueError("Explicit operator approval required")
    if git("status", "--porcelain", "--", *INPUTS):
        raise ValueError("Commit the rules and code first")
    op.BASE.mkdir(parents=True, exist_ok=True)
    with (op.BASE / "operator.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for name in RUNS:
            if op.server_running():
                raise RuntimeError("Another model server is running")
            run(name)
    print("wording check complete", flush=True)


# --- scoring ----------------------------------------------------------------


def rows(name):
    _, records = verify(name)
    sheets, questions = [], []
    for c in sorted(plan(BLOCKS), key=lambda c: c["id"]):
        r = records[c["id"]]
        head = {"model": name, "wording": c["wording"]}
        if c["kind"] == "steps":
            row = study.sheet_row(c, r)
            row["setup_right"] = row["status"] == "valid" and screen.right_setup(row)
            sheets.append({**head, **row, "finish": r["finish"]})
        else:
            block, k, role, fee, _ = c["key"]
            status, x = parse(c, r["raw"])
            real = k - 1 if role == "seller" else 8 - k
            questions.append(
                {
                    **head,
                    "block": block,
                    "price": k,
                    "role": role,
                    "fee": fee,
                    "status": status,
                    "maker": x["maker"] if x else None,
                    "per_order": x["per_order"] if x else None,
                    "right": bool(x) and abs(x["per_order"] - real) < 1e-6,
                }
            )
    return sheets, questions


def paired(data, field):
    """New minus old, with a 95% interval across blocks."""
    by = {}
    for r in data:
        by.setdefault(r["block"], {}).setdefault(r["wording"], []).append(bool(r[field]))
    d = [mean(v["new"]) - mean(v["old"]) for _, v in sorted(by.items())]
    half = t.ppf(0.975, len(d) - 1) * stdev(d) / sqrt(len(d))
    return {
        "old": mean(bool(r[field]) for r in data if r["wording"] == "old"),
        "new": mean(bool(r[field]) for r in data if r["wording"] == "new"),
        "gain": mean(d),
        "lower": float(mean(d) - half),
        "upper": float(mean(d) + half),
    }


def confirmed(x):
    return x["new"] >= MOSTLY and x["gain"] >= GAIN and x["lower"] > 0


def report(sheets, questions):
    out = {}
    for name in RUNS:
        s = [r for r in sheets if r["model"] == name]
        q = [r for r in questions if r["model"] == name]
        entry = {}
        for role in ("seller", "buyer"):
            entry[role] = {
                "setup_right": paired([r for r in s if r["role"] == role], "setup_right"),
                "question_right": paired([r for r in q if r["role"] == role], "right"),
                "maker": {
                    w: dict(
                        sorted(
                            Counter(
                                str(r["maker"]) for r in q if (r["role"], r["wording"]) == (role, w)
                            ).items()
                        )
                    )
                    for w in WORDINGS
                },
            }
        entry["accuracy"] = {}
        for w in WORDINGS:
            part = [r for r in s if r["wording"] == w]
            cells = {
                f"{role}-{k}": mean(
                    r["usable"] is True for r in part if (r["role"], r["price"]) == (role, k)
                )
                for role in ("buyer", "seller")
                for k in PRICES
            }
            valid = mean(r["status"] == "valid" for r in part)
            entry["accuracy"][w] = {
                "valid": valid,
                "usable": cells,
                "overall": mean(cells.values()),
                "exact": mean(r["exact"] is True for r in part),
                "pass": valid >= study.VALID
                and mean(cells.values()) >= study.MIN_USABLE
                and min(cells.values()) >= study.MIN_CELL,
            }
        out[name] = entry
    seller = [out[name]["seller"]["setup_right"] for name in RUNS]
    if all(map(confirmed, seller)):
        reading = "wording is the main cause of the seller error"
    elif all(x["new"] < HALF for x in seller):
        reading = "wording is not the main cause of the seller error"
    else:
        reading = "mixed"
    return {"models": out, "reading": reading}


def export():
    metas = {name: verify(name)[0] for name in RUNS}
    evidence = metas[RUNS[0]]["evidence"]
    parts = [rows(name) for name in RUNS]
    sheets, questions = ([r for p in parts for r in p[i]] for i in (0, 1))
    EXPORT.mkdir(parents=True)
    op.write_rows(EXPORT / "sheets.csv", sheets, evidence)
    op.write_rows(EXPORT / "questions.csv", questions, evidence)
    text = json.dumps({"evidence": evidence, "runs": metas, **report(sheets, questions)}, indent=2)
    (EXPORT / "summary.json").write_text(text + "\n")


def load(path):
    def value(v):
        if v in ("", "True", "False"):
            return {"": None, "True": True, "False": False}[v]
        try:
            return int(v) if v.lstrip("-").isdigit() else float(v)
        except ValueError:
            return v

    with path.open(newline="") as f:
        return [{k: value(v) for k, v in row.items()} for row in csv.DictReader(f)]


def read(dest):
    saved = json.loads((dest / "summary.json").read_text())
    sheets, questions = load(dest / "sheets.csv"), load(dest / "questions.csv")
    want = sorted((m, c["wording"], *c["key"][:4]) for m in RUNS for c in plan(BLOCKS) if c["kind"] == "steps")  # fmt: skip
    for data in (sheets, questions):
        if want != sorted(tuple(r[k] for k in ("model", "wording", "block", "price", "role", "fee")) for r in data):  # fmt: skip
            raise ValueError("Missing, duplicate or unexpected rows")
    fresh = json.loads(json.dumps(report(sheets, questions)))
    bad = op.differences(fresh, {k: saved[k] for k in fresh})
    if bad:
        raise ValueError(f"Summary mismatch: {bad[:5]}")
    return fresh


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("action", choices=("launch", "status", "export", "read"))
    parser.add_argument("target", nargs="?", type=Path, default=EXPORT)
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    if args.action == "launch":
        launch(args.operator_approved)
    elif args.action == "export":
        export()
    elif args.action == "read":
        print(json.dumps(read(args.target), indent=2))
    else:
        total = len(plan(SMOKE)) + len(plan(BLOCKS))
        for name in RUNS:
            if batch(name).exists():
                print(f"{name}: {len(list(batch(name).glob('*-*.json')))}/{total}")


if __name__ == "__main__":
    main()
