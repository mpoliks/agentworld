"""A run of models, played again from the answers that were kept, for somebody to watch (docs/plans/transition.md).

    python -m scripts.swarm.transition.replay today=i4-2-today free=i4-2-free led=i4-2-free-led luna-today=luna-2-today --to .agentworld/runs/transition/replay

Nothing is asked and nothing is spent: an answer that was not kept ends the replay there, so a run can be watched while it is
still being played. What the page shows is what the world did. For each run there is one file with every day (who has what
after every turn, what was said and done, what was paid at night) and one file a day with what each agent was shown and all
that it thought.

    python -m scripts.swarm.transition.replay today=i4-2-today free=i4-2-free led=i4-2-free-led --records --table

does the same for somebody who has only this repository, from the answers in outputs/transition/run_2, and prints each day.
Answers fit only the world in which they were given: commit.txt beside them says which code that was.
"""

import argparse
import json
import lzma
import shutil
import subprocess
import tempfile
from dataclasses import asdict
from pathlib import Path

from scripts.open_models import ROOT
from scripts.swarm.firms import hosted
from scripts.swarm.native import model_screen
from scripts.swarm.transition import live, pair
from scripts.swarm.transition.players import Governor

PAGE = Path(__file__).with_name("replay_page.html")
RECORDS = ROOT / "outputs/transition/run_2"  # the answers as they are published, five days of a run in a file
LOT = 120
PRIVATE = ("cost", "served", "retries")  # what a host calls an answer, and what it took for it, say nothing about the world
KEPT = ("price", "wage", "claims", "layers", "hours of the employed", "hours by the day", "harvested", "eaten", "short", "burnt by agents", "agents not asked", "firms apart", "live contracts", "owed")


def published(name):
    """Where the answers of a run are, or will be. An older run lies in a folder of its own."""
    return next(iter(sorted(RECORDS.parent.glob(f"run_*/{name}"))), RECORDS / name)


class Kept(live.Voice):
    """An asker that has only what was answered already."""

    def __init__(self, name, folder, host=None):
        super().__init__(name, hosted.Ledger(folder / "nothing.jsonl", 0.0), folder, host=host or listed(name))
        self.effort = live.MODELS[name][2]

    def attempt(self, sent):
        raise hosted.Refused("this was not answered yet")


def listed(model):
    """Who answers for a model, at what price: a question names both."""
    model_screen.MORE[f"live {model}"] = live.MODELS[model][:2]
    return model_screen.host(f"live {model}")


def answers(name, model, records=False):
    """All that was answered in a run, a line each: from where it is being played, or as it was published."""
    if records:
        return "".join(lzma.decompress(f.read_bytes()).decode() for f in sorted(published(name).glob("*.jsonl.xz")))
    kept = live.OUT / name / model / "replies.jsonl"
    text = kept.read_text() if kept.exists() else ""
    return text[: text.rfind("\n") + 1]  # the last line may still be being written


def pack(name, model, paused=False):
    """Publish the answers of a run. Of one that is still being played, only days that are over; of one that is paused, all."""
    lines = answers(name, model).splitlines()
    if not paused and not (live.OUT / name / "world.json").exists():
        lines = lines[: len(lines) // LOT * LOT]
    (RECORDS / name).mkdir(parents=True, exist_ok=True)
    for i in range(0, len(lines), LOT):
        kept = [json.loads(x) for x in lines[i : i + LOT]]
        text = "".join(json.dumps({"request": r["request"], "reply": {k: v for k, v in r["reply"].items() if k not in PRIVATE}}) + "\n" for r in kept)
        to = RECORDS / name / f"{i // LOT:02}.jsonl.xz"
        if not to.exists() or lzma.decompress(to.read_bytes()).decode() != text:
            to.write_bytes(lzma.compress(text.encode(), preset=9))
    (RECORDS / name / "host.json").write_text(json.dumps(asdict(listed(model)), indent=1) + "\n")  # as it is listed today, and it will not always be
    (RECORDS / name / "commit.txt").write_text(subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    print(f"{name}: {len(lines)} answers published", flush=True)


def short(x):
    return round(x, 2) if isinstance(x, float) else {k: short(v) for k, v in x.items()} if isinstance(x, dict) else [short(v) for v in x] if isinstance(x, list | tuple) else x


def have(w):
    """What everybody has at this moment: nation, own coin, other coin, grain, hours, tank, and all they own less what they owe, in grain."""
    return {n: short([s.nation, s.purse[s.nation], {k: v for k, v in s.purse.items() if k != s.nation and v > 0.005}, s.grain, s.hours, w.tank(n) if w.minds and s.mind else None, w.net(n)]) for n, s in w.seats.items()}


def held(w):
    """Every promise that is out: who holds how many units of it, what a unit was last sold for, and what is owed on it."""
    return {c.n: [short({h: u for h, u in c.held.items() if u > 1e-9 and h != c.by}), short(c.price or 0.0), short(sum(c.owed.values()))] for c in w.live() if c.out() > 1e-9 or sum(c.owed.values()) > 1e-6}


def rates(w):
    return {n: short([w.rate("grain", n), w.rate("hours", n)]) for n in w.place}


def told(w, a, b=None):
    return [{k: short(v) for k, v in r.items() if k != "day" and v not in (None, "", [], ())} for r in w.log[a:b]]


class Payments:
    """Who pays whom at night, on what. The log keeps only the sums."""

    def __init__(self, w):
        self.w, self.rows = w, []

    def __enter__(self):
        w, pay = self.w, self.w.pay

        def seen(c, holder, amount, late=False):
            got = pay(c, holder, amount, late)
            if got > 0.005:
                self.rows.append([c.by, holder, round(got, 2), c.coin, c.n])
            return got

        w.pay = seen
        return self.rows

    def __exit__(self, *_):
        del self.w.pay


def dawn(w):
    return {"day": w.day, "have": have(w), "held": held(w), "rates": rates(w), "ground": {f.name: [f.run, short(f.ground), w.phase(f.name)] for f in w.fields.values()}}


def dusk(w, d, rows, a):
    row = w.days[-1]
    return d | {"pays": rows, "night": told(w, a), "row": {k: short(row.get(k, 0)) for k in KEPT} | {"ate": short(row["ate"])}}


def past(seed, costs):
    """The forty days of people, day by day. It has to come out as the world that the agents were given."""
    w = pair.World(seed, pair.replace(pair.PEOPLES, direct=costs.direct), pair.TWO, bond=pair.BOND, local=True, stands=2, steady=True)
    players, governors, days = pair.seat(w, pair.PEOPLE), [Governor(w, n) for n in w.place], []
    for i in range(pair.PAST):
        w.lasting = i == pair.PAST - 1
        d, a = dawn(w), len(w.log)
        with Payments(w) as rows:
            pair.day(w, players, governors=governors)
        days.append(dusk(w, d | {"people": True}, rows, a))
    if w.log != pair.inherited(seed, costs.direct).log:
        raise AssertionError("this is not the past that the agents were given")
    return days


class Watched(live.Live):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.days, self.minds, self.heard, self.at, self.offers = [], {}, {}, len(self.w.log), {}

    def ask(self, job):
        self.heard[job[0]] = reply = super().ask(job)
        return reply

    def slot(self, turn, who, outcome, row=None):
        super().slot(turn, who, outcome, row)
        step = {"seat": who, "turn": turn, "is": outcome}
        if row:
            step |= {"think": row["think"], "came": row["came"], "acts": [{k: v for k, v in a.items() if v not in ("", 0, None, [])} for a in row["acts"] or ()], "wrote": row["wrote"], "ev": told(self.w, *row["log"]), "have": have(self.w)}
            self.minds.setdefault(self.w.day, {})[f"{who} {turn}"] = [self.saw.get(who, ""), self.heard[who]["reasoning"]]
        self.steps.append(step)

    def look(self, who, turn):
        x = super().look(who, turn)
        self.saw[who] = x["messages"][1]["content"] if x else ""
        return x

    def list(self, book):
        super().list(book)
        for o in book:
            if o["offer"] in self.w.offers:
                x = self.w.offers[o["offer"]]
                self.offers.setdefault(x.n, {"by": x.by, "give": live.plain(x.give), "want": live.plain(x.want), "times": x.times, "note": x.note, "to": x.to, "day": self.w.day})

    def turn(self, t, pool):
        if t == 0:
            self.first = told(self.w, self.at)  # what governors did, before anybody was asked
        super().turn(t, pool)
        if t == live.TURNS - 1:
            self.end, self.paying = len(self.w.log), Payments(self.w)
            self.rows = self.paying.__enter__()

    def day(self):
        w = self.w
        self.at, self.steps, self.saw, self.first, self.paying = len(w.log), [], {}, [], None
        d = dawn(w)
        d["steps"] = self.steps
        try:
            super().day()
        except (hosted.Refused, live.Paused):
            self.days.append(d | {"first": self.first, "open": True})
            raise
        finally:
            if self.paying:
                self.paying.__exit__()
        self.days.append(dusk(w, d | {"first": self.first}, self.rows, self.end))


def play(name, model, costs, seed, dear, length=pair.LENGTH, records=False):
    """Everything about one run that the page needs, and what each agent saw and thought."""
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "replies.jsonl").write_text(answers(name, model, records))
        host = hosted.Host(**json.loads((published(name) / "host.json").read_text())) if records else None
        x = Watched({model: Kept(model, folder, host)}, seed, costs, world="pair", dear=dear)
        for _ in range(length):
            try:
                x.day()
            except hosted.Refused:
                break
    if not x.record:
        code = published(name) / "commit.txt"
        raise SystemExit(f"{name}: no answer fits what this code would ask. " + (f"It was played with other code: git checkout {code.read_text().strip()}" if code.exists() else "Was it played with other code?"))
    w = x.w
    done = (published(name) if records else live.OUT / name) / "world.json"
    whole = len(x.days) == length and not x.days[-1].get("open")
    if done.exists() and whole and json.loads(done.read_text())["end"] != json.loads(json.dumps({n: w.net(n) for n in w.seats})):
        raise AssertionError(f"{name} does not come out as it was played")
    out = {
        "model": model, "costs": costs, "seed": seed, "since": x.since, "whole": whole,
        "seats": {n: [s.kind, s.need or 0] for n, s in w.all.items() if s.kind != "governor"}, "nations": {n: list(p.farms + p.workers + p.investors + p.banks + p.dealers) for n, p in w.place.items()},
        "fields": {f.name: f.nation for f in w.fields.values()},
        "contracts": {c.n: {"by": c.by, "pays": c.terms.pays, "what": c.terms.what, "coin": c.coin, "first": c.terms.first, "last": c.terms.last, "every": c.terms.every, "demand": c.terms.on_demand, "units": short(c.units), "note": c.note, "level": c.level, "born": c.born} for c in w.contracts.values()},
        "offers": short(x.offers), "days": past(seed, pair.EVERY[costs]) + x.days,
    }  # fmt: skip
    return out, x.minds


SHOWN = {"jobs": "hours of the employed", "by day": "hours by the day", "harvest": "harvested", "eaten": "eaten", "short": "short", "claims": "claims", "layers": "layers"}


def table(label, out):
    """Every day that is over, from the last five of people on."""
    print(f"\n{label}\n{'day':>4}" + "".join(f"{k:>9}" for k in SHOWN) + "    grain costs, by nation")
    for d in out["days"]:
        if d["day"] > pair.PAST - 5 and d.get("row") and not d.get("open"):
            print(f"{d['day']:>4}" + "".join(f"{d['row'][k]:>9.2f}" for k in SHOWN.values()) + "    " + ", ".join(f"{n} {r[0]}" for n, r in d["rates"].items()))


def write(to, label, name, model, costs, seed, dear, records=False):
    out, minds = play(name, model, costs, seed, dear, records=records)
    (to / "minds" / label).mkdir(parents=True, exist_ok=True)
    (to / f"{label}.json").write_text(json.dumps(out, separators=(",", ":"), default=str))
    for day, x in minds.items():
        (to / "minds" / label / f"{day}.json").write_text(json.dumps(x, separators=(",", ":")))
    print(f"{label}: day {out['days'][-1]['day']}, {(to / f'{label}.json').stat().st_size // 1000} KB, {sum(len(d.get('steps', ())) for d in out['days'])} turns", flush=True)
    return out


ARMS = {"today": "today", "free": "words free", "led": "words free, led 0.25"}
MODELS = {"": "intellect4", "luna-": "gpt6luna", "m5-": "mistral5flash"}  # what a label begins with says who plays


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", help="today=FOLDER free=FOLDER led=FOLDER, and luna-today=FOLDER and so on for GPT-6 Luna")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--dear", type=float, default=0.25)
    parser.add_argument("--to", type=Path, default=ROOT / ".agentworld/runs/transition/replay")
    parser.add_argument("--records", action="store_true", help="from the published answers, and not from a run on this machine")
    parser.add_argument("--table", action="store_true", help="print every day")
    parser.add_argument("--pack", action="store_true", help="only publish the answers")
    parser.add_argument("--paused", action="store_true", help="with --pack: nobody plays this run now, so publish the unfinished day too")
    a = parser.parse_args()
    a.to.mkdir(parents=True, exist_ok=True)
    for r in a.runs:
        label, name = r.split("=")
        arm = label.rpartition("-")[2]
        model = MODELS[label.removesuffix(arm)]
        if a.pack:
            pack(name, model, a.paused)
            continue
        out = write(a.to, label, name, model, ARMS[arm], a.seed, a.dear, a.records)
        if a.table:
            table(label, out)
    if PAGE.exists() and not a.pack:
        shutil.copy(PAGE, a.to / "index.html")


if __name__ == "__main__":
    main()
