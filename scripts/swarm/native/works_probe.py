"""Can cheap models find better answers to the problems, step by step? Plan and result: docs/plans/native_works.md

python -m scripts.swarm.native.works_probe --spend-approved    # stops before $0.50; replies are cached, so a second run is free
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor

from scripts.paired_pilot import write_json
from scripts.swarm.firms import hosted
from scripts.swarm.firms import lasting_run as lr
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native import problems
from scripts.swarm.native.run import T, thing

MODELS, CHAINS, ROUNDS = ("qwen4", "minimax31flash", "inkling2mini"), 2, 5
SAY = thing(code=T, note=T)


def system(k):
    p = problems.PROBLEMS[k]
    return f"""You look for good answers to a problem by writing programs. Each answer is checked exactly; what counts is how many entries it has.

THE PROBLEM
{p["text"]}

A program is Python 3 with its standard library only, up to {problems.CODE} characters. It gets {problems.CPU} seconds of computing and 500 MB, no files and no network, and must print its answer as one JSON list on the last line.
A plain first try finds {p["low"]}. The most we know to have been found is {p["high"]}.

Answer with one JSON object: "code" is the whole program, "note" up to 200 characters to yourself for the next round."""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--spend-approved", action="store_true")
    parser.add_argument("--models", default=",".join(MODELS))
    parser.add_argument("--out", default="works_probe")
    args = parser.parse_args()
    models, folder = args.models.split(","), hr.OUT / args.out.replace("_", "-")
    if not args.spend_approved:
        raise SystemExit("This may spend money: add --spend-approved")
    hr.cr.er.CHEAP.setdefault("minimax31flash", lr.MINIMAX)
    folder.mkdir(parents=True, exist_ok=True)
    ledger = hosted.Ledger(folder / "ledger.jsonl", 0.50)
    talk = {m: hr.cr.Talker(m, ledger, folder / m) for m in models}

    def chain(job):
        m, k, c = job
        best, code, last, note, rows = 0, "", "", "", []
        for r in range(1, ROUNDS + 1):
            user = f"Round {r} of {ROUNDS}." + (f"\n\nYour best program so far finds {best}:\n{code}" if best else "\n\nYou have no program yet.") + (f"\n\nYour last program: {last}" if last else "") + (f"\n\nYour note: {note}" if note else "")
            try:
                got = talk[m]({"json_schema": SAY, "seed": f"works:{k}:{c}:{r}", "messages": [{"role": "system", "content": system(k)}, {"role": "user", "content": user}]})
            except RuntimeError as e:
                rows.append({"stopped": str(e)[:100]})
                break
            try:
                x = json.loads(got["content"])
                n, wrong = problems.score(k, str(x["code"]))
            except (ValueError, KeyError, TypeError):
                x, n, wrong = {"code": "", "note": note}, 0, "your reply could not be read"
            rows.append({"found": n, "wrong": wrong, "tokens": got["tokens"], "cost": got["cost"], "code": x["code"], "note": str(x.get("note", ""))[:200]})
            last, note = f"{wrong}." if wrong else f"it found {n}.", str(x.get("note", ""))[:200]
            if n > best:
                best, code = n, x["code"]
        return {"model": m, "problem": k, "chain": c, "best": best, "rounds": rows}

    jobs = [(m, k, c) for c in range(CHAINS) for k in problems.PROBLEMS for m in models]
    with ThreadPoolExecutor(8) as pool:  # they mostly wait for models; programs are held to seconds of computing, not of the clock
        out = list(pool.map(chain, jobs))
    write_json(hr.ROOT / f"outputs/native/{args.out}.json", out)
    for m in models:
        for k, p in problems.PROBLEMS.items():
            print(m, k, f"({p['low']} to {p['high']}):", *["/".join(str(r.get("found", "stopped")) for r in x["rounds"]) for x in out if (x["model"], x["problem"]) == (m, k)])
        rs = [r for x in out if x["model"] == m for r in x["rounds"] if "found" in r]
        print(m, f"{sum(r['found'] > 0 for r in rs)} of {len(rs)} programs held, {sum(r['tokens'] for r in rs) / max(1, len(rs)):.0f} tokens, ${sum(r['cost'] or 0 for r in rs):.3f}")


if __name__ == "__main__":
    main()
