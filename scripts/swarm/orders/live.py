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

OUT, PUBLISHED = ROOT / ".agentworld/runs/orders", ROOT / "outputs/orders"
SOURCES = ("scripts/swarm/orders", "docs/plans/orders.md", "scripts/swarm/firms/hosted.py", "scripts/swarm/transition/live.py", "scripts/swarm/transition/wording.py")
STAGES = {"pilot": {"intellect4": (92, 93)}, "study": {"intellect4": tuple(range(101, 107)), "gpt6luna": tuple(range(107, 113))}}  # no two models share a history: then each history counts once
REPLY = 12000  # tokens that an answer may take, thinking included
UNREAD, SAMPLE, WRONG = 0.05, 40, 2  # so many answers may be unreadable; so many acts are read blind; and in so many of them an agent may do what it did not mean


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
    return [(m, v, n) for m, seeds in STAGES[stage].items() for n in seeds for v in reading.VERSIONS]


def pairs(results):
    """(model, version, seed): score, as the reading wants it."""
    keys = sorted({(m, n) for m, _, n in results})
    return {(m, n): {v: results[m, v, n] for v in reading.VERSIONS} | {"by rule": {v: reading.by_rule(n, v)["late worth"] for v in reading.VERSIONS}} for m, n in keys if all((m, v, n) in results for v in reading.VERSIONS)}


def masked(text):
    """Without what words cost, which would give the version away. Pay is never below one coin, so any smaller number is the price of words."""
    text = re.sub(r" ?That cost you [\d.]+ coin, for \d+ words in all\.", "", text or "")
    text = re.sub(r"\bwords [+-][\d.]+", "words (not shown)", re.sub(r"You have -?[\d.]+ coin\.", "You have (not shown) coin.", text))
    return re.sub(r"(?<![\d.])0?\.\d+", "(not shown)", text)


def shown(i, t, kind):
    return {"n": i, "who": t["who"], "kind": kind, "page": masked(t["page"]), "thought": masked(t["think"]), "meant": ""}


def done(t):
    """Each act that was carried out, with what came of it: not what was refused, nor what was too much for one look."""
    return [(a, c) for a, c in zip((t["acts"] or [])[: page.MOST], t["came"], strict=False) if ": refused: " not in c]


def sheet(turns, seed=1):
    """Acts for somebody to read who does not know the version: what was thought, and apart from it what was done."""
    rows = [(t, a, c) for t in turns for a, c in done(t) if a.get("do") in ("offer", "take", "ask")]
    picked = random.Random(seed).sample(rows, min(SAMPLE, len(rows)))
    return [shown(i, t, a["do"]) for i, (t, a, _) in enumerate(picked, 1)], [{"n": i, "act": a, "came": c, "game": t["game"]} for i, (t, a, c) in enumerate(picked, 1)]


def agreements(turns, seed=2):
    """The same for every deal that was made, and only those: once for who offered it, and once for who took it."""
    offered, rows = {}, []
    for t in turns:
        for a, c in done(t):
            if m := re.search(r": offer (\d+) is made", c):
                offered[t["game"], m[1]] = (t, a, c)
            elif m := re.search(r"is now deal (\d+)", c):
                rows += [(int(m[1]), *offered[t["game"], m[1]]), (int(m[1]), t, a, c)]
    random.Random(seed).shuffle(rows)
    return [shown(i, t, a["do"]) for i, (_, t, a, _) in enumerate(rows, 1)], [{"n": i, "deal": n, "act": a, "came": c, "game": t["game"]} for i, (n, t, a, c) in enumerate(rows, 1)]


def replayed(x):
    """A game's result, worked out again from its acts: a score that is mended needs no new answers, and what was kept is what was played."""
    t = Table(None, x["seed"], x["version"])
    for y in x["turns"]:
        while (t.g.round, t.g.step) != (y["round"], y["step"]):
            t.g.on()
        came = page.carry(t.g, y["who"], y["acts"]) if y["acts"] is not None else y["came"]
        assert came == y["came"] and round(t.g.coin[y["who"]], 2) == y["coin"][1], (x["seed"], y["round"], y["step"], y["who"])
    while not t.g.over:
        t.g.on()
    t.turns = x["turns"]
    return t.result()


def script(x, stage="study"):
    """One game to read: what everybody thought, did and said, and what came of it."""
    r = x["result"]
    share = "" if stage == "pilot" or r["share"] is None else f"In rounds 4 to 6 Quill chose {r['share']:.0%} of the paid work from several jobs, under a deal made before. "
    lines = [f"# {x['model']}: {x['version']}, history {x['seed']}", "", f"{share}Finished work was worth {r['worth']} coin. {r['right']} of {r['handed in']} lists were right.", ""]
    now = 0
    for t in x["turns"]:
        if t["round"] != now:
            now = t["round"]
            lines += [f"## Round {now}", ""]
        lines.append(f"**{t['who']}** ({t['coin'][0]:.2f} coin): *{' '.join((t['think'] or 'an answer that could not be read').split())}*")
        lines += [f"- {c}" + (f" It said: \"{' '.join(str(a['text']).split())}\"" if a.get("text") else "") for a, c in zip(t["acts"] or [], t["came"], strict=False)] or ["- does nothing"]
        lines.append("")
    return "\n".join(lines)


def kept(stage):
    """(model, version, seed): the game, with its result worked out again."""
    found = {}
    for m, v, n in games(stage):
        for f in (OUT / stage / "games" / f"{m} {v} {n}.json", PUBLISHED / stage / f"{m}-{v.replace(', ', '-')}-{n}.json"):
            if f.exists():
                x = json.loads(f.read_text())
                found[m, v, n] = x | {"result": replayed(x)}
                break
    return found


def publish(stage):
    """The games and the blind reading, without what a provider says about a request."""
    to = PUBLISHED / stage
    to.mkdir(parents=True, exist_ok=True)
    for (m, v, n), x in kept(stage).items():
        name = f"{m}-{v.replace(', ', '-')}-{n}"
        (to / f"{name}.json").write_text(json.dumps(x))
        (to / f"{name}.md").write_text(script(x, stage))


def signed_off(stage="pilot"):
    """What still stands in the way of the study, or nothing."""
    found = kept(stage)
    if len(found) < len(games(stage)):
        return f"{len(found)} of {len(games(stage))} games of the pilot are there"
    rows = [x["result"] for x in found.values()]
    if sum(r["late worth"] for r in rows) < reading.ALIVE * sum(reading.by_rule(n, v)["late worth"] for _, v, n in found):
        return "too little gets done"
    if sum(r["unread"] for r in rows) > UNREAD * sum(r["turns"] for r in rows):
        return "too many answers cannot be read"
    f = PUBLISHED / stage / "blind_reading.json"
    said = json.loads(f.read_text()) if f.exists() else {}
    if said.get("read", 0) < SAMPLE:
        return "nobody has read the deals blind"
    return "too many agents did what they did not mean" if len(said["did something else"]) > WRONG else ""


def tell(stage):
    found = kept(stage)
    for m in STAGES[stage]:
        for v in reading.VERSIONS:
            if rows := [x["result"] for (a, b, _), x in found.items() if (a, b) == (m, v)]:
                rule, late = (mean(reading.by_rule(n, v)[k] for (a, b, n) in found if (a, b) == (m, v)) for k in ("worth", "late worth"))
                each = lambda k, rows=rows: mean(r[k] or 0 for r in rows)
                bids = [b for r in rows for b in r["bids"].values()]
                print(f"{m:12} {v:14} games {len(rows)} | worth {each('worth'):.0f} of {rule:.0f} by rule, in rounds 4 to 6 {each('late worth'):.0f} of {late:.0f} | right {each('right'):.1f} of {each('handed in'):.1f} | words a job {each('words a job'):.0f} | "
                      f"helpers' offers taken {sum(b['taken'] for b in bids)} of {sum(b['made'] for b in bids)}, lost on the others {sum(b['lost on the others'] for b in bids) / len(rows):.1f} coin a game | refused {sum(r['refused'] for r in rows)} of {sum(r['acts'] for r in rows)}, unread {sum(r['unread'] for r in rows)} of {sum(r['turns'] for r in rows)}")  # fmt: skip
    if stage == "pilot":  # shares are not shown: whoever judges whether the game works should not see what it says
        print("pilot:", signed_off() or "passed")
        return
    by = pairs({k: x["result"] for k, x in found.items()})
    for key, name in (("share", "Quill chose from several jobs, under a deal made before that round"), ("ahead", "the first score: also where the deal left one job only")):
        print(f"\n{name}: {reading.verdict(list(by.values()), key)}")
        for who in ("all", *STAGES[stage]):
            some = [p for (m, _), p in by.items() if who in ("all", m)]
            whole = [p for p in some if all(p[v][key] is not None for v in reading.VERSIONS)]
            if whole:
                print(f"  {who:12} " + ", ".join(f"{k} {x:.2f}" for k, x in reading.contrasts(whole, key).items()) + f", by luck {reading.by_chance(whole, key):.3f}, histories {len(whole)} of {len(some)}")
        for fill in (0.0, 1.0):  # games without anything finished late have no share: does it matter what is put there?
            if any(p[v][key] is None for p in by.values() for v in reading.VERSIONS):
                print(f"  with {fill:.0%} where nothing was finished: " + reading.verdict([{k: x if k == "by rule" or x[key] is not None else x | {key: fill} for k, x in p.items()} for p in by.values()], key))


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

    models = list(STAGES[a.stage])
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
    if a.stage == "study" and (why := signed_off()):
        raise SystemExit(f"The pilot has not passed: {why}")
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
            print(f"{m} {v} {n}: worth {t.result()['worth']} | ${ledger.total():.3f}", flush=True)
            return t.turns

        with ThreadPoolExecutor(8) as pool:
            turns = [y for x in pool.map(one, games(a.stage)) for y in x]
        front, key = sheet(turns)
        (folder / "blind.json").write_text(json.dumps(front, indent=1))
        (folder / "key.json").write_text(json.dumps(key, indent=1))
    tell(a.stage)


if __name__ == "__main__":
    main()
