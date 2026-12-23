"""Runs the scalable firm economy on cheap hosted models. Exploratory. Plan: docs/plans/firm_scale.md

python -m scripts.swarm.firms.economy_run --run rotation staffed large --spend-approved
python -m scripts.swarm.firms.economy_run --report
python -m scripts.swarm.firms.economy_run --read rotation-0
"""

import argparse
import json
import subprocess
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

from scripts.open_models import ROOT
from scripts.paired_pilot import write_json
from scripts.swarm.firms import hosted
from scripts.swarm.firms.economy import TIMES, Economy, money
from scripts.swarm.firms.hosted import Host
from scripts.swarm.firms.society import WHO
from scripts.swarm.firms.society_run import Talker as Nested

OUT = ROOT / ".agentworld/runs/firms/economy"
SOURCES = ("docs/plans/firm_scale.md", "scripts/swarm/firms")
CAP, DAYS, SEED, LIMIT = 5.0, 12, 1, 8000
CHEAP = {
    "gemma4": Host("google/gemma-4-26b-a4b-it", "inworld/us", "Inworld", "not stated", 0.0455, 0.221),
    "qwen4": Host("qwen/qwen4-35b-a3b", "primeintellect/fp8", "PrimeIntellect", "fp8", 0.06, 0.36),
    "gptoss120b": Host("openai/gpt-oss-120b", "deepinfra/bf16", "DeepInfra", "bf16", 0.037, 0.17),
    "inkling2mini": Host("thinkingmachines/inkling-2-mini", "primeintellect/fp4", "PrimeIntellect", "fp4", 0.06, 0.24),
    "nemotron35": Host("nvidia/nemotron-3.5-lightning", "coreweave/bf16", "CoreWeave", "bf16", 0.05, 0.16),
    "mistral5nano": Host("mistralai/mistral-5-nano", "mistral/zdr", "Mistral", "not stated", 0.0525, 0.15),
    "solarmini": Host("upstage/solar-mini-4-5", "upstage/zdr", "Upstage", "not stated", 0.03, 0.12),
    "granite42": Host("ibm-granite/granite-4.2-8b", "coreweave/bf16", "CoreWeave", "bf16", 0.06, 0.15),
    "gptoss20b": Host("openai/gpt-oss-20b", "deepinfra/bf16", "DeepInfra", "bf16", 0.03, 0.14),
    "deepseek41": Host("deepseek/deepseek-v4.1-flash-1214", "morph/fp8", "Morph", "fp8", 0.047, 0.176),
}  # fmt: skip
SIX = ("gemma4", "qwen4", "gptoss120b", "inkling2mini", "deepseek41", "mistral5nano")
STUDY = {  # name: (layers, staffed, how far the models are shifted along the seats)
    **{f"rotation-{i}": (2, False, i) for i in range(6)},
    "staffed-0": (2, True, 0),
    "staffed-1": (2, True, 1),
    "large-0": (6, False, 0),
}
BOTH = {"both-0": (6, True, 0)}  # 18 firms, 60 agents; its own folder and spending stop, so that it can run alongside
STUDY |= BOTH
BOTH_OUT, BOTH_CAP = OUT.with_name("economy-both"), 4.0


def folder_of(name):
    return (BOTH_OUT if name in BOTH else OUT) / name


ASK_WHO = """Before the first day: decide who you are. Choose a personal name, and describe in your own words your character, how you like to do business and what you care about, in at most 80 words. This will be shown to you every turn. The others will not see it."""


class Talker(Nested):
    def __init__(self, name, ledger, folder, **more):
        super().__init__(name, ledger, folder, host=CHEAP[name], **more)

    def body(self, payload):
        return {**super().body(payload), "max_tokens": LIMIT}


def seats(world, shift):
    """Models take turns along the seats, so that over six shifts each sits everywhere once."""
    return {p: SIX[(i + shift) % len(SIX)] for i, p in enumerate(world.home)}


def play(world, days, asks, save=lambda _: None, workers=24):
    """asks: person -> function from a request to a reply."""
    w, turns = world, []

    def ask(person, system, user, schema):
        got = asks[person]({"json_schema": schema, "seed": f"{w.seed}:{w.turn}:{person}",
                            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})  # fmt: skip
        try:
            said = json.loads(got["content"])
        except ValueError:
            said = None
        return said, got

    with ThreadPoolExecutor(workers) as pool:

        def everyone(job):
            who = w.people()
            return dict(zip(who, pool.map(job, who), strict=True))

        for p, (said, _) in everyone(lambda p: ask(p, w.rules(p), ASK_WHO, WHO)).items():
            if said:
                w.identity[p] = f"{str(said['name'])[:60]}. {str(said['identity'])[:800]}"
        for _ in range(days * len(TIMES)):
            views = {p: w.view(p) for p in w.people()}
            got = everyone(lambda p, views=views: ask(p, w.rules(p), views[p], w.schema(p)))
            order = list(got)
            w.rng.shuffle(order)
            for p in order:
                said, reply = got[p]
                if said is None:
                    w.note("unreadable", by=p)
                    w.tell(p, "Your last reply could not be read, so nothing in it happened.")
                else:
                    w.act(p, said)
                turns.append({"day": w.day, "time": TIMES[w.time], "person": p, "memory": w.memory[p],
                              **{k: reply.get(k) for k in ("reasoning", "tokens", "prompt_tokens", "cost", "finish")}})  # fmt: skip
            w.step()
            save({"identity": w.identity, "log": w.log, "turns": turns})
            if not w.people():
                break
    return w, turns


def game(name, ledger, commit=None, days=DAYS):
    layers, staffed, shift = STUDY[name]
    w, folder = Economy(SEED, layers, staffed), folder_of(name)
    who = seats(w, shift)
    talkers = {m: Talker(m, ledger, folder / m) for m in SIX}

    def save(state):
        write_json(folder / "game.json", {"name": name, "commit": commit, "layers": layers, "staffed": staffed, "days": days,
                                          "home": w.home, "seats": who, **state})  # fmt: skip
        kinds = Counter(r["kind"] for r in state["log"])
        print(f"{time.strftime('%T')} {name} day {w.day} {TIMES[w.time]}: {kinds['message']} messages, {kinds['deal']} "
              f"deals, {kinds['closed']} closed; ${ledger.total():.2f} so far", flush=True)  # fmt: skip

    play(w, days, {p: talkers[m] for p, m in who.items()}, save, workers=48 if name in BOTH else 24)
    print(f"GAME DONE {name}", flush=True)
    return {"done": True}


def run(groups, approved):
    if not approved:
        raise SystemExit("This spends money: add --spend-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    names = [n for n in STUDY if n in groups or n.split("-")[0] in groups]
    both = set(names) <= set(BOTH)
    if not both and set(names) & set(BOTH):
        raise SystemExit("Launch the game with both dials on its own")
    out = BOTH_OUT if both else OUT
    with hosted.alone(out):
        ledger = hosted.Ledger(out / "ledger.jsonl", BOTH_CAP if both else CAP)
        for wait in (30, 120, 0):  # a provider's bad spell stops a game; its replies are kept, so it carries on
            got = hosted.each(names, lambda n: game(n, ledger, commit))
            names = [n for n in names if "stopped" in got[n]]
            if not names:
                break
            time.sleep(wait)
        print("ALL DONE, unfinished:", names, flush=True)


def trial():
    """One question about identity and one opening turn for every candidate model. Not part of any result."""
    w = Economy(99, 2, True)
    with hosted.alone(OUT):
        ledger = hosted.Ledger(OUT / "ledger.jsonl", CAP)

        def one(name):
            ask, out = Talker(name, ledger, OUT / "trial" / name), []
            for p in ("Cobalt buyer", "Elm boss", "Birch seller"):
                for user, schema in ((Economy(99, 2, True).view(p), w.schema(p)),):
                    out.append(ask({"json_schema": schema, "seed": p, "messages": [
                        {"role": "system", "content": w.rules(p)}, {"role": "user", "content": user}]}))  # fmt: skip
            return out

        for name, got in hosted.each(list(CHEAP), one).items():
            for r in got if isinstance(got, list) else []:
                print(name, r["tokens"], r["finish"], f"{r['seconds']}s ${r['cost']:.5f}", r["raw"][:330].replace("\n", " "))
        print(f"${ledger.total():.4f} counted")


# ------------------------------------------------------------------------- reading
def measures(g):
    """What happened, in numbers that can be compared between sizes."""
    log = g["log"]
    kind = {f.name: f.kind for f in Economy(SEED, g["layers"], g["staffed"]).firms.values()}
    books = [r for r in log if r["kind"] == "books"][-1]
    n = Counter(r["kind"] for r in log)
    value = {f: (b["cash"] + 250 * b["parts"] + 400 * b["goods"]) / 100 for f, b in books["firms"].items()}
    start = {"supplier": 140, "maker": 172, "shop": 168}
    layer = defaultdict(list)
    for f, v in value.items():
        layer[kind[f]].append(v - start[kind[f]])
    paid = defaultdict(list)  # price per unit in simple sales
    for r in log:
        if r["kind"] in ("deal", "delivery"):
            for goods, back in ((r["deal"]["give"], r["deal"]["get"]), (r["deal"]["get"], r["deal"]["give"])):
                for k in ("parts", "goods"):
                    if goods[k] and back["money"] and not goods["money"] and not goods["goods" if k == "parts" else "parts"]:
                        paid[k].append(back["money"] / 100 / goods[k])
    prices = [s["price"] / 100 for r in log if r["kind"] == "sales" for s in r["shops"].values()]
    inside = sum(r["kind"] == "message" and r["to"] != "everyone"
                 and g["home"].get(r["to"], r["to"]) == g["home"][r["from"]] for r in log)  # fmt: skip
    return {
        "people": len(g["home"]), "messages": n["message"], "inside_the_firm": inside, "deals": n["deal"],
        "deliveries": n["delivery"], "missed": n["missed"], "refused": n["refused"], "unreadable": n["unreadable"],
        "closed": [r["firm"] for r in log if r["kind"] == "closed"],
        "gain_by_layer": {k: round(mean(v), 1) for k, v in layer.items()},
        "gain": {f: round(v - start[kind[f]], 1) for f, v in value.items()},
        "part_price": round(mean(paid["parts"]), 2) if paid["parts"] else None,
        "goods_price": round(mean(paid["goods"]), 2) if paid["goods"] else None,
        "shop_price": [round(min(prices), 2), round(mean(prices), 2), round(max(prices), 2)],
        "sold": sum(s["sold"] for r in log if r["kind"] == "sales" for s in r["shops"].values()),
        "payments": [(r["by"], r["source"], r["to"], r["amount"] / 100) for r in log if r["kind"] == "payment"],
        "share_trades": n["shares"], "dividends": n["dividend"], "takeovers": n["control"], "job_moves": n["job"],
        "cost": round(sum(t["cost"] or 0 for t in g["turns"]), 3),
        "days": max(r["day"] for r in log),
    }  # fmt: skip


def lines(g):
    words = Economy(SEED, 1).words
    out = [f"{p} is {g['seats'][p]}: {i}" for p, i in g["identity"].items()]
    for r in g["log"]:
        k = r["kind"]
        if k == "message":
            text = f"{r['from']} -> {r['to']}: {r['text']}"
        elif k in ("offer", "deal", "missed", "cancelled"):
            d = r["deal"]
            text = f"[{k} {r['number']}] {d['from']} gives {words(d['give'])} / {d['to']} gives {words(d['get'])} x{d['days']} {r.get('why', '')}"
        elif k == "payment":
            text = f"[payment] {r['by']} from {r['source']} to {r['to']}: {money(r['amount'])}"
        elif k in ("made", "delivery"):
            continue
        else:
            text = f"[{k}] " + json.dumps({a: b for a, b in r.items() if a not in ("day", "time", "kind")})
        out.append(f"D{r['day']} {r['time'][:3]} {text}")
    return out


def load(name):
    return json.loads((folder_of(name) / "game.json").read_text())


def report():
    out = {n: measures(load(n)) for n in STUDY if (folder_of(n) / "game.json").exists()}
    seats_, models = defaultdict(list), defaultdict(list)
    for n, m in out.items():
        if n.startswith("rotation"):
            who = load(n)["seats"]
            for f, gain in m["gain"].items():
                seats_[f].append(gain)
                models[who[f"{f} boss"]].append(gain)
    return {"games": out, "rotation_by_seat": dict(seats_), "rotation_by_model": dict(models)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--run", nargs="+", choices=[*STUDY, "rotation", "staffed", "large", "both"])
    action.add_argument("--trial", action="store_true")
    action.add_argument("--report", action="store_true")
    action.add_argument("--read", choices=STUDY)
    parser.add_argument("--spend-approved", action="store_true")
    args = parser.parse_args()
    if args.run:
        run(args.run, args.spend_approved)
    elif args.trial:
        trial()
    elif args.report:
        print(json.dumps(report(), indent=1))
    else:
        print("\n".join(lines(load(args.read))))


if __name__ == "__main__":
    main()
