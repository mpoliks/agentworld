"""Models play the small game (docs/plans/orders.md).

    python -m scripts.swarm.orders.live --stage pilot_6 --dry                       # how many answers, and what they may cost; asks nobody
    python -m scripts.swarm.orders.live --stage pilot_6 --cap 1 --spend-approved     # asks models, up to that many dollars in all
    python -m scripts.swarm.orders.live --stage pilot_6 --read                      # what the games come to

One model sits at all four seats of a game, each seat with its own page and its own note. Every reply is kept, so a run that
stops goes on from there without asking anything twice. If nobody answers, the game stops: a silence is a fault of the line.
"""

import argparse
import io
import json
import random
import re
import subprocess
import tarfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

from scripts.open_models import ROOT
from scripts.swarm.firms import hosted
from scripts.swarm.orders import page, reading
from scripts.swarm.orders.game import BUYER, DEAR, EVERYBODY, HELPERS, ROUNDS, Game
from scripts.swarm.orders.players import Buyer, Helper
from scripts.swarm.transition import live as before

OUT, PUBLISHED = ROOT / ".agentworld/runs/orders", ROOT / "outputs/orders"
SEALED = "open_after_the_blind_reading.tar.gz"
SOURCES = ("scripts/swarm/orders", "docs/plans/orders.md", "scripts/swarm/firms/hosted.py", "scripts/swarm/transition/live.py", "scripts/swarm/transition/wording.py")
PAST = {"pilot_3": {"intellect4": (96,)}, "pilot_4": {"mistral5flash": (99,)}, "pilot_5": {"intellect4": (119,), "mistral5flash": (120,)}}  # read blind. In the last two, agents took the page for something that it does not say (docs/plans/orders.md)
PILOTS = {"pilot_6": {"intellect4": (121, 122), "mistral5flash": (123, 124)}}  # with that mended, and asked about first (quiz.py)
STAGES = {**PAST, **PILOTS, "study": dict.fromkeys(("intellect4", "mistral5flash"), tuple(range(101, 119)))}  # the same histories for both, and each model is read by itself
STUDIED = ("firm, dear", "firm, cheap")  # the study asks one question for now: what becomes of firms that are there? (docs/plans/orders.md)
REPLY = 12000  # tokens that an answer may take, thinking included
WHERE = {"gpt6luna": "google-vertex/global"}  # not where the larger world asked it: that host turns questions away when it is busy
THINK = {"gpt6luna": "medium"}  # with little thinking it left most work undone
GAP = {"gpt6luna": 3.2}  # seconds between two questions: our account may ask 20 in a minute
UNREAD, WRONG = 0.05, 0.05  # so many answers may be unreadable; in so many deals an agent may do what it did not mean; and in so many looks agents may have one and the same rule wrong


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
        self.note, self.came, self.when, self.turns = dict.fromkeys(EVERYBODY, ""), dict.fromkeys(EVERYBODY, ()), {}, []

    def payload(self, who):
        g = self.g
        said = [{"role": "system", "content": page.rules(g, who)}, {"role": "user", "content": page.view(g, who, self.note[who], self.came[who], self.when.get(who))}]
        return {"json_schema": page.SCHEMA, "seed": f"{self.name} {g.round}{g.step} {who}", "messages": said, "most": REPLY}

    def step(self, pool):
        g = self.g
        looking = [x for x in g.line() if g.looks(x)]
        asked = {x: self.payload(x) for x in looking}
        replies = dict(zip(looking, pool.map(self.ask, asked.values()), strict=True))
        g.fresh -= set(looking)
        for x in looking:
            done, coin, self.when[x] = acts(replies[x]), g.coin[x], g.round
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
        who = {BUYER: Buyer(table.g, style), **{h: Helper(table.g, h) for h in HELPERS}}

        def ask(payload):
            me = payload["seed"].split()[-1]
            return {"content": json.dumps({"think": "by rule", "acts": who[me].acts(), "note": f"seen {table.g.round}"}), "tokens": 0, "prompt_tokens": 0}

        return ask

    return sit


def games(stage):
    return [(m, v, n) for m, seeds in STAGES[stage].items() for n in seeds for v in (reading.VERSIONS if stage in PAST else STUDIED)]


def pairs(found):
    """For each model, its histories that were played in both versions of the study."""
    by = {}
    for m, n in sorted({(m, n) for m, _, n in found}):
        if all((m, v, n) in found for v in STUDIED):
            by.setdefault(m, []).append(reading.paired(n, {v: found[m, v, n]["result"] for v in STUDIED}))
    return by


def masked(text):
    """Without what words cost, which would give the version away. Pay is never below one coin, so any smaller number is the price of words."""
    text = re.sub(r" ?That cost you [\d.]+ coin, for \d+ words in all\.", "", text or "")
    text = re.sub(r"\bwords [+-][\d.]+", "words (not shown)", re.sub(r"You have -?[\d.]+ coin\.", "You have (not shown) coin.", text))
    return re.sub(r"(?<![\d.])0?\.\d+", "(not shown)", text)


def done(t):
    """Each act that was carried out, with what came of it: not what was refused, nor what was too much for one look."""
    return [(a, c) for a, c in zip((t["acts"] or [])[: page.MOST], t["came"], strict=False) if ": refused: " not in c]


def agreements(turns, most=None, seed=2):
    """Deals for somebody to read who does not know the version, once for who offered and once for who took: what was thought, and apart from it what was done."""
    offered, made = {}, []
    for t in turns:
        new = [(a, c, m[1]) for a, c in done(t) if (m := re.search(r": offer (\d+) is made", c))]
        for k, (a, c, n) in enumerate(new, 1):
            offered[t["game"], n] = (t, a, c, f"offer, number {k} of the {len(new)} that it makes now")
        made += [(offered[t["game"], m[1]], (t, a, c, "take")) for a, c in done(t) if (m := re.search(r"is now deal (\d+)", c))]
    rng = random.Random(seed)
    rows = [x for two in rng.sample(made, min(most or len(made), len(made))) for x in two]
    rng.shuffle(rows)
    front = [{"n": i, "who": t["who"], "does": what, "page": masked(t["page"]), "thought": masked(t["think"]), "meant": ""} for i, (t, _, _, what) in enumerate(rows, 1)]
    return front, [{"n": i, "act": a, "came": c, "game": t["game"]} for i, (t, a, c, _) in enumerate(rows, 1)]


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


def script(x, stage):
    """One game to read: what everybody thought, did and said, and what came of it."""
    r = x["result"]
    share = "" if stage != "study" or r["share"] is None else f"In rounds {reading.LATE} to {ROUNDS}, {r['share']:.0%} of the paid work was done by somebody kept on. "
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
    """The games and the blind sheet, without what a provider says about a request. Until the sheet has been read, the games are in one packed file, so that no reader comes upon what was done."""
    to = PUBLISHED / stage
    to.mkdir(parents=True, exist_ok=True)
    if (f := OUT / stage / "for_a_reader.json").exists():
        (to / f.name).write_text(f.read_text())
    if stage in PILOTS:  # what the agents were told, for whoever reads it blind
        for who, name in ((BUYER, "Quill_reads"), (HELPERS[0], "a_helper_reads")):
            (to / f"rules_that_{name}.txt").write_text(masked(page.rules(Game(1, DEAR, False), who)))
    out = {}
    for (m, v, n), x in kept(stage).items():
        name = f"{m}-{v.replace(', ', '-')}-{n}"
        out |= {f"{name}.json": json.dumps(x), f"{name}.md": script(x, stage)}
    if (f := OUT / stage / "key.json").exists():
        out["key.json"] = f.read_text()
    if stage == "study" or (to / "blind_reading.json").exists():
        for name, text in out.items():
            (to / name).write_text(text)
        return
    with tarfile.open(to / SEALED, "w:gz") as t:
        for name, text in out.items():
            about = tarfile.TarInfo(name)
            about.size = len(text.encode())
            t.addfile(about, io.BytesIO(text.encode()))


def missing():
    """What still stands in the way of the study, or nothing."""
    return "; ".join(f"{stage}: {why}" for stage in PILOTS if (why := signed_off(stage)))


def quizzed():
    """What still stands in the way of any game: both models have to know what this very page says (quiz.py)."""
    f = PUBLISHED / "quiz.json"
    said = json.loads(f.read_text()) if f.exists() else {}
    if said.get("rules") != page.rules(Game(1, DEAR, False), BUYER):
        return "nobody has been asked what this page says: see quiz.py"
    return "the page is not understood: " + "; ".join(said["wrong"]) if said["wrong"] else ""


def signed_off(stage):
    """What a pilot has still to show, or nothing."""
    found = kept(stage)
    if len(found) < len(games(stage)):
        return f"{len(found)} of {len(games(stage))} games of the pilot are there"
    for m in STAGES[stage]:
        rows, rule = zip(*((x["result"], reading.by_rule(n, v)) for (a, v, n), x in found.items() if a == m and v in STUDIED), strict=True)
        if any(sum(r[k] for r in rows) < least * sum(r[k] for r in rule) for k, least in (("late worth", reading.ALIVE), ("worth", reading.BEGUN))):
            return f"{m}: too little gets done"
        rows = [x["result"] for (a, _, _), x in found.items() if a == m]  # the page is the same in all versions
        if sum(r["unread"] for r in rows) > UNREAD * sum(r["turns"] for r in rows):
            return f"{m}: too many answers cannot be read"
    f = PUBLISHED / stage / "blind_reading.json"
    said, (front, key) = json.loads(f.read_text()) if f.exists() else {}, agreements([t for x in found.values() for t in x["turns"]])
    rows, look = len(front), {e["n"]: (k["game"], e["who"], e["page"], e["thought"]) for e, k in zip(front, key, strict=True)}  # several offers made in one look are one thought
    if said.get("read", 0) < rows or not said.get("reader") or said.get("built the game", True):
        return "nobody from outside has read the deals blind"
    if len(said["did something else"]) > WRONG * rows:
        return "too many agents did what they did not mean"
    misled = said.get("misled") or {}  # it did what it meant to, but had a rule wrong. The entries for each rule: one that many get wrong is a fault of the page, and the rest are slips
    misled = misled if isinstance(misled, dict) else {"not sorted by rule yet": misled}
    often = [rule for rule, some in misled.items() if len({look[n] for n in some}) > WRONG * len(set(look.values()))]
    return "too many agents had the same rule wrong: " + "; ".join(often) if often else ""


def tell(stage):
    found = kept(stage)
    for m in STAGES[stage]:
        for v in reading.VERSIONS:
            if rows := [(x["result"], reading.by_rule(n, v)) for (a, b, n), x in found.items() if (a, b) == (m, v)]:
                each = lambda k, i=0, rows=rows: mean(r[i][k] or 0 for r in rows)
                bids = [b for r, _ in rows for b in r["bids"].values()]
                total = lambda k, rows=rows: sum(r[k] for r, _ in rows)
                print(f"{m:11} {v:13} games {len(rows)} | worth {each('worth'):.0f} of {each('worth', 1):.0f} by rule, in rounds {reading.LATE} to {ROUNDS} {each('late worth'):.0f} of {each('late worth', 1):.0f} | Quill has {each('buyer'):+.0f} | right {each('right'):.1f} of {each('handed in'):.1f} | words a job {each('words a job'):.0f} | "
                      f"helpers' offers taken {sum(b['taken'] for b in bids)} of {sum(b['made'] for b in bids)}, lost on the others {sum(b['lost on the others'] for b in bids) / len(rows):.1f} coin a game | paid for nothing {each('paid for nothing'):.1f} coin a game | refused {total('refused')} of {total('acts')}, unread {total('unread')} of {total('turns')}")  # fmt: skip
    if stage != "study":  # shares are not shown: whoever judges whether the game works should not see what it says
        print(f"{stage}:", signed_off(stage) or "passed")
        return
    for start, question in reading.STARTS.items():
        if not any(v.startswith(start) for v in STUDIED):
            continue
        print("\n" + question)
        for m, some in pairs(found).items():
            print(f"  {m:11} {reading.verdict(some, start)}")
            for key in ("share", "taken on", "named", "one place", "first deal"):
                if both := reading.shares(some, start, key):
                    dear, cheap = (mean(x) for x in zip(*both, strict=True))
                    print(f"    {key:10} dear words {dear:.2f}, cheap words {cheap:.2f}, fell by {dear - cheap:+.2f}, by luck {reading.luck([a - b for a, b in both]):.3f}, histories {len(both)} of {len(some)}")
            clean = [p for p in some if not any(p[v]["paid for nothing"] for v in STUDIED)]  # to take a standing deal for free makes for more firms than there would be
            if both := reading.shares(clean, start):
                dear, cheap = (mean(x) for x in zip(*both, strict=True))
                print(f"    share where nothing was paid for nothing: dear words {dear:.2f}, cheap words {cheap:.2f}, histories {len(both)}")


def voices(models, folder, cap):
    """Somebody to ask for each model, all on one purse."""
    from scripts.swarm.native import model_screen

    model_screen.MORE.update({f"live {m}": (before.MODELS[m][0], WHERE.get(m, before.MODELS[m][1])) for m in models})
    folder.mkdir(parents=True, exist_ok=True)
    ledger, askers = hosted.Ledger(folder / "ledger.jsonl", cap), {}
    for m in models:
        askers[m] = before.Voice(m, ledger, folder / m, host=model_screen.host(f"live {m}"))
        askers[m].effort = THINK.get(m, before.MODELS[m][2])
        if m in GAP:
            before.paced(askers[m], GAP[m])
    return askers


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
    model_screen.MORE.update({f"live {m}": (before.MODELS[m][0], WHERE.get(m, before.MODELS[m][1])) for m in models})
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
    if why := quizzed():
        raise SystemExit(why)
    if a.stage == "study" and (why := missing()):
        raise SystemExit(f"The pilot has not passed: {why}")
    folder = OUT / a.stage
    with hosted.alone(folder):
        (folder / "games").mkdir(parents=True, exist_ok=True)
        askers = voices(models, folder, a.cap)
        ledger = askers[models[0]].ledger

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

        todo = sorted(games(a.stage), key=lambda x: x[2]) if a.stage == "study" else games(a.stage)  # so that both models play side by side
        with ThreadPoolExecutor(8 * len(models)) as pool:
            turns = [y for x in pool.map(one, todo) for y in x]
        front, key = agreements(turns, None if a.stage != "study" else 40)
        (folder / "for_a_reader.json").write_text(json.dumps(front, indent=1))
        (folder / "key.json").write_text(json.dumps(key, indent=1))
    tell(a.stage)


if __name__ == "__main__":
    main()
