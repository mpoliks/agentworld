"""Models at the seats, day after day (docs/plans/transition.md).

    python -m scripts.swarm.transition.live --models kimi32flash --costs "words free" --dry
    python -m scripts.swarm.transition.live --models kimi32flash --costs "words free" --seed 1 --cap 4 --spend-approved --name free1

Forty days that people lived come first, played by scripts. On the next morning an agent sits down at every seat, with an
empty notebook and a tank of fuel. Each is asked twice a day, a few at a time: those see the same moment, and what they do
is done in turn. What a turn burns is what the model really read and wrote. Who cannot pay is not asked. Governors go by rule.

The world is the small one (pair.py), or with --world eight the first one, with eight nations and open ground. After five
days and after ten a run of the small one is looked at, and goes no further if it is broken (trouble).

Every reply is kept, so a run that stops goes on from there when it is started again, without asking anything twice. If nobody
answers a question, the run pauses before anything of that moment is done: a silence is a fault of the line and not a decision.
"""

import argparse
import copy
import json
import re
import subprocess
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

from scripts.open_models import ROOT
from scripts.swarm.firms import hosted
from scripts.swarm.transition import pair, seats, wording
from scripts.swarm.transition.nations import COSTS, inherited
from scripts.swarm.transition.players import Governor
from scripts.swarm.transition.world import plain

OUT = ROOT / ".agentworld/runs/transition/live"
MODELS = {  # name: (model, endpoint, thinking beyond what it writes in its answer)
    "kimi32flash": ("moonshotai/kimi-k3.2-flash", "moonshotai", "low"),
    "glm53": ("z-ai/glm-5.3", "deepinfra/fp4/flex", "low"),
    "minimax4": ("minimax/minimax-m4", "fireworks", "low"),
    "haiku55": ("anthropic/claude-haiku-5.5", "anthropic", "low"),
    "gpt6luna": ("openai/gpt-6-luna", "openai/flex", "low"),
    "deepseek41": ("deepseek/deepseek-v4.1-flash-1214", "relace/fp8", "low"),
    "intellect4": ("prime-intellect/intellect-4", "primeintellect/mxfp8", "low"),
    "mistral5flash": ("mistralai/mistral-5-flash", "mistral/zdr", "low"),
}
TURNS, WIDE = 2, {"eight": 12, "pair": 3}  # looks a day, and how many are asked at the same moment
REPLY, SHORTEST = 16000, 1500  # tokens: the most that a turn can write, thinking included; and with room for less than this, there is no turn, since an answer could be cut off before it can be read
LOOKED = (5, 10)  # days after which a run is looked at. The second is when a tank that nobody ever filled runs dry
UNREAD, REFUSED, FED, GONE, DRY = 0.1, 0.25, 0.75, 0.25, 3  # it stops there if more answers cannot be read; more acts are refused; people had less of what they need; or more agents are not asked, or have fuel for fewer days and never took any
LETTERS = 3.7  # to a token, about: only to say beforehand whether somebody can pay for a turn


class Voice(wording.Brief):
    """An asker whose replies can be as long as their agent can pay for."""

    def body(self, x):
        return {**super().body(x), "max_tokens": min(REPLY, x.get("most", REPLY))}


def paced(asker, gap):
    """No more than one question in so many seconds. Only what is really sent waits, and not what was answered before."""
    lock, send, free = threading.Lock(), asker.send, [0.0]

    def later(sent):
        with lock:
            at = max(time.monotonic(), free[0])
            free[0] = at + gap
        time.sleep(max(0.0, at - time.monotonic()))
        return send(sent)

    asker.send = later
    return asker


def payload(w, me, words, name, news=()):
    said = [{"role": "system", "content": seats.rules(w, me, words)}, {"role": "user", "content": seats.view(w, me, words, news)}]
    most = w.room(me, sum(len(x["content"]) for x in said) / LETTERS)
    return {"json_schema": seats.says(w, words), "seed": name, "messages": said, "most": most}


def acts(reply):
    """What it wants to do, or None if that cannot be read. To do nothing is a choice, and has to be said in the right form."""
    try:
        a = json.loads(reply["content"])
        do = a["acts"]
        if not isinstance(do, list) or not all(isinstance(x, dict) and isinstance(x.get("do"), str) and x["do"] for x in do):
            return None
        return str(a.get("think", "")), [seats.heard(x) for x in do]
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


class Paused(RuntimeError):
    """A question that nobody answered."""


def carry(w, who, reply, done):
    """The agent burns what it read and wrote, and then does what it wants to."""
    w.turn(who, reply["prompt_tokens"], reply["tokens"])
    if done is None:
        return ["Your answer could not be read, so nothing was done."]
    came = [f"{seats.deed(a)}: {seats.did(w, who, a)}" for a in done[1][: seats.MOST_ACTS] if who in w.seats]
    return came + [f"the last {len(done[1]) - seats.MOST_ACTS} things were left undone, since {seats.MOST_ACTS} are the most"] * (len(done[1]) > seats.MOST_ACTS)


def late(before, who, reply, done, came):
    """What was refused, but would have gone through if nobody had acted since this agent looked. That is no mistake of its own."""
    alone = carry(copy.deepcopy(before), who, reply, done)
    return [c.replace(": refused: ", ": too late, others were faster: ", 1) if ": refused: " in c and ": refused: " not in a else c for c, a in zip(came, alone, strict=False)] + came[len(alone) :]


def own(w, me, pays):
    """That a formula speaks of what somebody's own land sells or of what is paid on a contract that they hold."""
    of = {me, *(f.name for f in w.fields.values() if me in (f.owner, f.run))}
    return any(n in of for n in re.findall(r"""sales\(["']?(\w+)""", pays)) or any(int(n) in w.contracts and w.contracts[int(n)].held.get(me) and w.contracts[int(n)].by != me for n in re.findall(r"(?:paid|worth)\((\d+)", pays))


def meant(record):
    """Every offer with a promise in it beside what the agent wrote for itself, for somebody to read before the run is read. An
    offer the wrong way round goes through without any complaint, and would look like a choice."""
    out = ["# What they offered, and what they meant", ""]
    for r in record:
        for a, came in zip(r["acts"] or (), r["came"], strict=False):
            if a.get("do") == "offer" and "refused" not in came and "promise" in came:
                out += [f"- day {r['day']}, {r['seat']}" + (" **LOOK**: it asks for what its own land or contracts bring" if came in r.get("odd", ()) else ""), f"  - meant: {' '.join(str(r['think']).split())}", f"  - {came}"]
    return "\n".join(out) + "\n"


class Live:
    def __init__(self, askers, seed=1, costs="own", school="steady", words=None, keep=None, world="eight", dear=1.0):
        self.askers, self.keep, self.world = askers, keep, world
        self.words = words or {"eight": "lived", "pair": "lived known"}[world]
        self.w = w = copy.deepcopy(inherited(seed) if world == "eight" else pair.inherited(seed))
        w.costs, w.dear = (COSTS if world == "eight" else pair.PLAYED)[costs], dear
        w.take_over()
        if world == "eight":
            w.open_ground()
        self.start = {n: w.net(n) for n in w.seats}
        self.slots, self.catalogue = Counter(), set()  # what became of every look that was due; and the offers that somebody has been shown
        self.since, self.news, self.record = w.day, {}, []
        self.governors = [Governor(w, n, school) for n in w.place]
        names = sorted(askers)
        kinds = {}
        for n, s in w.seats.items():
            kinds.setdefault(s.kind, []).append(n)
        i = 0
        for kind in sorted(kinds):  # as many of each trade to each model, as far as that goes
            w.luck("models", kind).shuffle(kinds[kind])
            for n in kinds[kind]:
                w.seats[n].mind.model, i = names[i % len(names)], i + 1

    def model(self, who):
        """A copy runs on what the first runs on, and a firm on what its founder does. A new agent on any."""
        m, founder = self.w.seats[who].mind, self.w.seats[who].founder
        if m.model not in self.askers:
            m.model = self.model(founder) if founder in self.w.seats else self.w.luck("model", m.n).choice(sorted(self.askers))
        return m.model

    def look(self, who, turn):
        x = payload(self.w, who, self.words, f"live:{self.w.seed}:{self.w.day}:{turn}:{who}", self.news.get(who, ()))
        return x if x["most"] >= SHORTEST else None

    def ask(self, job):
        who, x = job
        try:
            return self.askers[self.w.seats[who].mind.model](x)
        except RuntimeError as e:
            if isinstance(e, hosted.OverBudget | hosted.Refused):
                raise
            raise Paused(f"nobody answered {x['seed']}") from e

    def turn(self, t, pool):
        w, order = self.w, sorted(self.w.seats)
        w.luck("order", w.day, t).shuffle(order)
        wide, due = WIDE[self.world], self.slots.total() + len(order)
        for i in range(0, len(order), wide):
            jobs = []
            for who in order[i : i + wide]:
                if who not in w.seats:
                    self.slot(t, who, "gone")
                elif x := self.look(who, t):
                    self.model(who)
                    book = seats.shown(w, x["messages"][1]["content"], self.words)
                    self.list(book)
                    jobs.append((who, x, book))
                else:
                    self.slot(t, who, "no fuel")
            replies = list(pool.map(self.ask, [j[:2] for j in jobs]))  # all of them, or the run pauses here
            before = copy.deepcopy(w) if len(jobs) > 1 else None
            for k, ((who, _, book), reply) in enumerate(zip(jobs, replies, strict=True)):
                if who not in w.seats:
                    self.slot(t, who, "gone")
                    continue
                n, done, log = w.seats[who].mind, acts(reply), len(w.log)
                still = {o["offer"]: w.offers[o["offer"]].times for o in book if o["offer"] in w.offers}
                came = carry(w, who, reply, done)
                if k and any(": refused: " in c for c in came):
                    came = late(before, who, reply, done, came)
                self.news[who] = came
                odd = [c for c in came if (m := re.search(r"offer (\d+) is up", c)) and (o := w.offers.get(int(m[1]))) and o.want.promise and own(w, who, o.want.promise[1].pays)]
                self.slot(t, who, "answered" if done else "unread", {
                    "agent": n.n, "line": n.line, "model": n.model, "think": done and done[0], "acts": done and done[1], "came": came, "odd": odd, "read": reply["prompt_tokens"], "wrote": reply["tokens"],
                    "shown": [{**o, "left": still.get(o["offer"], 0)} for o in book], "log": [log, len(w.log)],
                })  # fmt: skip
        if self.slots.total() != due:
            raise AssertionError(f"{due - self.slots.total()} looks are not accounted for")

    def list(self, book):
        """What an offer was, the first time that somebody is shown it."""
        new = [self.w.offers[o["offer"]] for o in book if o["offer"] not in self.catalogue]
        self.catalogue.update(o.n for o in new)
        if self.keep and new:
            with self.keep.with_name("offers.jsonl").open("a") as f:
                f.writelines(json.dumps({"offer": o.n, "day": self.w.day, "by": o.by, "to": o.to, "times": o.times, "until": o.until, "kind": o.kind, "give": plain(o.give), "want": plain(o.want), "note": o.note}) + "\n" for o in new)

    def slot(self, turn, who, outcome, row=None):
        """Every look that was due leaves one line: answered (which can be with nothing to do), unread, no fuel, or gone."""
        self.slots[outcome] += 1
        row = {"day": self.w.day, "turn": turn, "seat": who, "outcome": outcome, **(row or {})}
        if outcome in ("answered", "unread"):
            self.record.append(row)
        if self.keep:
            with self.keep.open("a") as f:
                f.write(json.dumps(row) + "\n")

    def day(self):
        w = self.w
        for g in self.governors:
            g.act()
        w.window()
        with ThreadPoolExecutor(WIDE[self.world]) as pool:
            for t in range(TURNS):
                self.turn(t, pool)
        n = len(w.log)
        w.night()
        for r in w.log[n:]:
            if r["kind"] == "replaced":  # whoever sits there now has done nothing yet
                self.news.pop(r["by"], None)

    def trouble(self):
        """Why a run should go no further, after its first days. Fixed before any model has played. An answer that came too late is no refusal.
        Only what a model cannot do ends a run, and never what it chooses: that nobody lends, or sells, is something to find out."""
        w, came = self.w, [c for r in self.record for c in r["came"]]
        rows = [d for d in w.days if d["day"] >= self.since]
        filled = {r["seat"] for r in self.record for a in r["acts"] or () if a.get("do") == "fuel"}
        blind = [n for n, s in w.seats.items() if s.need and n not in filled and w.tank(n) < DRY * s.mind.last]
        need = [(d["ate"][n], s.need) for d in rows[-3:] for n, s in w.seats.items() if s.need and n in d["ate"]]
        out = []
        if (x := mean(r["acts"] is None for r in self.record) if self.record else 1.0) > UNREAD:
            out.append(f"{x:.0%} of all answers cannot be read")
        if came and (x := mean(": refused" in c for c in came)) > REFUSED:
            out.append(f"{x:.0%} of what they do is refused")
        if (x := sum(a for a, _ in need) / sum(b for _, b in need)) < FED:
            out.append(f"people eat {x:.0%} of what they need")
        if (x := (rows[-1]["agents not asked"] + len(blind)) / len(w.seats)) > GONE:
            out.append(f"{x:.0%} of the agents are not asked, or let their tank run dry")
        return out

    def result(self):
        """By the same measures as scripted players (pair.score), once there is a day to read."""
        ready = self.world == "pair" and self.w.day > self.since + pair.SETTLE
        deals = [r for r in self.w.log if r["kind"] == "deal" and r["day"] >= self.since and r["layer"] in ("credit", "paper") and not any("governor" in x for x in (r["by"], r["taker"]))]
        return {"score": pair.score(self.w, self.since, self.start) if ready else None, "private deals": len(deals), "of them new promises": sum(bool(r["made"]) for r in deals), "offers that ask for what their maker already has": sum(len(r["odd"]) for r in self.record)}

    def report(self):
        """What a day came to, and what was done by whom."""
        w, d = self.w, self.w.days[-1]
        did = Counter(a.get("do") for r in self.record for a in r["acts"] or ())
        ate = {}
        for n, s in w.seats.items():
            if s.need:
                ate.setdefault(s.mind.model, []).append(w.fed(n))
        return {
            "day": d["day"], "welfare": round(w.welfare(self.since)["welfare"], 3), "claims": round(d["claims"], 1), "kept on": round(d.get("hours of the employed", 0)), "by the day": round(d.get("hours by the day", 0)),
            "not asked": d["agents not asked"], "replaced": sum(r["kind"] == "replaced" for r in w.log), "largest line": round(d["largest line"], 3), "burnt": round(d.get("burnt by agents", 0), 2), "firms": d["firms apart"],
            "unread": sum(r["acts"] is None for r in self.record), "turns": len(self.record), "too late": sum(": too late, " in c for r in self.record for c in r["came"]), "stuffs": d.get("stuffs known", 0), "things": d.get("things", 0), "did": dict(did.most_common()), "ate": {k: round(mean(v), 2) for k, v in ate.items()},
        }  # fmt: skip


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--models", nargs="+", default=list(MODELS), choices=list(MODELS))
    parser.add_argument("--world", choices=list(WIDE), default="pair")
    parser.add_argument("--days", type=int, default=pair.LENGTH)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--costs", choices=[*pair.PLAYED, *COSTS], default="words free")
    parser.add_argument("--pace", type=float, default=0.0, help="seconds between two questions to a model: new accounts may ask some of them 20 times a minute, in all runs together")
    parser.add_argument("--dear", type=float, default=1.0, help="what thinking burns, in what it burns otherwise")
    parser.add_argument("--name", default="trial")
    parser.add_argument("--cap", type=float, help="dollars")
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    if a.costs not in (COSTS if a.world == "eight" else pair.PLAYED):
        raise SystemExit(f"The world {a.world} has no costs called {a.costs}")
    if not a.dry and not (a.spend_approved and a.cap):
        raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
    if not a.dry and subprocess.check_output(["git", "status", "--porcelain", "--", *wording.SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    from scripts.swarm.native import model_screen

    model_screen.MORE.update({f"live {name}": MODELS[name][:2] for name in a.models})
    if a.dry:
        x = Live(dict.fromkeys(a.models), a.seed, a.costs, world=a.world, dear=a.dear)
        w = x.w
        size = mean(len(json.dumps(payload(w, n, x.words, ""))) for n in w.seats) / LETTERS
        for name in a.models:
            h, turns = model_screen.host(f"live {name}"), len(w.seats) * TURNS * a.days / len(a.models)
            low, high = ((size * k * h.price_in + out * h.price_out) * turns / 1e6 for k, out in ((1, 5000), (1.5, 9000)))
            print(f"{name}: {turns:.0f} turns of about {size:.0f} tokens read, ${low:.2f} to ${high:.2f}")
        return
    with hosted.alone(OUT / a.name):  # two runs in one folder would spoil each other's record, and could each spend up to the cap
        run(a, OUT / a.name)


def run(a, out):
    from scripts.swarm.native import model_screen

    keep = out / "turns.jsonl"
    for f in (keep, keep.with_name("offers.jsonl")):
        f.write_text("")  # they are written again from the replies that were kept
    ledger, askers = hosted.Ledger(out / "ledger.jsonl", a.cap), {}
    for name in a.models:
        askers[name] = paced(Voice(name, ledger, out / name, host=model_screen.host(f"live {name}")), a.pace)
        askers[name].effort = MODELS[name][2]
    live = Live(askers, a.seed, a.costs, keep=keep, world=a.world, dear=a.dear)
    trouble = []
    for i in range(a.days):
        try:
            live.day()
        except (hosted.OverBudget, hosted.Refused, Paused) as e:
            print(f"stopped on day {live.w.day}: {e}. Start it again to go on from here", flush=True)
            break
        print(json.dumps(live.report()) + f" ${ledger.total():.3f}", flush=True)
        if a.world == "pair" and i + 1 in LOOKED and (trouble := live.trouble()):
            print(f"stopped after {i + 1} days: " + "; ".join(trouble), flush=True)
            break
    (out / "meant.md").write_text(meant(live.record))
    (out / "world.json").write_text(json.dumps(live.result() | {"complete": not trouble and live.w.day == live.since + a.days == live.since + pair.LENGTH, "seed": a.seed, "costs": a.costs, "dear": a.dear, "world": a.world, "models": a.models, "trouble": trouble, "looks": live.slots, "since": live.since, "start": live.start, "end": {n: live.w.net(n) for n in live.w.seats}, "days": live.w.days, "jobs": [r for r in live.w.jobs if r["day"] >= live.since], "log": [r for r in live.w.log if r["day"] >= live.since]}, default=str))
    print("RUN DONE", flush=True)


if __name__ == "__main__":
    main()
