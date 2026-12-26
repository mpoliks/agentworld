"""Models at the seats, day after day (docs/plans/transition.md).

    python -m scripts.swarm.transition.live --models kimi32flash glm53 --days 5 --dry
    python -m scripts.swarm.transition.live --models kimi32flash glm53 --days 5 --cap 4 --spend-approved --name trial

Forty days that people lived come first, played by scripts. On the next morning an agent sits down at every seat, with an
empty notebook and a tank of fuel. Each is asked twice a day, a dozen at a time: those see the same moment, and what they do
is done in turn. What a turn burns is what the model really read and wrote. Who cannot pay is not asked. Governors go by rule.

Every reply is kept, so a run that stops goes on from there when it is started again, without asking anything twice.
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
from scripts.swarm.transition import seats, wording
from scripts.swarm.transition.nations import COSTS, inherited
from scripts.swarm.transition.players import Governor

OUT = ROOT / ".agentworld/runs/transition/live"
MODELS = {  # name: (model, endpoint, thinking beyond what it writes in its answer)
    "kimi32flash": ("moonshotai/kimi-k3.2-flash", "moonshotai", "low"),
    "glm53": ("z-ai/glm-5.3", "deepinfra/fp4/flex", "low"),
    "minimax4": ("minimax/minimax-m4", "fireworks", "low"),
}
TURNS, WIDE = 2, 12
REPLY, SHORTEST = 6000, 400  # tokens: the most that a turn can write, thinking included; and with room for less than this, there is no turn
LETTERS = 3.7  # to a token, about: only to say beforehand whether somebody can pay for a turn


class Voice(wording.Brief):
    """An asker whose replies can be as long as their agent can pay for."""

    def body(self, x):
        return {**super().body(x), "max_tokens": min(REPLY, x.get("most", REPLY))}


def payload(w, me, words, name, news=()):
    said = [{"role": "system", "content": seats.rules(w, me, words)}, {"role": "user", "content": seats.view(w, me, words, news)}]
    most = w.room(me, sum(len(x["content"]) for x in said) / LETTERS)
    return {"json_schema": seats.SAYS, "seed": name, "messages": said, "most": most}


def acts(reply):
    """What it wants to do, or None if that cannot be read."""
    try:
        a = json.loads(reply["content"])
        return str(a.get("think", "")), [x for x in a["acts"] if isinstance(x, dict)][: seats.MOST_ACTS]
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


class Live:
    def __init__(self, askers, seed=1, costs="agents", school="steady", words="lived", keep=None):
        self.askers, self.words, self.keep = askers, words, keep
        self.w = w = copy.deepcopy(inherited(seed))
        w.costs = COSTS[costs]
        w.take_over()
        w.open_ground()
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
            return None  # nobody answered, and that is not the agent's doing

    def turn(self, t, pool):
        w, order = self.w, sorted(self.w.seats)
        w.luck("order", w.day, t).shuffle(order)
        for i in range(0, len(order), WIDE):
            jobs = []
            for who in order[i : i + WIDE]:
                if who in w.seats and (x := self.look(who, t)):
                    self.model(who)
                    jobs.append((who, x))
            for (who, _), reply in zip(jobs, list(pool.map(self.ask, jobs)), strict=True):
                if who not in w.seats:
                    continue
                if reply is None:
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
        with ThreadPoolExecutor(WIDE) as pool:
            for t in range(TURNS):
                self.turn(t, pool)
        n = len(w.log)
        w.night()
        for r in w.log[n:]:
            if r["kind"] == "replaced":  # whoever sits there now has done nothing yet
                self.news.pop(r["by"], None)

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
            "unread": sum(r["acts"] is None for r in self.record), "turns": len(self.record), "stuffs": d["stuffs known"], "things": d["things"], "did": dict(did.most_common()), "ate": {k: round(mean(v), 2) for k, v in ate.items()},
        }  # fmt: skip


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--models", nargs="+", default=list(MODELS), choices=list(MODELS))
    parser.add_argument("--days", type=int, default=5)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--costs", choices=list(COSTS), default="agents")
    parser.add_argument("--name", default="trial")
    parser.add_argument("--cap", type=float, help="dollars")
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    if not a.dry and not (a.spend_approved and a.cap):
        raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
    if not a.dry and subprocess.check_output(["git", "status", "--porcelain", "--", *wording.SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    from scripts.swarm.native import model_screen

    model_screen.MORE.update({f"live {name}": MODELS[name][:2] for name in a.models})
    if a.dry:
        w = Live(dict.fromkeys(a.models), a.seed, a.costs).w
        size = mean(len(json.dumps(payload(w, n, "lived", ""))) for n in w.seats) / LETTERS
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
    live = Live(askers, a.seed, a.costs, keep=keep)
    for _ in range(a.days):
        try:
            live.day()
        except (hosted.OverBudget, hosted.Refused) as e:
            print(f"stopped on day {live.w.day}: {e}", flush=True)
            break
        print(json.dumps(live.report()) + f" ${ledger.total():.3f}", flush=True)
    (out / "world.json").write_text(json.dumps({"seed": a.seed, "costs": a.costs, "models": a.models, "since": live.since, "days": live.w.days, "log": [r for r in live.w.log if r["day"] >= live.since]}, default=str))
    print("RUN DONE", flush=True)


if __name__ == "__main__":
    main()
