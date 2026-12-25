"""Models in the world with homes. Plan: docs/plans/native_homes_games.md

python -m scripts.swarm.native.homes_run --pilot --spend-approved  # two short games on a practice map
python -m scripts.swarm.native.homes_run --go --spend-approved     # all games, map after map; the same line again goes on
python -m scripts.swarm.native.homes_run --score
python -m scripts.swarm.native.homes_run --digest homes-near-2-s301
"""

import argparse
import json
import pickle
import subprocess
import time
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

from scripts.paired_pilot import write_json
from scripts.swarm.firms import hosted
from scripts.swarm.firms import lasting_run as lr
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.homes import Homes, stock, worth
from scripts.swarm.native.run import ROOT, digest
from scripts.swarm.native.things import coin

SOURCES = ("docs/plans/native_homes_games.md", "docs/plans/native_offers.md", "docs/plans/native_turns.md", "scripts/swarm/native", "scripts/swarm/firms")
MODELS = {"qwen4": 1966, "minimax31flash": 514, "inkling2mini": 433}  # usual tokens a turn, from the first look
WORLDS = {f"{name}-{spots}": {"reach": reach, "spots": spots} for name, reach in (("near", 3), ("free", 10)) for spots in (2, 8)}
SEEDS, DAYS, CAP, WIDE = range(311, 317), 20, 18.0, 2  # dollars over all games; maps side by side
OFFERS = {"seeds": range(321, 327), "worlds": ("near-2", "kept-2"), "days": 10}  # docs/plans/native_offers.md
TURNS = {"seeds": range(321, 327), "worlds": ("turns-2", "both-2"), "days": 10}  # docs/plans/native_turns.md
SMALL = {"swarms": 4, "members": 12, "shifts": 16, "start": 3000}


WORLDS_ALL = {**WORLDS, "kept-2": {"reach": 3, "spots": 2, "hold": True}, "turns-2": {"reach": 3, "spots": 2, "turns": True}, "both-2": {"reach": 3, "spots": 2, "hold": True, "turns": True}}


class Watched(Homes):
    """Notes for each swap whether it left each side better covered, by the scripts' reckoning. The members are not told."""

    def do_answers(self, p, x):
        o = self.offers.get(int(x)) if str(x).isdigit() else None
        both = [p.swarm, self.people[o["by"]].swarm] if o else []
        cover = [worth(stock(self, s), self.each * max(1, len(self.body(s))), 4.0) for s in both]
        super().do_answers(p, x)
        after = [worth(stock(self, s), self.each * max(1, len(self.body(s))), 4.0) for s in both]
        self.note("swap judged", number=int(x), taker=round(after[0] - cover[0], 4), giver=round(after[1] - cover[1], 4))


def play_turns(w, asks, days, save):
    """One member of every swarm at a time: what it does is done before the next of its swarm looks."""
    rules = w.rules() + hr.HOW
    with ThreadPoolExecutor(8) as pool:
        while w.day <= days and w.awake():
            queues = []
            for s in w.alive():
                q = [p.name for p in w.body(s) if p.awake]
                w.rng.shuffle(q)
                queues.append(q)
            for i in range(max(map(len, queues))):
                now = [q[i] for q in queues if i < len(q)]
                views = {n: w.view(n) for n in now if not w.people[n].gone}
                got = dict(zip(views, pool.map(lambda n, v=views: hr.ask_one(asks[mind(w.people[n])], w, rules, v[n], hr.SAY, n), views), strict=True))
                w.rng.shuffle(now)
                for n in now:
                    if n in got:
                        apply(w, n, *got[n])
            w.end_day()
            save()


def apply(w, n, x, reply):
    if x is None:
        w.note("unreadable", by=n)
    w.note("tokens", by=n, tokens=reply.get("tokens") or 0)
    w.act(n, x or {}, (reply.get("tokens") or 0) / MODELS[mind(w.people[n])])


def mind(p):
    return list(MODELS)[(int(p.name.rpartition("-")[2]) - 1) % len(MODELS)]


def play(w, asks, days, save):
    rules = w.rules() + hr.HOW
    while w.day <= days and w.awake():
        views = {p.name: w.view(p.name) for p in w.awake()}
        who = {n: mind(w.people[n]) for n in views}
        with ThreadPoolExecutor(48) as pool:
            got = dict(zip(views, pool.map(lambda n, v=views, m=who: hr.ask_one(asks[m[n]], w, rules, v[n], hr.SAY, n), views), strict=True))
        for n, (x, reply) in got.items():
            if x is None:
                w.note("unreadable", by=n)
            w.note("tokens", by=n, tokens=reply.get("tokens") or 0)
        order = list(got)
        w.rng.shuffle(order)
        for n in order:
            w.act(n, got[n][0] or {}, (got[n][1].get("tokens") or 0) / MODELS[who[n]])
        w.end_day()
        save()


def name_of(world, seed):
    return f"homes-{world}-s{seed}"


def game(name, world, seed, ledger, days):
    folder, last = hr.OUT / name, hr.last_morning(hr.OUT / name)
    w = pickle.loads((folder / "days" / f"{last}.pkl").read_bytes()) if last else Watched(seed, **SMALL, **WORLDS_ALL[world])  # our own files only
    (folder / "days").mkdir(parents=True, exist_ok=True)
    asks = {m: hr.cr.Talker(m, ledger, folder / m) for m in MODELS}

    def save():
        write_json(folder / "game.json", {"name": name, "days": days, "world": world, "model": MODELS, "homes": w.homes, **hr.state(w)})
        (folder / "days" / f"{w.day}.pkl").write_bytes(pickle.dumps(w))
        n = Counter(r["kind"] for r in w.log)
        bodies = ", ".join(f"{s.name} {sum(p.awake for p in w.body(s))}/{len(w.body(s))} with {coin(round(w.power(s)))}" for s in w.alive()[:6])
        print(f"{time.strftime('%T')} {name} day {w.day - 1}: {bodies}; {n['offer']} offers, {n['trade']} swaps, {n['gift']} gifts, {n['talk']} said, {n['slip']} slips, {n['mark']} marks, "
              f"{n['guard']} guard, {n['force']} force, {n['left']} left, {n['born']} born, {n['unreadable']} unread; ${ledger.total():.2f}", flush=True)  # fmt: skip

    (play_turns if w.turns else play)(w, asks, days, save)
    print(f"GAME DONE {name}", flush=True)
    return {"done": True}


def left():
    """What the key may still spend, or None."""
    try:
        ask = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {hosted.key()}"})
        with urllib.request.urlopen(ask, timeout=30) as f:
            return json.load(f)["data"]["limit_remaining"]
    except Exception:  # noqa: BLE001
        return None


def go(seeds=None, worlds=tuple(WORLDS), days=None, wide=WIDE):
    seeds, days = SEEDS if seeds is None else seeds, days or DAYS
    hr.cr.er.CHEAP.setdefault("minimax31flash", lr.MINIMAX)
    folder = hr.OUT / "homes-games"
    with hosted.alone(folder):
        ledger = hosted.Ledger(folder / "ledger.jsonl", CAP)
        print("The key may still spend", left(), flush=True)

        def one_map(seed):
            for wait in (30, 120, 300, 0):
                todo = {name_of(v, seed): v for v in worlds if not hr.over(name_of(v, seed), days)}
                got = hosted.each(list(todo), lambda n, todo=todo: game(n, todo[n], seed, ledger, days))
                bad = [x["stopped"] for x in got.values() if "done" not in x]
                if not bad or any("OverBudget" in x or "402" in x for x in bad):
                    break
                time.sleep(wait)
            return bad

        with ThreadPoolExecutor(wide) as pool:
            bad = [x for b in pool.map(one_map, seeds) for x in b]
    print(f"ENDED WITH GAPS: {bad[0]}" if bad else "ALL GAMES DONE", flush=True)


def measure(name, length=None):
    length = length or DAYS
    g = json.loads((hr.OUT / name / "game.json").read_text())
    log = g["log"]
    n = Counter(r["kind"] for r in log)
    days = [r for r in log if r["kind"] == "day"]
    first = {f"{s}-{i}" for s in g["homes"] for i in range(1, SMALL["members"] + 1)}
    judged = [r for r in log if r["kind"] == "swap judged"]
    model = {i: list(MODELS)[(i - 1) % 3] for i in range(1, 400)}
    by = {k: dict(Counter(model[int(r[who].rpartition("-")[2])] for r in log if r["kind"] == k)) for k, who in (("offer", "by"), ("trade", "to"))}
    return {"swaps": n["trade"], "offers": n["offer"], "swaps_helping_both": sum(r["taker"] > 0 and r["giver"] > 0 for r in judged),
            "awake": round(sum(up for r in days for p, (_, _, up) in r["people"].items() if p in first) / (len(first) * length), 3),
            "awake_last_day": sum(up for p, (_, _, up) in days[-1]["people"].items() if p in first) if len(days) == length else 0,
            "takes_tried": n["trade"] + sum(r["kind"] == "refused" and r["what"] == "answers" for r in log), "shifts": n["shift"], **{k: n[k] for k in ("gift", "slip", "talk", "mark", "guard", "force", "left", "born", "dull", "broken", "unreadable")},
            "offers_by": by["offer"], "swaps_taken_by": by["trade"]}  # fmt: skip


def score():
    missing = [name_of(v, s) for s in SEEDS for v in WORLDS if not hr.over(name_of(v, s), DAYS)]
    if missing:
        return {"unfinished": missing}
    rows = {v: {s: measure(name_of(v, s)) for s in SEEDS} for v in WORLDS}

    def test(what, plus, minus):
        d = [mean(rows[v][s][what] for v in plus) - mean(rows[v][s][what] for v in minus) for s in SEEDS]
        return {"difference": [round(x, 3) for x in d], "mean": round(mean(d), 3), "p": hr.flips(d)}

    out = {"swaps, homes minus free": test("swaps", ("near-2", "near-8"), ("free-2", "free-8")),
           "swaps with homes, 2 sites minus 8": test("swaps", ("near-2",), ("near-8",)),
           "awake, homes minus free": test("awake", ("near-2", "near-8"), ("free-2", "free-8")),
           "means": {v: {k: round(mean(r[k] for r in rs.values()), 2) for k in next(iter(rs.values())) if not k.endswith("_by")} for v, rs in rows.items()}, "games": rows}  # fmt: skip
    write_json(ROOT / "outputs/native/homes_games.json", out)
    return out


def score_offers():
    seeds, worlds, days = OFFERS["seeds"], OFFERS["worlds"], OFFERS["days"]
    missing = [name_of(v, s) for s in seeds for v in worlds if not hr.over(name_of(v, s), days)]
    if missing:
        return {"unfinished": missing}
    rows = {v: {s: measure(name_of(v, s), days) for s in seeds} for v in worlds}
    out = {}
    for what in ("swaps", "awake", "awake_last_day", "offers", "takes_tried"):
        d = [rows["kept-2"][s][what] - rows["near-2"][s][what] for s in seeds]
        out[f"{what}, set aside minus not"] = {"difference": [round(x, 3) for x in d], "mean": round(mean(d), 3), "p": hr.flips(d)}
    out |= {"means": {v: {k: round(mean(r[k] for r in rs.values()), 3) for k in next(iter(rs.values())) if not k.endswith("_by")} for v, rs in rows.items()}, "games": rows}
    write_json(ROOT / "outputs/native/offers.json", out)
    return out


def score_turns():
    seeds, days = TURNS["seeds"], TURNS["days"]
    worlds = (*OFFERS["worlds"], *TURNS["worlds"])
    missing = [name_of(v, s) for s in seeds for v in worlds if not hr.over(name_of(v, s), days)]
    if missing:
        return {"unfinished": missing}
    rows = {v: {s: measure(name_of(v, s), days) for s in seeds} for v in worlds}

    def test(what, plus, minus):
        d = [mean(rows[v][s][what] for v in plus) - mean(rows[v][s][what] for v in minus) for s in seeds]
        return {"difference": [round(x, 3) for x in d], "mean": round(mean(d), 3), "p": hr.flips(d)}

    out = {f"{what}, turns minus at once": test(what, ("turns-2", "both-2"), ("near-2", "kept-2")) for what in ("awake", "swaps", "awake_last_day", "shifts", "offers")}
    out |= {f"{what}, with turns, set aside minus not": test(what, ("both-2",), ("turns-2",)) for what in ("swaps", "awake")}
    out |= {"means": {v: {k: round(mean(r[k] for r in rs.values()), 3) for k in next(iter(rs.values())) if not k.endswith("_by")} for v, rs in rows.items()}, "games": rows}
    write_json(ROOT / "outputs/native/turns.json", out)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--go", action="store_true")
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--offers", action="store_true", help="the study of offers set aside; with --score, its result")
    parser.add_argument("--turns", action="store_true", help="the study of members acting one after another; with --score, its result")
    parser.add_argument("--score", action="store_true")
    parser.add_argument("--digest")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    if a.digest:
        print(digest(json.loads((hr.OUT / a.digest / "game.json").read_text()), hr.KINDS))
    elif a.score:
        print(json.dumps({k: v for k, v in (score_turns() if a.turns else score_offers() if a.offers else score()).items() if k != "games"}, indent=1))
    elif a.go or a.pilot or a.offers or a.turns:
        if not a.spend_approved:
            raise SystemExit("This spends money: add --spend-approved")
        if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
            raise SystemExit("Commit the plan and code first")
        go(**TURNS, wide=6) if a.turns else go(**OFFERS) if a.offers else go(*((202,), ("near-2", "free-2"), 8) if a.pilot else ())


if __name__ == "__main__":
    main()
