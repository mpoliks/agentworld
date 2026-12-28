"""Models live in the valley (docs/plans/valley.md).

    python -m scripts.swarm.valley.live --stage look --dry                      # how many answers, and what they may cost; asks nobody
    python -m scripts.swarm.valley.live --stage look --cap 5 --spend-approved   # asks models, up to that many dollars in all
    python -m scripts.swarm.valley.live --stage look --read [--publish]         # what the histories come to

One model acts for all twelve, each with its own page and its own notes. Every reply is kept, so a run that stops goes on from there
without asking anything twice. If nobody answers, the history stops: a silence is a fault of the line, and no choice.
"""

import argparse
import gzip
import json
import random
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from scripts.open_models import ROOT
from scripts.swarm.firms import hosted
from scripts.swarm.transition import live as before
from scripts.swarm.valley import first, page, reading
from scripts.swarm.valley.game import DEAR, NEED, Refused

OUT, PUBLISHED = ROOT / ".agentworld/runs/valley", ROOT / "outputs/valley"
SOURCES = ("scripts/swarm/valley", "docs/plans/valley.md", "scripts/swarm/native/matter.py", "scripts/swarm/firms/hosted.py", "scripts/swarm/transition/live.py", "scripts/swarm/transition/wording.py")
MODELS, STRONG = ("intellect4", "mistral5flash"), ("sol62",)  # the second cost more than ten times as much, and are asked only if named
STAGES = {"look": {"models": MODELS, "valleys": (207,), "versions": ("dear", "cheap"), "days": 30}}  # one valley, on whose first morning four people are kept on and all promises of the last week were kept
STAGES["who_needs_it"] = {"models": ("mistral5flash",), "valleys": (207,), "versions": tuple(f"{w} {p} plenty bare waits x2" for p in ("plain", "vast") for w in ("dear", "cheap")), "days": 40}  # twenty-four people who inherit nothing: where words are dear or cheap, and where one large thing does more than many or not
STAGES["look_2"] = STAGES["look"] | {"models": ("mistral5flash",)}  # the same morning, after the faults that the first look showed were mended
STAGES["goes_on"] = {"models": ("mistral5flash",), "valleys": (207,), "versions": ("dear vast plenty bare waits x2", "cheap vast plenty bare waits x2"), "days": 1000}  # two of the four again, now that the page says that there is no last day. They stop when the money does, and go on when there is more
GAP = "cheap plenty vast bare waits hungry wide"
STAGES["gap"] = {"models": ("mistral5flash",), "valleys": (207,), "versions": (f"{GAP} apart", f"{GAP} together"), "days": 20}  # twelve people. Who has the grain on the first morning is all that differs: those who could build, or those who could lend
STAGES["strong"] = STAGES["gap"] | {"models": STRONG, "versions": (f"{GAP} apart",)}  # the world in which a loan would help comes first. The other is only worth playing if somebody lends in this one
REPLY = 12000  # tokens that an answer may take, thinking included


def heard(reply):
    """(thoughts, acts), or None if that cannot be read. To do nothing is a choice, and has to be said in the right form."""
    try:
        a = json.loads(reply["content"])
        if not isinstance(a["acts"], list) or not all(isinstance(x, dict) and str(x.get("do", "")).strip() for x in a["acts"]):
            return None
        if not all(isinstance(x.get("lines") or [], list) and all(isinstance(y, dict) for y in x.get("lines") or []) for x in a["acts"]):
            return None
        return str(a.get("think", "")), a["acts"]
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


class Table:
    """One history, with somebody to ask."""

    def __init__(self, ask, seed, version):
        self.g, self.ask, self.name = first.morning(seed, version).g, ask, f"{version} {seed}"
        g = self.g
        known = "; ".join(f"{k}s: {v}" for k, v in sorted(g.known().items()))
        for n in g.seats:
            g.set(n, table=NEED * g.needing, note=("what people here have long made things of", known))
        last_night = next((i for i, e in enumerate(g.log) if e["day"] == g.day - 1), len(g.log))
        self.seen, self.came, self.shown, self.turns = dict.fromkeys(g.seats, last_night), {}, {n: [] for n in g.seats}, []

    def fresh(self, who):
        """Whether there is a reason to look a second time."""
        g = self.g
        if g.patient:
            return bool(self.shown[who]) or any(": refused: " in c or "could not be read" in c for c in self.came.get(who, ())) or page.calls(g, who, self.seen[who])
        return bool(self.shown[who]) or any(": refused: " in c or "could not be read" in c for c in self.came.get(who, ())) or any(e.get("by") != who and (page.tells(g, e, who) or e["kind"] == "offer" and who in e["to"]) for e in g.log[self.seen[who] :])

    def payload(self, who, look):
        g = self.g
        said = [{"role": "system", "content": page.rules(g)}, {"role": "user", "content": page.view(g, who, look, self.seen[who], self.came.get(who, ()), self.shown[who])}]
        return {"json_schema": page.SCHEMA, "seed": f"{self.name} {g.day} {look} {who}", "messages": said, "most": REPLY}

    def wave(self, pool, those, look):
        """All of these look at the same moment, and what they want is done one after the other, in an order that is drawn."""
        g = self.g
        asked = {n: self.payload(n, look) for n in those}
        replies = dict(zip(those, pool.map(self.ask, asked.values()), strict=True))
        for n in those:
            self.seen[n], self.shown[n] = len(g.log), []
        for n in random.Random(f"{self.name} {g.day} {look}").sample(those, len(those)):
            done, r = heard(replies[n]), replies[n]
            self.came[n] = page.carry(g, n, done[1], self.shown[n]) if done else ["your answer could not be read, so nothing was done"]
            self.turns.append({"day": g.day, "look": look, "who": n, "page": asked[n]["messages"][1]["content"], "think": done and done[0], "acts": done and done[1], "came": self.came[n], "raw": None if done else r["raw"], "tokens": r["tokens"], "read": r["prompt_tokens"], "finish": r["finish"]})

    def day(self, pool):
        g = self.g
        leads, looked = [n for n in g.seats if page.runs(g, n)], set()
        for look in (1, 2):
            for those in (leads, [n for n in g.seats if n not in leads]):
                if those := [n for n in those if (self.fresh(n) if look == 2 else not g.seats[n].waits or page.calls(g, n, self.seen[n]))]:
                    for n in those:
                        if g.seats[n].waits:
                            g.look(n, anew=n not in looked)  # what was planned an hour ago still holds
                    looked |= set(those)
                    self.wave(pool, those, look)
        g.night()
        g.audit()

    def play(self, days, tell=lambda t: None):
        with ThreadPoolExecutor(min(48, len(self.g.seats))) as pool:
            for _ in range(days):
                self.day(pool)
                tell(self)
        return self


# --- somebody who costs nothing


def stand_in(t):
    """Fills in the form as agents did in the first look, to try the page and to count: where words are cheap, three in four offers and
    messages went to all. It is no player: scripts that live here are in players.py."""
    everybody = t.g.word < DEAR / 10

    def go(x):
        _, day, look, who = x["seed"].rsplit(" ", 3)
        g, acts = t.g, []
        for r in page.runs(g, who):
            jobs = sorted((j for j in g.jobs(r.name) if not j.hard), key=lambda j: -j.units)
            for n in g.seats:
                w = g.work_of(n)
                if jobs and w and not w[1].job and w[0].holder(w[1].to) == who:
                    acts.append({"do": "say work", "to": n, "text": jobs.pop(0).name})
            if jobs and look == "1":
                acts.append({"do": "work", "text": jobs.pop(0).name})
            if len(jobs) > 1 and look == "1" and g.stock(who, "coin") > 40:
                n = ("Lark", "Penn", "Cora", "Nye")[(int(day) + len(who)) % 4]
                acts.append({"do": "offer", "text": "one day", "to": "all" if everybody else "", "lines": [{"who": n, "gives": f"a day's work on {jobs[0].name}", "to": who, "when": "today"}, {"who": who, "gives": "6 coin", "to": n, "when": "today", "if": "kept(1)"}]})
        acts += [{"do": "sign", "on": str(o.n)} for o in g.offers.values() if who in o.heard and who in o.parties][:2]
        if look == "1":
            acts += [{"do": "note", "name": "plan", "text": f"On day {day} I did what I always do. " * 6}, {"do": "tell", "to": "all" if everybody else "Nye", "text": "I look for work, or for somebody who sells grain, and would like to hear from you. " * 2}][: 2 if everybody or who == "Reed" else 1]
            if g.patient and not page.runs(g, who) and not g.work_of(who) and len(who) > 4:
                acts.append({"do": "wait", "days": "5"})
        text = json.dumps({"think": "", "acts": acts})
        return {"content": text, "raw": text, "tokens": 0, "prompt_tokens": 0, "finish": "stop"}

    return go


# --- asking, and what it came to


def hosts(models):
    """Where each model is asked. One that has not played before thinks as little as the others."""
    from scripts.swarm.native import model_screen

    for m in models:
        before.MODELS.setdefault(m, (*model_screen.MORE.get(m, ()), "low"))
    model_screen.MORE.update({f"live {m}": before.MODELS[m][:2] for m in models})
    return {m: model_screen.host(f"live {m}") for m in models}


def voices(models, folder, cap):
    """Somebody to ask for each model, all on one purse."""
    at = hosts(models)
    folder.mkdir(parents=True, exist_ok=True)
    ledger, askers = hosted.Ledger(folder / "ledger.jsonl", cap), {}
    for m in models:
        askers[m] = before.Voice(m, ledger, folder / m, host=at[m])
        askers[m].effort = before.MODELS[m][2]
    return askers


def committed():
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")


def histories(stage):
    s = STAGES[stage]
    return [(m, v, n) for n in s["valleys"] for v in s["versions"] for m in s["models"]]


def kept(t, model, version, seed):
    g = t.g
    came = [c for x in t.turns for c in x["came"]]
    done = {"answers": len(t.turns), "not readable": sum(x["acts"] is None for x in t.turns), "acts": len(came), "refused": sum(": refused: " in c for c in came), "days": g.day - 1 - first.BEFORE}
    return {"model": model, "version": version, "valley": seed, "went": done, "report": reading.report(g, first.BEFORE + 1), "turns": t.turns, "log": g.log, "days": g.days, "books": g.books}


def tell(stage):
    from scripts.swarm.valley import forms, view

    for f in sorted((OUT / stage / "histories").glob("*.json")):
        x = json.loads(f.read_text())
        print(f"\n{x['model']}, {x['version']}, valley {x['valley']}: {x['went']}\n  " + ", ".join(f"{k} {v:.3g}" if isinstance(v, float) else f"{k} {v}" for k, v in x["report"].items()))
        why = Counter(c.split(": refused: ")[1][:90] for y in x["turns"] for c in y["came"] if ": refused: " in c)
        print("  refused most:", why.most_common(5))
        try:
            print("  institutions:", *(f"\n    {k}: " + ", ".join(f"{a} {b}" for a, b in v.items()) for k, v in forms.forms(view.rebuild(x)[0].g, first.BEFORE + 1).items()))
        except (SystemExit, KeyError):
            print("  institutions: these acts play out in another way in today's game, so look at them with the code of their time")
        print("  done:", Counter(str(a.get("do")) for y in x["turns"] for a in y["acts"] or ()).most_common(12))


def publish(stage):
    """What was asked and answered, without anything that says who paid for it."""
    to = PUBLISHED / stage
    to.mkdir(parents=True, exist_ok=True)
    for f in sorted((OUT / stage / "histories").glob("*.json")):
        with gzip.GzipFile(to / f"{f.stem.replace(' ', '_')}.json.gz", "wb", mtime=0) as z:
            z.write(f.read_bytes())
    s = STAGES[stage]
    for v in s["versions"]:
        (to / f"rules_{'_'.join(v.split())}.txt").write_text(page.rules(first.morning(s["valleys"][0], v).g))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage", choices=list(STAGES), required=True)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--read", action="store_true")
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--cap", type=float, help="dollars")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    s = STAGES[a.stage]
    if a.read:
        tell(a.stage)
        if a.publish:
            publish(a.stage)
        return
    if a.dry:
        at = hosts(s["models"])
        for v in s["versions"]:
            t = Table(None, s["valleys"][0], v)
            t.ask = stand_in(t)
            t.play(min(s["days"], 60))
            n, size = len(t.turns), sum(len(x["page"]) + len(page.rules(t.g)) + 2600 for x in t.turns) / before.LETTERS
            for m in s["models"]:
                h = at[m]
                low, high = ((size * h.price_in + n * out * h.price_out) / 1e6 for out in (1500, 5000))
                print(f"{m}, {v}: about {n} answers, {size / n:.0f} tokens read for each, ${low:.2f} to ${high:.2f}")
        return
    if not (a.spend_approved and a.cap):
        raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
    committed()
    from scripts.swarm.valley import quiz

    if why := quiz.missing(s["models"], s["versions"]):
        raise SystemExit(f"The quiz has not been passed: {why}")
    folder = OUT / a.stage
    with hosted.alone(folder):
        (folder / "histories").mkdir(parents=True, exist_ok=True)
        askers = voices(s["models"], folder, a.cap)
        ledger = askers[s["models"][0]].ledger

        def one(x):
            m, v, n = x
            t = Table(askers[m], n, v)

            def save(t):
                (folder / "histories" / f"{m} {v} {n}.json").write_text(json.dumps(kept(t, m, v, n)))
                print(f"{m} {v} {n}: day {t.g.day - 1} is over, {len(t.turns)} answers | ${ledger.total():.3f}", flush=True)

            try:
                t.play(s["days"], save)
            except (hosted.OverBudget, hosted.Refused, RuntimeError) as e:
                print(f"{m} {v} {n} stopped on day {t.g.day}: {e}. Start it again to go on from here", flush=True)
            except Refused as e:
                print(f"{m} {v} {n} broke on day {t.g.day}: {e}", flush=True)

        with ThreadPoolExecutor(8) as pool:
            list(pool.map(one, histories(a.stage)))
    tell(a.stage)


if __name__ == "__main__":
    main()
