"""One command for the whole test plan: docs/plans/native_suite.md

python -m scripts.swarm.native.suite --check                     # free: key, credit, what is done, what it will cost
python -m scripts.swarm.native.suite --go --spend-approved       # everything, in order; the same line again goes on where it stopped
python -m scripts.swarm.native.suite --publish                   # commits the results on ws/suite-results and pushes that branch
"""

import argparse
import json
import subprocess
import tarfile
import time
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from scripts.paired_pilot import write_json
from scripts.swarm.firms import hosted
from scripts.swarm.firms import teams_run as staff
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.run import ROOT

SEEDS, DAYS, LOOKS, SQUAD = range(2, 10), 30, 12, 5
TOTAL, SPARE = 45.0, 2.0  # dollars: the stop over all stages, and what is left untouched on the account
RESULTS = ROOT / "outputs/native"
WAITS = (60, 120, 300, 600, 600)  # seconds before a stage that stopped is tried again


# ------------------------------------------------------------------ the three new kinds of swarm
def change(text, *pairs):
    for a, b in pairs:
        assert text.count(a) == 1, (text.count(a), a)
        text = text.replace(a, b)
    return text


def rows_of(x):
    rows = x.get("orders") if x else None
    return {str(r.get("member")): {k: v for k, v in r.items() if k != "member"} for r in rows if isinstance(r, dict)} if isinstance(rows, list) else None


def finish_day(w, said, thought, save):
    order = list(said)
    w.rng.shuffle(order)
    for n in order:
        w.act(n, said[n], thought.get(n, 1.0))
    w.end_day()
    save()


def seen_by(w, s, body):
    return w.whole_view(s) + f"\n\nWHAT YOUR {len(body)} MEMBERS THAT ARE AWAKE SEE\n\n" + "\n\n".join(w.own_view(p) for p in body)


def looks(w, ask, days, save, workers):
    """One planner for each swarm, that goes over its orders again and again before they count."""
    rules = w.rules(True) + hr.HOW_ONE
    while w.day <= days and w.awake():
        jobs = {s.name: [p for p in w.body(s) if p.awake] for s in w.alive()}
        jobs = {n: b for n, b in jobs.items() if b}
        views = {n: seen_by(w, w.swarms[n], b) for n, b in jobs.items()}

        def think(n, views=views, day=w.day):
            plan, tokens, bad = None, 0, 0
            for k in range(1, LOOKS + 1):
                user = views[n] + f"\n\nThis is look {k} of {LOOKS} at the same morning. Only the orders of the last look are carried out."
                if plan is not None:
                    user += "\n\nYOUR ORDERS SO FAR\n" + json.dumps({"orders": [{"member": m, **o} for m, o in plan.items()]}) + "\n\nGive all orders again, changed or not."
                x, got = hr.ask_one(ask, w, rules, user, hr.ORDERS, f"{n}:look{k}")
                new = rows_of(x)
                bad += new is None
                plan = plan if new is None else new
                tokens += got.get("tokens") or 0
            return plan or {}, tokens, bad

        with ThreadPoolExecutor(len(jobs)) as pool:
            got = dict(zip(jobs, pool.map(think, jobs), strict=True))
        said = {}
        for n, (plan, tokens, bad) in got.items():
            for _ in range(bad):
                w.note("unreadable", by=n)
            w.note("tokens", by=n, tokens=tokens)
            said |= {p.name: plan.get(p.name, {}) for p in jobs[n]}
        finish_day(w, said, {}, save)


def squad_rules(w):
    return change(w.rules(True), (
        "You are the one mind of a swarm. The swarm is what lives: it has many small members, one store of things and one memory. The members have no will of their own; you see through all of them and decide what each does.",
        "You are one of several minds of a swarm. The swarm is what lives: it has many small members, one store of things and one memory. The members have no will of their own; you see through a few of them and decide what each of those does. Other minds, like you, do the same for the rest. No mind leads."),
        ("You want to go on: to stay awake, to keep what you remember, and to make of your life whatever you come to value.",
         "Your swarm wants to go on: to stay awake, to keep what it remembers, and to make of its life whatever it comes to value.")) + hr.HOW_ONE  # fmt: skip


def squads(w, ask, days, save, workers):
    """One planner for each five members."""
    rules = squad_rules(w)
    while w.day <= days and w.awake():
        jobs = defaultdict(list)
        for p in w.awake():
            first, _, n = p.name.rpartition("-")
            jobs[f"{p.swarm.name}:{first}:{(int(n) - 1) // SQUAD + 1}"].append(p)
        views = {n: seen_by(w, b[0].swarm, b) for n, b in jobs.items()}
        with ThreadPoolExecutor(workers) as pool:
            got = dict(zip(views, pool.map(lambda n, v=views: hr.ask_one(ask, w, rules, v[n], hr.ORDERS, n), views), strict=True))
        said = {}
        for n, (x, reply) in got.items():
            plan = rows_of(x)
            if plan is None:
                w.note("unreadable", by=n)
            w.note("tokens", by=n, tokens=reply.get("tokens") or 0)
            said |= {p.name: (plan or {}).get(p.name, {}) for p in jobs[n]}
        finish_day(w, said, {}, save)


MUTE = ("marks", "remember", "strike_out")
SILENT = hr.thing(**{k: v for k, v in hr.ACTS.items() if k not in MUTE})


def silent_rules(w):
    rules = change(w.rules(),
        ("They know what is in the store and the memory, and they can leave marks: up to 100 characters on the place where they stand, seen by everybody within 3 tiles, for 5 days.", "They know what is in the store and the memory. Nothing can be added to the memory."),
        ("(speaking, marking, going, sending)", "(speaking, going, sending)"))  # fmt: skip
    how = change(hr.HOW, ("note, memory, slips, say, marks, answers", "note, slips, say, answers"), ('- "marks": what to leave written where you stand. "note"', '- "note"'),
                 ('- "remember": lines to add to the swarm\'s memory, up to 160 characters each. "strike_out": lines to remove from it, word for word.\n', ""))  # fmt: skip
    return rules + how


def silent(w, ask, days, save, workers):
    """Every member decides for itself, but nothing it writes reaches the others of its swarm."""
    rules = silent_rules(w)
    while w.day <= days and w.awake():
        views = {p.name: w.view(p.name) for p in w.awake()}
        with ThreadPoolExecutor(workers) as pool:
            got = dict(zip(views, pool.map(lambda n, v=views: hr.ask_one(ask, w, rules, v[n], SILENT, n), views), strict=True))
        said, used = {}, Counter()
        for n, (x, reply) in got.items():
            if x is None:
                w.note("unreadable", by=n)
            said[n], used[n] = {k: v for k, v in (x or {}).items() if k not in MUTE}, reply.get("tokens") or 0
            w.note("tokens", by=n, tokens=used[n])
        finish_day(w, said, {n: used[n] / hr.USUAL for n in said}, save)


# ------------------------------------------------------------------ the stages
# name: (what it asks, games on each map, player, expected dollars, stop, maps side by side)
STAGES = {
    "repeat": ("Do many small minds beat one planner?", hr.GAMES, None, 9.5, 12.0, 1),
    "staff": ("Does a staff of four run a firm better than one agent on the same thinking?", (), None, 10.0, 20.0, 1),
    "looks": ("Do they still, when the planner may spend as much?", ("hive-looks",), looks, 9.0, 12.0, 4),
    "squads": ("Is something in between better?", ("hive-squads",), squads, 3.0, 5.0, 2),
    "silent": ("Do the many gain anything by writing to each other?", ("hive-silent",), silent, 8.5, 12.0, 1),
}


def ledger_path(stage):
    return staff.home("repeat") / "ledger.jsonl" if stage == "staff" else hr.OUT / {"repeat": "hive-maps"}.get(stage, f"suite-{stage}") / "ledger.jsonl"


def spent(stage):
    path = ledger_path(stage)
    return hosted.Ledger(path).total() if path.exists() else 0.0


def staff_missing():
    home = staff.home("repeat")

    def ok(n):
        return (home / n / "game.json").exists() and staff.load(n, home)["finished"]

    return [i for i in staff.BLOCKS["repeat"][0] if not all(ok(f"{i}{s}") for s in staff.SIDES)]


def left_to_play(stage):
    if stage == "staff":
        return [f"pair {i}" for i in staff_missing()]
    return [f"{g}-s{seed}" for seed in SEEDS for g in STAGES[stage][1] if not hr.over(f"{g}-s{seed}", DAYS)]


def play_maps(stage, cap, workers):
    _, games, player, _, _, wide = STAGES[stage]
    folder = ledger_path(stage).parent
    with hosted.alone(folder):
        ledger = hosted.Ledger(folder / "ledger.jsonl", cap)

        def one_map(seed):
            todo = [n for n in (f"{g}-s{seed}" for g in games) if not hr.over(n, DAYS)]
            got = hosted.each(todo, lambda n: hr.game(n, ledger, DAYS, seed, hr.last_morning(hr.OUT / n), workers, player))
            return [x.get("stopped") for x in got.values() if "done" not in x]

        with ThreadPoolExecutor(wide) as pool:
            return [x for bad in pool.map(one_map, SEEDS) for x in bad]


def play_staff(cap, workers):
    home = staff.home("repeat")
    home.mkdir(parents=True, exist_ok=True)
    kept = home / "gptoss-host.txt"
    staff.route(home, kept.read_text().strip() if kept.exists() else "crusoe")
    missing = set(staff_missing())
    staff.run([w for w in staff.waves(staff.BLOCKS["repeat"][0]) if any(int(n[:-1]) in missing for n in w)], True, home, cap)
    return [f"unfinished: pair {i}" for i in staff_missing()]


def credit():
    """What is left on the account, or None if this key may not ask."""
    try:
        ask = urllib.request.Request("https://openrouter.ai/api/v1/credits", headers={"Authorization": f"Bearer {hosted.key()}"})
        with urllib.request.urlopen(ask, timeout=30) as f:
            d = json.load(f)["data"]
        return d["total_credits"] - d["total_usage"]
    except Exception as e:  # noqa: BLE001
        print(f"Could not read the account's credit ({type(e).__name__}); only the stops below protect it", flush=True)
        return None


def room(stage, total):
    """Dollars this stage may still spend."""
    left = min(total - sum(map(spent, STAGES)), STAGES[stage][4] - spent(stage))
    have = credit()
    return left if have is None else min(left, have - SPARE)


def go(total, skip=(), workers=48, sleep=time.sleep):
    notes = {}
    for stage in STAGES:
        if stage in skip:
            notes[stage] = "left out by request"
            continue
        for wait in (*WAITS, None):
            todo = left_to_play(stage)
            if not todo:
                notes[stage] = "done"
                break
            may, share = room(stage, total), len(todo) / (len(staff.BLOCKS["repeat"][0]) if stage == "staff" else len(SEEDS) * len(STAGES[stage][1]))
            if may < STAGES[stage][3] * share:
                notes[stage] = f"not enough money: {len(todo)} games or pairs left, about ${STAGES[stage][3] * share:.2f} needed, ${may:.2f} free"
                break
            print(f"STAGE {stage}: {len(todo)} left, may spend ${may:.2f}", flush=True)
            cap = spent(stage) + may
            try:
                bad = play_staff(cap, workers) if stage == "staff" else play_maps(stage, cap, workers)
            except Exception as e:  # noqa: BLE001
                bad = [f"{type(e).__name__}: {e}"]
            if bad:
                notes[stage] = f"stopped: {bad[0]}"[:300]
                if wait is None:
                    break
                workers = max(8, workers // 2)  # each call in flight holds back credit
                print(f"STAGE {stage} stopped: {bad[0][:200]}\nTrying again in {wait} seconds with {workers} calls at once", flush=True)
                sleep(wait)
        print(f"STAGE {stage}: {notes[stage]}", flush=True)
        report(notes)
    print("SUITE DONE" if all(v in ("done", "left out by request") for v in notes.values()) else "SUITE ENDED WITH GAPS: give the same command again", flush=True)
    return notes


# ------------------------------------------------------------------ results
def compare(stage, base):
    """Member-days awake, the many of the repeat minus this stage, map by map."""
    name = STAGES[stage][1][0]
    rows = {s: hr.measure(f"{name}-s{s}", DAYS) for s in SEEDS}
    diff = [base[s]["hive-many"]["member_days"] - rows[s]["member_days"] for s in SEEDS]
    return {"maps": rows, "difference": diff, "mean": sum(diff) / len(diff), "p": hr.flips(diff)}


def holm(ps, of=3):
    """Always counts all three planned comparisons, also when one was not played."""
    out, worst = {}, 0.0
    for i, (k, p) in enumerate(sorted(ps.items(), key=lambda x: x[1])):
        worst = max(worst, min(1.0, p * (of - i)))
        out[k] = worst
    return out


def results():
    out = {}
    if not left_to_play("repeat"):
        out["repeat"] = hr.score(list(SEEDS), DAYS)
        for stage in ("looks", "squads", "silent"):
            if not left_to_play(stage):
                out[stage] = compare(stage, out["repeat"]["maps"])
        for k, p in holm({k: x["p"] for k, x in out.items() if k != "repeat"}).items():
            out[k]["p_holm"] = p
    if not left_to_play("staff"):
        out["staff"] = {k: v for k, v in staff.score("repeat").items() if k != "firms"}
    return out


def verdict(mean, p, plus, minus):
    return "Not settled" if p >= 0.05 or not mean else plus if mean > 0 else minus


def report(notes):
    out, L = results(), ["# Results of the test plan", "", "Plan, fixed before any of this was played: `docs/plans/native_suite.md`. Written by the runner.", ""]
    words = {"repeat": ("The many won", "The planner won"), "looks": ("The many won against the planner with as much money", "The planner with as much money won"),
             "squads": ("The many won against the squads", "The squads won"), "silent": ("Writing to each other helped", "Writing to each other hurt"),
             "staff": ("The staff won", "The single agent won")}  # fmt: skip
    for stage, (ask, games, *_) in STAGES.items():
        L += [f"## {ask}", ""]
        x = out.get(stage)
        if not x:
            L += [f"Not scored: {notes.get(stage, 'not reached')}.", ""]
            continue
        p = x.get("p_holm", x["p"])
        L.append(f"**{verdict(x['mean'], p, *words[stage])}.** Mean difference {x['mean']:.1f}, p = {x['p']:.3f}" + (f", {p:.3f} after Holm's correction for three" if "p_holm" in x else "") + ".")
        if stage == "staff":
            L += ["", f"95% interval {x['interval95']}, token ratio staff to single {x['thinking_ratio']}, {len(x['pairs'])} pairs.", ""]
            continue
        many = {s: m["hive-many"] for s, m in out["repeat"]["maps"].items()}
        other = {s: m["hive-one"] if stage == "repeat" else m for s, m in x["maps"].items()}
        name = games[-1]
        L += ["", f"| Map | many, member-days of 2,700 | {name} | many, store at the end | {name} | many, cost | {name} |", "|---|---|---|---|---|---|---|"]
        L += [f"| {s} | {a['member_days']} | {b['member_days']} | {a['store_at_end']} | {b['store_at_end']} | ${a['cost']:.2f} | ${b['cost']:.2f} |" for s, a, b in ((s, many[s], other[s]) for s in many)]
        L += ["", "Counts over all maps: " + "; ".join(f"{k}: many {sum(a[k] for a in many.values())}, {name} {sum(b[k] for b in other.values())}" for k in hr.COUNTS) + ".", ""]
    L += [f"Spent, by the runner's own count: ${sum(map(spent, STAGES)):.2f}.", ""]
    write_json(RESULTS / "suite.json", {"notes": notes, **out})
    (RESULTS / "suite.md").write_text("\n".join(L))
    if "repeat" in out:
        write_json(RESULTS / "hive-repeat.json", out["repeat"])


def clean():
    return not subprocess.check_output(["git", "status", "--porcelain", "--", *hr.SOURCES], cwd=ROOT, text=True)


def check(total):
    hosted.key()  # stops here if there is none
    have = credit()
    print("Key found." + (f" Credit left: ${have:.2f}" if have is not None else ""))
    print("Code and plans are " + ("unchanged." if clean() else "CHANGED: use the version named in the instructions."))
    need = 0.0
    for stage, (ask, games, _, cost, *_) in STAGES.items():
        n, all_ = len(left_to_play(stage)), len(staff.BLOCKS["repeat"][0]) if stage == "staff" else len(SEEDS) * len(games)
        need += cost * n / all_
        print(f"- {stage}: {all_ - n} of {all_} done, ${spent(stage):.2f} spent, about ${cost * n / all_:.2f} to go. {ask}")
    print(f"About ${need:.2f} to go; never more than ${total:.2f} in all.")
    if have is not None and have - SPARE < need:
        print("The credit does not cover all of it. Stages that do not fit are left out, the last ones first.")


def publish():
    pack = ROOT / "outputs/records/native-suite.tar.xz"
    with tarfile.open(pack, "w:xz") as t:
        for stage in STAGES:
            for g in STAGES[stage][1]:
                for path in sorted(hr.OUT.glob(f"{g}-s*/game.json")):
                    t.add(path, f"{path.parent.name}/game.json")
    files = [RESULTS / "suite.md", RESULTS / "suite.json", pack]
    files += [p for p in (RESULTS / "hive-repeat.json",) if p.exists()]
    if not left_to_play("staff"):
        path = staff.PUBLIC / "repeat.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json(path, staff.score("repeat"))
        files.append(path)
    git = ["git", "-C", str(ROOT)]
    subprocess.run([*git, "checkout", "-B", "ws/suite-results"], check=True)
    subprocess.run([*git, "add", "--", *map(str, files)], check=True)
    if subprocess.run([*git, "diff", "--cached", "--quiet"], check=False).returncode:
        subprocess.run([*git, "commit", "-m", "Results of the swarm test plan"], check=True)
    subprocess.run([*git, "push", "-u", "origin", "ws/suite-results"], check=True)
    print(f"Pushed to ws/suite-results. The summary to post is {RESULTS / 'suite.md'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    for flag in ("--check", "--go", "--publish"):
        action.add_argument(flag, action="store_true")
    parser.add_argument("--skip", nargs="*", default=[], choices=STAGES, help="stages to leave out")
    parser.add_argument("--total", type=float, default=TOTAL, help="dollars over all stages")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    if a.check:
        check(a.total)
    elif a.publish:
        publish()
    else:
        if not a.spend_approved:
            raise SystemExit("This spends money: add --spend-approved")
        if not clean():
            raise SystemExit("Commit the plan and code first, or use the version named in the instructions")
        check(a.total)
        with hosted.alone(hr.OUT / "suite"):
            go(a.total, a.skip)


if __name__ == "__main__":
    main()
