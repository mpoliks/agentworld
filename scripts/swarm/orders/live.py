"""Models play the small game (docs/plans/orders.md).

    python -m scripts.swarm.orders.live --stage pilot --dry                       # how many answers, and what they may cost; asks nobody
    python -m scripts.swarm.orders.live --stage pilot --cap 1 --spend-approved     # asks models, up to that many dollars in all
    python -m scripts.swarm.orders.live --stage pilot --read                      # what the games come to

One model sits at all four seats of a game, each seat with its own page and its own note. Every reply is kept, so a run that
stops goes on from there without asking anything twice. If nobody answers, the game stops: a silence is a fault of the line.
"""

import argparse
import json
import random
import re
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

from scripts.open_models import ROOT
from scripts.swarm.firms import hosted
from scripts.swarm.orders import page, reading
from scripts.swarm.orders.game import BUYER, EVERYBODY, HELPERS, Game
from scripts.swarm.orders.players import Buyer, Helper, better
from scripts.swarm.transition import live as before

OUT = ROOT / ".agentworld/runs/orders"
SOURCES = ("scripts/swarm/orders", "docs/plans/orders.md", "scripts/swarm/firms/hosted.py", "scripts/swarm/transition/live.py", "scripts/swarm/transition/wording.py")
STAGES = {"pilot": (("intellect4",), (92, 93)), "study": (("intellect4", "gpt6luna"), tuple(range(101, 107)))}  # models, histories
REPLY = 12000  # tokens that an answer may take, thinking included
UNREAD, SAMPLE = 0.05, 40  # so many answers may be unreadable; and so many deals are read by somebody who does not know the version


def acts(reply):
    """(thoughts, acts, note), or None if that cannot be read. To do nothing is a choice, and has to be said in the right form."""
    try:
        a = json.loads(reply["content"])
        if not isinstance(a["acts"], list) or not all(isinstance(x, dict) and str(x.get("do", "")).strip() for x in a["acts"]):
            return None
        return str(a.get("think", "")), a["acts"], str(a.get("note", ""))
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


class Table:
    """One game, with somebody to ask."""

    def __init__(self, ask, seed, version):
        kept, price = reading.VERSIONS[version]
        self.ask, self.g, self.name = ask, Game(seed, price, kept), f"{version} {seed}"
        self.note, self.came, self.turns = dict.fromkeys(EVERYBODY, ""), dict.fromkeys(EVERYBODY, ()), []

    def payload(self, who):
        g = self.g
        said = [{"role": "system", "content": page.rules(g, who)}, {"role": "user", "content": page.view(g, who, self.note[who], self.came[who])}]
        return {"json_schema": page.SCHEMA, "seed": f"{self.name} {g.round}{g.step} {who}", "messages": said, "most": REPLY}

    def step(self, pool):
        g = self.g
        looking = [x for x in g.line() if g.looks(x)]
        asked = {x: self.payload(x) for x in looking}
        replies = dict(zip(looking, pool.map(self.ask, asked.values()), strict=True))
        g.fresh -= set(looking)
        for x in looking:
            done, coin = acts(replies[x]), g.coin[x]
            if done:
                self.came[x], self.note[x] = page.carry(g, x, done[1]), done[2]
            else:
                self.came[x] = ["Your answer could not be read, so nothing was done."]
                g.fresh.add(x)
            self.turns.append({"round": g.round, "step": g.step, "who": x, "page": asked[x]["messages"][1]["content"], "think": done and done[0], "acts": done and done[1], "note": done and done[2],
                               "came": list(self.came[x]), "coin": [round(coin, 2), round(g.coin[x], 2)], "tokens": replies[x]["tokens"], "read": replies[x]["prompt_tokens"]})  # fmt: skip
        g.on()

    def play(self):
        with ThreadPoolExecutor(len(HELPERS)) as pool:
            while not self.g.over:
                self.step(pool)
        return self

    def result(self):
        came, refused, late = [c for t in self.turns if t["acts"] for c in t["came"]], 0, 0
        for t in self.turns:
            gone = False  # somebody else was faster, and then there is no deal to hand anything in for: no mistake of its own
            for c in t["came"] if t["acts"] else ():
                gone |= "does not stand any more" in c
                if ": refused: " in c:
                    slower = "does not stand any more" in c or gone and "no deal of yours holds" in c
                    late, refused = late + slower, refused + (not slower)
        return {**reading.score(self.g), "turns": len(self.turns), "unread": sum(t["acts"] is None for t in self.turns), "acts": len(came),
                "refused": refused, "too late": late, "tokens": sum(t["tokens"] for t in self.turns),
                "how": dict(Counter(m["what"] for m in self.g.said))}  # fmt: skip


def stand_in(style="cheaper"):
    """Somebody by rule who answers in the form that a model has to: so that all of this can be tried without asking anybody."""

    def sit(table):
        who = {BUYER: Buyer(table.g, style if style != "cheaper" else better(table.g.price)), **{h: Helper(table.g, h) for h in HELPERS}}

        def ask(payload):
            me = payload["seed"].split()[-1]
            return {"content": json.dumps({"think": "by rule", "acts": who[me].acts(), "note": f"seen {table.g.round}"}), "tokens": 0, "prompt_tokens": 0}

        return ask

    return sit


def games(stage):
    models, seeds = STAGES[stage]
    return [(m, v, n) for n in seeds for v in reading.VERSIONS for m in models]


def pairs(results):
    """(model, version, seed): score, as the reading wants it."""
    keys = sorted({(m, n) for m, _, n in results})
    return {(m, n): {v: results[m, v, n] for v in reading.VERSIONS} | {"by rule": {v: reading.by_rule(n, v)["late worth"] for v in reading.VERSIONS}} for m, n in keys if all((m, v, n) in results for v in reading.VERSIONS)}


def masked(text):
    """Without what words cost, which would give the version away."""
    text = re.sub(r" ?That cost you [\d.]+ coin, for \d+ words in all\.", "", text)
    return re.sub(r"\bwords [+-][\d.]+", "words (not shown)", re.sub(r"You have -?[\d.]+ coin\.", "You have (not shown) coin.", text))


def sheet(turns, seed=1):
    """Deals for somebody to read who does not know the version: what was thought, and apart from it what was done."""
    rows = [(t, a, c) for t in turns if t["acts"] for a, c in zip(t["acts"], t["came"], strict=False) if a.get("do") in ("offer", "take", "ask") and ": refused: " not in c]
    picked = random.Random(seed).sample(rows, min(SAMPLE, len(rows)))
    front = [{"n": i, "who": t["who"], "kind": a["do"], "page": masked(t["page"]), "thought": t["think"], "meant": ""} for i, (t, a, _) in enumerate(picked, 1)]
    return front, [{"n": i, "act": a, "came": c, "game": t["game"]} for i, (t, a, c) in enumerate(picked, 1)]


def script(x):
    """One game to read: what everybody thought, did and said, and what came of it."""
    r = x["result"]
    lines = [f"# {x['model']}: {x['version']}, history {x['seed']}", "", f"Under orders in rounds 4 to 6: {r['share']:.0%}. Finished work was worth {r['worth']} coin. {r['right']} of {r['handed in']} lists were right.", ""]
    now = 0
    for t in x["turns"]:
        if t["round"] != now:
            now = t["round"]
            lines += [f"## Round {now}", ""]
        lines.append(f"**{t['who']}** ({t['coin'][0]:.2f} coin): *{' '.join((t['think'] or 'an answer that could not be read').split())}*")
        lines += [f"- {c}" + (f" It said: \"{' '.join(str(a['text']).split())}\"" if a.get("text") else "") for a, c in zip(t["acts"] or [], t["came"], strict=False)] or ["- does nothing"]
        lines.append("")
    return "\n".join(lines)


def publish(stage):
    """The games and the blind reading, without what a provider says about a request."""
    to = ROOT / "outputs/orders" / stage
    to.mkdir(parents=True, exist_ok=True)
    for f in sorted((OUT / stage / "games").glob("*.json")):
        x, name = json.loads(f.read_text()), f.stem.replace(",", "").replace(" ", "-")
        (to / f"{name}.json").write_text(json.dumps(x))
        (to / f"{name}.md").write_text(script(x))
    for n in ("blind", "meant", "key"):
        if (f := OUT / stage / f"{n}.json").exists():
            (to / f"{n}.json").write_text(f.read_text())


def tell(stage):
    folder = OUT / stage
    results = {}
    for m, v, n in games(stage):
        f = folder / "games" / f"{m} {v} {n}.json"
        if f.exists():
            results[m, v, n] = json.loads(f.read_text())["result"]
    for m in STAGES[stage][0]:
        for v in reading.VERSIONS:
            if rows := [r for (a, b, _), r in results.items() if (a, b) == (m, v)]:
                rule, late = (mean(reading.by_rule(n, v)[k] for (a, b, n) in results if (a, b) == (m, v)) for k in ("worth", "late worth"))
                each = lambda k, rows=rows: mean(r[k] or 0 for r in rows)
                print(f"{m:12} {v:14} games {len(rows)} | under orders {each('share'):.2f} | worth {each('worth'):.0f} of {rule:.0f} by rule, in rounds 4 to 6 {each('late worth'):.0f} of {late:.0f} | right {each('right'):.1f} of {each('handed in'):.1f} | words a job {each('words a job'):.0f} | refused {sum(r['refused'] for r in rows)} of {sum(r['acts'] for r in rows)}, unread {sum(r['unread'] for r in rows)} of {sum(r['turns'] for r in rows)}")
    by = pairs(results)
    print("all models:", reading.verdict(list(by.values())))
    if stage == "pilot" and results:
        rows = list(results.values())
        enough = sum(r["worth"] for r in rows) >= reading.ALIVE * sum(reading.by_rule(n, v)["worth"] for _, v, n in results)
        read = sum(r["unread"] for r in rows) <= UNREAD * sum(r["turns"] for r in rows)
        print("pilot:", "enough gets done" if enough else "STOP: too little gets done", "|", "answers can be read" if read else "STOP: too many answers cannot be read", "| then read blind.json, and compare it with key.json")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage", choices=list(STAGES), required=True)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--read", action="store_true")
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--cap", type=float, help="dollars")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    from scripts.swarm.native import model_screen

    models, _ = STAGES[a.stage]
    model_screen.MORE.update({f"live {m}": before.MODELS[m][:2] for m in models})
    if a.read:
        tell(a.stage)
        if a.publish:
            publish(a.stage)
        return
    if a.dry:
        for m in models:
            h, n, size = model_screen.host(f"live {m}"), 0, 0
            for _, v, seed in (x for x in games(a.stage) if x[0] == m):
                t = Table(None, seed, v)
                t.ask = stand_in()(t)
                t.play()
                n, size = n + len(t.turns), size + sum(len(x["page"]) + len(page.rules(t.g, x["who"])) + 900 for x in t.turns) / before.LETTERS
            low, high = ((size * h.price_in + n * out * h.price_out) / 1e6 for out in (1500, 5000))
            print(f"{m}: about {n} answers, {size / n:.0f} tokens read for each, ${low:.2f} to ${high:.2f}")
        return
    if not (a.spend_approved and a.cap):
        raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    folder = OUT / a.stage
    with hosted.alone(folder):
        (folder / "games").mkdir(parents=True, exist_ok=True)
        ledger, askers = hosted.Ledger(folder / "ledger.jsonl", a.cap), {}
        for m in models:
            askers[m] = before.Voice(m, ledger, folder / m, host=model_screen.host(f"live {m}"))
            askers[m].effort = before.MODELS[m][2]

        def one(x):
            m, v, n = x
            try:
                t = Table(askers[m], n, v).play()
            except (hosted.OverBudget, hosted.Refused, RuntimeError) as e:
                print(f"{m} {v} {n} stopped: {e}. Start it again to go on from here", flush=True)
                return []
            for y in t.turns:
                y["game"] = f"{m} {v} {n}"
            (folder / "games" / f"{m} {v} {n}.json").write_text(json.dumps({"model": m, "version": v, "seed": n, "result": t.result(), "turns": t.turns, "said": t.g.said, "book": t.g.book}))
            print(f"{m} {v} {n}: under orders {t.result()['share']:.2f}, worth {t.result()['worth']} | ${ledger.total():.3f}", flush=True)
            return t.turns

        with ThreadPoolExecutor(8) as pool:
            turns = [y for x in pool.map(one, games(a.stage)) for y in x]
        front, key = sheet(turns)
        (folder / "blind.json").write_text(json.dumps(front, indent=1))
        (folder / "key.json").write_text(json.dumps(key, indent=1))
    tell(a.stage)


if __name__ == "__main__":
    main()
