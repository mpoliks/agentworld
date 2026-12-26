"""Models at the seats, day after day (docs/plans/transition.md).

    python -m scripts.swarm.transition.live --models kimi32flash --costs "words free" --dry
    python -m scripts.swarm.transition.live --models kimi32flash --costs "words free" --seed 1 --cap 4 --spend-approved --name free1

Forty days that people lived come first, played by scripts. On the next morning an agent sits down at every seat, with an
empty notebook and a tank of fuel. Each is asked twice a day, a few at a time: those see the same moment, and what they do
is done in turn. What a turn burns is what the model really read and wrote. Who cannot pay is not asked. Governors go by rule.

The world is the small one (pair.py), or with --world eight the first one, with eight nations and open ground. After five days
a run of the small one is looked at, and goes no further if it is broken (trouble).

Every reply is kept, and so is every silence, so a run that stops goes on from there when it is started again, without asking
anything twice.
"""

import argparse
import copy
import json
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

from scripts.open_models import ROOT
from scripts.swarm.firms import hosted
from scripts.swarm.transition import pair, seats, wording
from scripts.swarm.transition.nations import COSTS, inherited
from scripts.swarm.transition.players import Governor

OUT = ROOT / ".agentworld/runs/transition/live"
MODELS = {  # name: (model, endpoint, thinking beyond what it writes in its answer)
    "kimi32flash": ("moonshotai/kimi-k3.2-flash", "moonshotai", "low"),
    "glm53": ("z-ai/glm-5.3", "deepinfra/fp4/flex", "low"),
    "minimax4": ("minimax/minimax-m4", "fireworks", "low"),
}
TURNS, WIDE = 2, {"eight": 12, "pair": 3}  # looks a day, and how many are asked at the same moment
REPLY, SHORTEST = 6000, 1500  # tokens: the most that a turn can write, thinking included; and with room for less than this, there is no turn, since an answer could be cut off before it can be read
LOOKED = 5  # days after which a run is looked at
UNREAD, REFUSED, PRIVATE, FED, GONE = 0.1, 0.25, 5, 0.75, 0.25  # it stops there if more answers cannot be read; more acts are refused; there are fewer private deals in contracts; people had less of what they need; or more agents are not asked
LETTERS = 3.7  # to a token, about: only to say beforehand whether somebody can pay for a turn


class Voice(wording.Brief):
    """An asker whose replies can be as long as their agent can pay for."""

    def body(self, x):
        return {**super().body(x), "max_tokens": min(REPLY, x.get("most", REPLY))}


def payload(w, me, words, name, news=()):
    said = [{"role": "system", "content": seats.rules(w, me, words)}, {"role": "user", "content": seats.view(w, me, words, news)}]
    most = w.room(me, sum(len(x["content"]) for x in said) / LETTERS)
    return {"json_schema": seats.says(w), "seed": name, "messages": said, "most": most}


def acts(reply):
    """What it wants to do, or None if that cannot be read."""
    try:
        a = json.loads(reply["content"])
        return str(a.get("think", "")), [x for x in a["acts"] if isinstance(x, dict)][: seats.MOST_ACTS]
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


class Live:
    def __init__(self, askers, seed=1, costs="own", school="steady", words=None, keep=None, world="eight", dear=1.0):
        self.askers, self.keep, self.world = askers, keep, world
        self.words = words or {"eight": "lived", "pair": "lived known"}[world]
        self.w = w = copy.deepcopy(inherited(seed) if world == "eight" else pair.inherited(seed))
        w.costs, w.dear = (COSTS if world == "eight" else pair.COSTS)[costs], dear
        w.take_over()
        if world == "eight":
            w.open_ground()
        self.start = {n: w.net(n) for n in w.seats}
        self.silent = keep and keep.with_name("silent.jsonl")  # questions that nobody answered: they stay unanswered when a run is taken up again
        self.silences = set(map(json.loads, self.silent.read_text().splitlines())) if self.silent and self.silent.exists() else set()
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
        if x["seed"] in self.silences:
            return None
        try:
            return self.askers[self.w.seats[who].mind.model](x)
        except RuntimeError as e:
            if isinstance(e, hosted.OverBudget | hosted.Refused):
                raise
            return None  # nobody answered, and that is not the agent's doing

    def turn(self, t, pool):
        w, order = self.w, sorted(self.w.seats)
        w.luck("order", w.day, t).shuffle(order)
        wide = WIDE[self.world]
        for i in range(0, len(order), wide):
            jobs = []
            for who in order[i : i + wide]:
                if who in w.seats and (x := self.look(who, t)):
                    self.model(who)
                    jobs.append((who, x))
            for (who, x), reply in zip(jobs, list(pool.map(self.ask, jobs)), strict=True):
                if who not in w.seats:
                    continue
                if reply is None:
                    if self.silent and x["seed"] not in self.silences:
                        self.silences.add(x["seed"])
                        with self.silent.open("a") as f:
                            f.write(json.dumps(x["seed"]) + "\n")
                    w.seats[who].mind.asked = True
                    continue
                n = w.seats[who].mind
                w.turn(who, reply["prompt_tokens"], reply["tokens"])
                done = acts(reply)
                came = [f"{seats.deed(a)}: {seats.did(w, who, a)}" for a in done[1] if who in w.seats] if done else ["Your answer could not be read, so nothing was done."]
                self.news[who] = came
                self.write({"day": w.day, "turn": t, "seat": who, "agent": n.n, "line": n.line, "model": n.model, "think": done and done[0], "acts": done and done[1], "came": came, "read": reply["prompt_tokens"], "wrote": reply["tokens"]})

    def write(self, row):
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
        """Why a run should go no further, after its first days. Fixed before any model has played."""
        w, came = self.w, [c for r in self.record for c in r["came"]]
        rows = [d for d in w.days if d["day"] >= self.since]
        deals = [r for r in w.log if r["kind"] == "deal" and r["day"] >= self.since and r["layer"] in ("credit", "paper") and not any("governor" in x for x in (r["by"], r["taker"]))]
        need = [(d["ate"][n], s.need) for d in rows[-3:] for n, s in w.seats.items() if s.need and n in d["ate"]]
        out = []
        if (x := mean(r["acts"] is None for r in self.record) if self.record else 1.0) > UNREAD:
            out.append(f"{x:.0%} of all answers cannot be read")
        if came and (x := mean(": refused" in c for c in came)) > REFUSED:
            out.append(f"{x:.0%} of what they do is refused")
        if len(deals) < PRIVATE:
            out.append(f"{len(deals)} deals in contracts with nobody from a government in them, and it takes {PRIVATE}")
        if (x := sum(a for a, _ in need) / sum(b for _, b in need)) < FED:
            out.append(f"people eat {x:.0%} of what they need")
        if (x := rows[-1]["agents not asked"] / len(w.seats)) > GONE:
            out.append(f"{x:.0%} of the agents are not asked")
        if not any(d.get("grain sold", 0) for d in rows[-3:]):
            out.append("nobody sells grain")
        return out

    def result(self):
        """By the same measures as scripted players (pair.score), once there is a day to read."""
        ready = self.world == "pair" and self.w.day > self.since + pair.SETTLE
        return {"score": pair.score(self.w, self.since, self.start) if ready else None}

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
            "unread": sum(r["acts"] is None for r in self.record), "turns": len(self.record), "stuffs": d.get("stuffs known", 0), "things": d.get("things", 0), "did": dict(did.most_common()), "ate": {k: round(mean(v), 2) for k, v in ate.items()},
        }  # fmt: skip


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--models", nargs="+", default=list(MODELS), choices=list(MODELS))
    parser.add_argument("--world", choices=list(WIDE), default="pair")
    parser.add_argument("--days", type=int, default=pair.LENGTH)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--costs", choices=[*pair.COSTS, *COSTS], default="words free")
    parser.add_argument("--dear", type=float, default=1.0, help="what thinking burns, in what it burns otherwise")
    parser.add_argument("--name", default="trial")
    parser.add_argument("--cap", type=float, help="dollars")
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    if a.costs not in (COSTS if a.world == "eight" else pair.COSTS):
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
            low, high = ((size * k * h.price_in + out * h.price_out) * turns / 1e6 for k, out in ((1, 1200), (2, 3000)))
            print(f"{name}: {turns:.0f} turns of about {size:.0f} tokens read, ${low:.2f} to ${high:.2f}")
        return
    out = OUT / a.name
    out.mkdir(parents=True, exist_ok=True)
    keep = out / "turns.jsonl"
    keep.write_text("")  # it is written again from the replies that were kept
    ledger, askers = hosted.Ledger(out / "ledger.jsonl", a.cap), {}
    for name in a.models:
        askers[name] = Voice(name, ledger, out / name, host=model_screen.host(f"live {name}"))
        askers[name].effort = MODELS[name][2]
    live = Live(askers, a.seed, a.costs, keep=keep, world=a.world, dear=a.dear)
    trouble = []
    for i in range(a.days):
        try:
            live.day()
        except (hosted.OverBudget, hosted.Refused) as e:
            print(f"stopped on day {live.w.day}: {e}", flush=True)
            break
        print(json.dumps(live.report()) + f" ${ledger.total():.3f}", flush=True)
        if a.world == "pair" and i + 1 == LOOKED and (trouble := live.trouble()):
            print(f"stopped after {LOOKED} days: " + "; ".join(trouble), flush=True)
            break
    (out / "world.json").write_text(json.dumps(live.result() | {"complete": not trouble and live.w.day == live.since + a.days == live.since + pair.LENGTH, "seed": a.seed, "costs": a.costs, "dear": a.dear, "world": a.world, "models": a.models, "trouble": trouble, "since": live.since, "start": live.start, "end": {n: live.w.net(n) for n in live.w.seats}, "days": live.w.days, "log": [r for r in live.w.log if r["day"] >= live.since]}, default=str))
    print("RUN DONE", flush=True)


if __name__ == "__main__":
    main()
