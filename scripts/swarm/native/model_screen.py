"""Which cheap models give the most for the money when told to think little? Plan and result: docs/plans/model_screen.md

python -m scripts.swarm.native.model_screen --spend-approved    # stops before $0.60; replies are cached, so a second run is free
"""

import argparse
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from statistics import mean, median

from scripts.paired_pilot import write_json
from scripts.swarm.firms import hosted
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native import problems
from scripts.swarm.native.works_probe import SAY, system

CHAINS, ROUNDS = 2, 3
HOSTS = {  # name: (model, endpoint)
    "deepseek41": ("deepseek/deepseek-v4.1-flash-1214", "relace/fp8"),
    "inkling2mini": ("thinkingmachines/inkling-2-mini", "primeintellect/flex"),
    "qwen4": ("qwen/qwen4-35b-a3b", "primeintellect/flex"),
    "nemotron35": ("nvidia/nemotron-3.5-lightning", "coreweave/bf16"),
    "solarmini": ("upstage/solar-mini-4-5", "upstage/zdr"),
    "mistral5nano": ("mistralai/mistral-5-nano", "mistral/zdr"),
    "gptoss120b": ("openai/gpt-oss-120b", "coreweave/fp4"),
    "glm53flash": ("z-ai/glm-5.3-flash", "wafer/us"),
    "museember": ("meta/muse-ember-1.1", "google-vertex/global"),
    "intellect4": ("prime-intellect/intellect-4", "primeintellect/mxfp8"),
    "mistral5flash": ("mistralai/mistral-5-flash", "mistral/zdr"),
    "haiku55": ("anthropic/claude-haiku-5.5", "anthropic"),
    "gpt6luna": ("openai/gpt-6-luna", "openai/flex"),
    "minimax31flash": ("minimax/minimax-m3.1-flash", "modelrun/fp4"),
}

NONE = {"deepseek41": HOSTS["deepseek41"], "qwen4": HOSTS["qwen4"], "nemotron35": HOSTS["nemotron35"], "inkling2mini": HOSTS["inkling2mini"], "solarmini": HOSTS["solarmini"], "hy41flash": ("tencent/hy4.1-flash", "deepinfra/fp4"),
        "gemma4": ("google/gemma-4-26b-a4b-it", "primeintellect/bf16"), "particle1": ("particle-ai/particle-1", "particle-ai/fp8"), "ling31flash": ("inclusionai/ling-3.1-flash", "antdigital/fp8")}  # fmt: skip


MORE = {"kimi31pro": ("moonshotai/kimi-k3.1-pro", "kt/mxfp4"), "sonnet56": ("anthropic/claude-sonnet-5.6", "anthropic"), "sol62": ("openai/gpt-6.2-sol", "openai"), "grok47": ("x-ai/grok-4.7", "xai"), "minimax4": ("minimax/minimax-m4", "fireworks"),
        "aion2": ("aion-labs/aion-2.0", "aion-labs"), "grok43": ("x-ai/grok-4.3", "xai/zdr")}  # fmt: skip


LOOSE = ("aion2",)  # those whose host cannot hold them to a form: they are asked for JSON, and the form stands at the end of the rules in any case
SPARES = {"kimi31pro": ("wafer/us",)}  # asked when the first host refuses or hangs: the same model at the same precision


def host(name, tag=None):
    """The host as it is listed today."""
    model, first = (HOSTS | NONE | MORE)[name]
    tag = tag or first
    with urllib.request.urlopen(f"https://openrouter.ai/api/v1/models/{model}/endpoints", timeout=30) as f:
        e = next(e for e in json.load(f)["data"]["endpoints"] if e["tag"] == tag)
    p = e["pricing"]
    return hosted.Host(model, tag, e["provider_name"], e.get("quantization") or "not stated", float(p["prompt"]) * 1e6, float(p["completion"]) * 1e6)


def spares(name):
    """The other hosts that may answer for this model."""
    first, more = host(name), [host(name, tag) for tag in SPARES.get(name, ())]
    for h in more:
        if h.precision != first.precision:
            raise ValueError(f"{name}: {h.endpoint} serves {h.precision}, and {first.endpoint} {first.precision}")
    return tuple(more)


class Brief(hr.cr.Talker):
    """A Talker whose model is told to think little."""

    def __init__(self, name, where, ledger, folder, effort="low"):
        self.effort = effort
        hr.cr.er.CHEAP[name] = where
        super().__init__(name, ledger, folder)

    def body(self, payload):
        got = super().body(payload)
        return {**got, "reasoning": {"enabled": False} if self.effort == "none" else {"effort": self.effort}, "max_tokens": 6000}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--spend-approved", action="store_true")
    parser.add_argument("--none", action="store_true", help="thinking switched off, for those that allow it")
    a = parser.parse_args()
    hosts, tail = (NONE, "-none") if a.none else (HOSTS, "")
    if not a.spend_approved:
        raise SystemExit("This may spend money: add --spend-approved")
    folder = hr.OUT / f"model-screen{tail}"
    folder.mkdir(parents=True, exist_ok=True)
    ledger = hosted.Ledger(folder / "ledger.jsonl", 0.30 if a.none else 0.60)
    where = {m: host(m) for m in hosts}
    talk = {m: Brief(m, where[m], ledger, folder / m, "none" if a.none else "low") for m in hosts}

    def chain(job):
        m, k, c = job
        best, code, last, rows = 0, "", "", []
        for r in range(1, ROUNDS + 1):
            user = f"Round {r} of {ROUNDS}." + (f"\n\nYour best program so far finds {best}:\n{code}" if best else "\n\nYou have no program yet.") + (f"\n\nYour last program: {last}" if last else "")
            t = time.time()
            try:
                got = talk[m]({"json_schema": SAY, "seed": f"screen:{k}:{c}:{r}", "messages": [{"role": "system", "content": system(k)}, {"role": "user", "content": user}]})
            except RuntimeError as e:
                rows.append({"stopped": str(e)[:160]})
                break
            t = time.time() - t
            try:
                x = json.loads(got["content"])
                n, wrong = problems.score(k, str(x["code"]))
            except (ValueError, KeyError, TypeError):
                x, n, wrong = {"code": ""}, 0, "your reply could not be read"
            rows.append({"found": n, "wrong": wrong, "tokens": got["tokens"], "cost": got["cost"], "seconds": round(t, 1), "code": x["code"]})
            last = f"{wrong}." if wrong else f"it found {n}."
            if n > best:
                best, code = n, x["code"]
        return {"model": m, "problem": k, "chain": c, "best": best, "rounds": rows}

    jobs = [(m, k, c) for c in range(CHAINS) for k in problems.PROBLEMS for m in hosts]
    with ThreadPoolExecutor(24) as pool:
        out = list(pool.map(chain, jobs))
    table = []
    for m in hosts:
        mine = [x for x in out if x["model"] == m]
        rs = [r for x in mine for r in x["rounds"] if "found" in r]
        way = [max(0, x["best"] - problems.PROBLEMS[x["problem"]]["low"]) / (problems.PROBLEMS[x["problem"]]["high"] - problems.PROBLEMS[x["problem"]]["low"]) for x in mine]
        table.append({"model": m, "listed": [where[m].price_in, where[m].price_out], "way_to_best_known": round(mean(way), 3), "best": {k: max(x["best"] for x in mine if x["problem"] == k) for k in problems.PROBLEMS},
                      "calls": len(rs), "held": sum(r["found"] > 0 for r in rs), "unread": sum(r["wrong"] == "your reply could not be read" for r in rs), "tokens": round(mean(r["tokens"] for r in rs)) if rs else None,
                      "dollars_per_1000_calls": round(1000 * mean(r["cost"] or 0 for r in rs), 3) if rs else None, "seconds": median(r["seconds"] for r in rs) if rs else None, "stopped": next((r["stopped"] for x in mine for r in x["rounds"] if "stopped" in r), None)})  # fmt: skip
    table.sort(key=lambda t: -t["way_to_best_known"])
    write_json(hr.ROOT / f"outputs/native/model_screen{tail.replace('-', '_')}.json", {"table": table, "chains": out})
    for t in table:
        print(*t.values(), sep=" | ")


if __name__ == "__main__":
    main()
