"""Runs the six-agent firm economy on hosted models. Exploratory. Plan: docs/plans/firm_society.md

python -m scripts.swarm.firms.society_run --run --seed 1 --days 12 --spend-approved
python -m scripts.swarm.firms.society_run --read --seed 1      # the transcript as text
"""

import argparse
import copy
import json
import random
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

from scripts.open_models import ROOT
from scripts.paired_pilot import write_json
from scripts.swarm.firms import hosted
from scripts.swarm.firms.society import ASK_WHO, FIRMS, TIMES, WHO, World, money, reply_schema

OUT = ROOT / ".agentworld/runs/firms/society"
SOURCES = ("docs/plans/firm_society.md", "scripts/swarm/firms")
CAP = 4.0  # dollars, over all runs in this folder
MODELS = ("intellect4", "haiku55", "glm53flash", "mistral5flash", "inkling2mini", "gptoss120b")


class Talker(hosted.Asker):
    """The hosted client with this game's nested reply format, sent as it is."""

    def body(self, payload):
        flat = {**payload, "json_schema": {"properties": {}}}
        sent = hosted.body(self.host, flat)
        schema = payload["json_schema"]
        sent["messages"] = copy.deepcopy(payload["messages"])
        sent["messages"][0]["content"] += (
            f"\n\nReply with only one JSON object that matches this schema: {json.dumps(schema)}"
        )
        sent["response_format"]["json_schema"]["schema"] = schema
        return sent

    def tidy(self, raw, schema):
        text = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
        try:
            said = json.loads(text)
        except ValueError:
            return ""
        return json.dumps(said) if isinstance(said, dict) and set(schema["required"]) <= set(said) else ""


def seats(seed):
    order = list(MODELS)
    random.Random(f"society:seats:{seed}").shuffle(order)
    return dict(zip(FIRMS, order, strict=True))


def play(seed, days, asks, save=lambda _: None):
    """asks: firm -> function from a request to a reply."""
    w, turns = World(seed), []

    def ask(firm, system, user, schema):
        got = asks[firm]({"json_schema": schema, "seed": f"{seed}:{w.turn}:{firm}",
                          "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})  # fmt: skip
        try:
            said = json.loads(got["content"])
        except ValueError:
            said = None
        return said, got

    def everyone(job):
        with ThreadPoolExecutor(len(FIRMS)) as pool:
            return dict(zip(FIRMS, pool.map(job, FIRMS), strict=True))

    for firm, (said, _) in everyone(lambda f: ask(f, w.rules(f), ASK_WHO, WHO)).items():
        if said:
            w.identity[firm] = f"{str(said['name'])[:60]}. {str(said['identity'])[:1500]}"
    for _ in range(days * len(TIMES)):
        views = {f: w.view(f) for f in FIRMS}
        got = everyone(lambda f, views=views: ask(f, w.rules(f), views[f], reply_schema(f)))
        order = list(FIRMS)
        w.rng.shuffle(order)  # who goes first when two want the same thing
        for firm in order:
            said, reply = got[firm]
            if said is None:
                w.note("unreadable", firm=firm)
                w.tell(firm, "Your last reply could not be read, so nothing in it happened.")
            else:
                w.act(firm, said)
            turns.append({"day": w.day, "time": TIMES[w.time], "firm": firm, "said": said, "memory": w.memory[firm],
                          **{k: reply.get(k) for k in ("reasoning", "tokens", "prompt_tokens", "cost", "finish")}})  # fmt: skip
        w.step()
        save({"seed": seed, "days": days, "identity": w.identity, "log": w.log, "turns": turns})
    return w, turns


def run(seed, days, approved):
    if not approved:
        raise SystemExit("This spends money: add --spend-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    folder = OUT / f"s{seed}"
    with hosted.alone(OUT):
        folder.mkdir(parents=True, exist_ok=True)
        ledger = hosted.Ledger(OUT / "ledger.jsonl", CAP)
        who = seats(seed)
        asks = {f: Talker(m, ledger, folder / m) for f, m in who.items()}

        def save(state):
            write_json(folder / "game.json", {"commit": commit, "seats": who, **state})
            log = state["log"]
            print(f"{time.strftime('%T')} {len(state['turns']) // 6} turns, ${ledger.total():.3f}, "
                  f"{sum(r['kind'] == 'message' for r in log)} messages, {sum(r['kind'] == 'deal' for r in log)} deals",
                  flush=True)  # fmt: skip

        play(seed, days, asks, save)
    print("SOCIETY DONE", flush=True)


def lines(game):
    w = World(game["seed"])
    out = [f"{f} is run by {m}: {game['identity'][f]}" for f, m in game["seats"].items()]
    for r in game["log"]:
        when, k = f"D{r['day']} {r['time'][:3]}", r["kind"]
        if k == "message":
            text = f"{r['from']} -> {r['to']}: {r['text']}"
        elif k in ("offer", "deal", "cancelled", "missed"):
            d = r["deal"]
            text = (f"[{k} {r['number']}] {d['from']} gives {w.words(d['give'])} / {d['to']} gives {w.words(d['get'])}"
                    f" x{d['days']}d {r.get('why', '')}")  # fmt: skip
        elif k == "payment":
            text = f"[payment] {r['from']}'s {r['from_account']} -> {r['to']}'s {r['to_account']}: {money(r['amount'])}"
        elif k in ("made", "delivery"):
            continue
        else:
            text = f"[{k}] " + json.dumps({a: b for a, b in r.items() if a not in ("day", "time", "kind")})
        out.append(f"{when} {text}")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--run", action="store_true")
    action.add_argument("--read", action="store_true")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--days", type=int, default=12)
    parser.add_argument("--spend-approved", action="store_true")
    args = parser.parse_args()
    if args.run:
        run(args.seed, args.days, args.spend_approved)
    else:
        print("\n".join(lines(json.loads((OUT / f"s{args.seed}" / "game.json").read_text()))))


if __name__ == "__main__":
    main()
