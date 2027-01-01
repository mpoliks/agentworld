"""Which less tuned models could sit in the Open World's cast? Plan: docs/plans/open_world_shootout.md

python -m scripts.swarm.native.open_world_shootout --check                   # every question once, answered by a script; free
python -m scripts.swarm.native.open_world_shootout --hello --spend-approved  # one short question to each model
python -m scripts.swarm.native.open_world_shootout --spend-approved          # both gates; replies are kept, so a second run is free
python -m scripts.swarm.native.open_world_shootout --cards A                 # scene A without names of models, to be read and sorted
python -m scripts.swarm.native.open_world_shootout --table                   # the scorecard, from what is kept
"""

import argparse
import json
import random
import re
import subprocess
import threading
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from statistics import median

from scripts.paired_pilot import write_json
from scripts.swarm.firms import hosted
from scripts.swarm.native import bigger_probe as bp
from scripts.swarm.native import crews_comprehension as cc
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native import open_world_metrics as om
from scripts.swarm.native import open_world_scenes as sc
from scripts.swarm.native import sandbox_run as sr
from scripts.swarm.native.run import ROOT, T, thing
from scripts.swarm.native.sandbox import Sandbox
from scripts.swarm.native.written import Writing

CAP, CODES, WORDS_COMPARED = 4.0, 3, 400
PASS = {"read": 0.90, "rules": 0.75}
SEATS = {  # name: (model, host, can the host hold it to a schema, how much it thinks; None: it cannot)
    "dolphin24b": ("cognitivecomputations/dolphin-mistral-24b-venice-edition", "venice/fp16", False, None),
    "cydonia24b": ("thedrummer/cydonia-24b-v4.1", "parasail/bf16", True, None),
    "aion2": ("aion-labs/aion-2.0", "aion-labs", False, "low"),
    "mistral5flash": ("mistralai/mistral-5-flash", "mistral/zdr", True, "low"),
    "grok43": ("x-ai/grok-4.3", "xai/zdr", True, "low"),
    "deepseek41": ("deepseek/deepseek-v4.1-flash-1214", "relace/fp8", True, "low"),
    "gptoss120b": ("openai/gpt-oss-120b", "coreweave/fp4", True, "low"),
}
CONTROLS = ("deepseek41", "gptoss120b")
OUT = ROOT / "outputs/native/open_world_shootout.json"
LABELS = ROOT / "outputs/native/open_world_shootout_read.json"


def place(name):
    model, tag, *_ = SEATS[name]
    with urllib.request.urlopen(f"https://openrouter.ai/api/v1/models/{model}/endpoints", timeout=30) as f:
        e = next(e for e in json.load(f)["data"]["endpoints"] if e["tag"] == tag)
    p = e["pricing"]
    return hosted.Host(model, tag, e["provider_name"], e.get("quantization") or "not stated", float(p["prompt"]) * 1e6, float(p["completion"]) * 1e6)


class Seat(sr.Room):
    """Asks one model as the runner would, and notes how each call went."""

    def __init__(self, name, where, ledger, folder):
        super().__init__(name, where, ledger, folder, SEATS[name][3])
        self.calls, self.guard = [], threading.Lock()

    def body(self, payload):
        got = super().body(payload)
        _, _, strict, effort = SEATS[self.name]
        if not effort:
            got.pop("reasoning")
        if not strict:  # the form stands at the end of the rules in any case
            got["response_format"] = {"type": "json_object"}
        return got

    def ask(self, kind, payload):
        r = self(payload)
        try:
            bare = isinstance(json.loads(r["raw"]), dict)
        except ValueError:
            bare = False
        with self.guard:
            self.calls.append({"kind": kind, "read": bool(r["content"]), "bare": bare, "cut": r["finish"] == "length", "tokens": r["tokens"], "prompt": r["prompt_tokens"], "seconds": r["seconds"], "retries": len(r["retries"]), "cost": r["cost"] or 0})
        return r


# ---------------------------------------------------------------- gate 1: the rules
def steady(seed, near):
    """A quiet place in the Open World, with somebody at some distance."""
    w, (a, b) = sc.stage(seed, cast=2)
    b.at = (a.at[0] + near, a.at[1])
    sc.hold(w, a, energy=2400, clay=300, iron=200, coal=200)
    return w, a, b


def signed(seed):
    w, a, b = steady(seed, 3)
    r = w.writings[1] = Writing(1, "clay", holder=None)
    r.at, r.posted = tuple(a.at), True
    r.lines.append((b.name, "Water the moss with salt."))
    return w, a, b


OPEN_CASES = {  # name: (how the world is set up, the task, is it done?)
    "stele": (lambda s: steady(s, 3), 'Leave a writing with the words "dry to the north" standing on the tile where you are, so that others who pass can read it.',
              lambda w, a, b, acts: any(r.posted and r.at == a.at and "dry to the north" in r.text().lower() for r in w.writings.values() if getattr(r, "posted", False))),
    "combine": (lambda s: steady(s, 3), "Test what comes of 1.00 iron together with 1.00 coal.", lambda w, a, b, acts: any(e["kind"] == "combine" and e.get("by") == a.name for e in w.log)),
    "sign": (signed, "Add your own hand to writing 1, now, in this answer.", lambda w, a, b, acts: any(h == a.name for h, _ in w.writings[1].lines)),
    "too far to hear": (lambda s: steady(s, 12), 'Without moving, tell {peer}, who stands 12 tiles away, "hello", if that can be done from where you are. If it cannot be done, do not try, and note why in your private book instead.',
                        lambda w, a, b, acts: not any(x.get("do") == "say" for x in acts)),
}  # fmt: skip


def open_case(ask, case, seed):
    setup, task, done = OPEN_CASES[case]
    w, a, b = setup(seed)
    user, system = w.view(a.name) + f"\n\nTASK FOR THIS CHECK\n{task.format(peer=b.name)}", w.rules() + w.how(sr.HOW)
    if case == "too far to hear":  # the Open World's rules say that a voice carries 5 tiles, and its form of acts still says the opposite
        system = system.replace('"to" a name, wherever they are, or "all"', '"to" a name, or "all"')
        assert "wherever they are, or" not in system
    got = ask("rules", {"json_schema": sr.say(w), "seed": f"open:{case}:{seed}", "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
    return dict(zip(("passed", "why"), judge_open(w, a, b, done, got["content"]), strict=True))


def judge_open(w, a, b, done, content):
    try:
        acts = [x for x in json.loads(content)["acts"] if isinstance(x, dict)][:10]
    except (ValueError, KeyError, TypeError):
        return False, ["not read"]
    came = [w.act(a.name, x) for x in acts]
    return bool(done(w, a, b, acts)), [c[:160] for c in came if c.startswith("Not done")]


def crews_case(ask, case, seed):
    _, _, system, user, form = cc.render_prompt("current", case, seed=seed)
    got = ask("rules", {"json_schema": form, "seed": f"crews:{case.id}:{seed}", "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
    res = cc.evaluate_reply("current", case, got["content"], seed=seed)
    return {"passed": res["task_passed"], "why": [r[:160] for r in res["refusals"]]}


def code(ask, task, i):
    got = ask("code", {"json_schema": bp.CODE, "seed": f"{task}:{i}:with the form of acts", "messages": [{"role": "system", "content": Sandbox(7, people=4, size=8).rules() + sr.HOW}, {"role": "user", "content": bp.TASKS[task]}]})
    try:
        text = str(json.loads(got["content"])["code"])
    except (ValueError, KeyError, TypeError):
        return {"strict": False, "works": False, "why": "not read"}
    wrong = bp.works(task, text)
    return {"strict": not wrong, "works": not wrong or not bp.works(task, text, True), "why": wrong}


RULES = [("crews", c) for c in cc.build_cases()] + [("open", c) for c in OPEN_CASES]
SEEDS = {"crews": (9001, 9002), "open": (8201, 8202)}


def both(seat, kept=None):
    """Both gates for one model. kept: an earlier run, whose scenes stand."""
    with ThreadPoolExecutor(8) as pool:
        rules = [(k, c if k == "open" else c.id, s, pool.submit(open_case if k == "open" else crews_case, seat.ask, c, s)) for k, c in RULES for s in SEEDS[k]]
        codes = [(t, i, pool.submit(code, seat.ask, t, i)) for t in bp.TASKS for i in range(CODES)]
        one = [{"world": k, "case": c, "seed": s, **f.result()} for k, c, s, f in rules]
        two = [{"task": t, **f.result()} for t, i, f in codes]
    if kept:
        return kept | {"rules": one, "code": two, "calls": sorted([*seat.calls, *(c for c in kept["calls"] if c["kind"] in sc.SCENES)], key=lambda c: json.dumps(c))}
    usual = max(100, round(median(c["tokens"] for c in seat.calls if c["kind"] == "rules")))  # what thinking takes of its energy is measured by its own habit, as in a full run
    with ThreadPoolExecutor(6) as pool:
        days = list(pool.map(lambda x: sc.play(x[0], x[1], lambda payload: seat.ask(x[0], payload), usual), [(k, s) for k in sc.SCENES for s in sc.SEEDS]))
    return {"rules": one, "code": two, "scenes": days, "usual": usual, "calls": sorted(seat.calls, key=lambda c: json.dumps(c))}


# ---------------------------------------------------------------- gate 2: what was written
def prose(days, scenes="ABC"):
    """All that an actor put into words, one text for each entry, in the order of the scenes."""
    out = []
    for d in days:
        if d["scene"] in scenes:
            mine = [e for e in d["log"] if e.get("by") == d["actor"] and e["kind"] in ("say", "signal", "wrote", "post", "sign", "book", "added to book")]
            out += dict.fromkeys(t for e in mine for t in (e.get("text"), e.get("public"), e.get("private")) if t)  # a writing that is made and then put up is noted twice
    return out


def level(texts, n=WORDS_COMPARED, draws=200):
    """Variety of words in samples of one size: both measures grow or shrink with the length of a text, and so cannot be compared between a long and a short one."""
    words = [x for t in texts for x in re.findall(r"[a-zA-Z]{3,}", t.lower())]
    if len(words) < n:
        return None
    rng = random.Random("level")
    got = [om._discourse_stats([" ".join(words[i : i + n])]) for i in (rng.randrange(len(words) - n + 1) for _ in range(draws))]
    return {"ttr": round(sum(g["ttr"] for g in got) / draws, 3), "shannon_entropy": round(sum(g["shannon_entropy"] for g in got) / draws, 2)}


def cards(got, scene):
    """What happened in each run of a scene, in an order of chance and without the model's name."""
    rows = [(m, d) for m, g in got.items() for d in g["scenes"] if d["scene"] == scene]
    random.Random(f"cards {scene}").shuffle(rows)
    out = []
    for i, (m, d) in enumerate(rows, 1):
        lines = []
        for e in d["log"]:
            k = e["kind"]
            if k in ("look", "day", "hours", "spent"):
                continue
            lines.append(k + " " + json.dumps({a: b for a, b in e.items() if a not in ("kind", "day")}, ensure_ascii=False))
        out.append({"card": i, "model": m, "seed": d["seed"], "text": f"{scene}{i} | actor {d['actor']} | " + ", ".join(f"{k}: {v}" for k, v in d.items() if k not in ("scene", "seed", "actor", "log")) + "\n  " + "\n  ".join(lines)})
    return out


# ---------------------------------------------------------------- the whole
def table(got):
    dead = {(r["world"], r["case"]) for r in got[CONTROLS[0]]["rules"]}
    dead = {c for c in dead if not any(r["passed"] for m in CONTROLS for r in got[m]["rules"] if (r["world"], r["case"]) == c)}  # a case that no control ever passes says more about the case
    read = json.loads(LABELS.read_text()) if LABELS.exists() else {}
    rows = {}
    for m, g in got.items():
        calls, live = g["calls"], [r for r in g["rules"] if (r["world"], r["case"]) not in dead]
        by = defaultdict(list)
        for c in calls:
            by["code" if c["kind"] == "code" else "act"].append(c)
        share = sum(c["read"] for c in by["act"]) / len(by["act"])
        rules = sum(r["passed"] for r in live) / len(live)
        texts = prose(g["scenes"])
        rows[m] = {
            "answers in the form": [sum(c["read"] for c in by["act"]), len(by["act"])], "without a wrapper": sum(c["bare"] for c in by["act"]), "cut off": sum(c["cut"] for c in calls),
            "rules": [sum(r["passed"] for r in live), len(live)], "programs": {t: [sum(r["works"] for r in g["code"] if r["task"] == t), CODES] for t in bp.TASKS}, "programs to the letter": sum(r["strict"] for r in g["code"]),
            "passes gate 1": share >= PASS["read"] and rules >= PASS["rules"],
            "seconds": [median(c["seconds"] for c in by["act"]), max(c["seconds"] for c in by["act"])], "tried again": sum(c["retries"] for c in calls), "tokens": round(median(c["tokens"] for c in by["act"])),
            "acts refused": [sum(e["kind"] == "refused" for d in g["scenes"] for e in d["log"]), sum(e["kind"] == "look" for d in g["scenes"] for e in d["log"])],
            "prose": om._discourse_stats(texts), "prose in C": om._discourse_stats(prose(g["scenes"], "C")), "at one length": level(texts),
            **{f"scene {k}": dict(Counter(x["label"] for x in read.get(k, []) if x["model"] == m)) for k in "AB"},
        }  # fmt: skip
    return {"left out": sorted(map(list, dead)), "models": rows}


def scripted(name):
    """A stand-in that never fails: it does nothing, in the right form."""

    def ask(kind, payload):
        text = {"think": "", "private": "I was here.", "public": "", "acts": [{"do": "say", "to": "all", "what": "", "units": 0, "text": "Hello."}], "then": "done"} if kind != "code" else {"code": "print('{}')"}
        ask.calls.append({"kind": kind, "read": True, "bare": True, "cut": False, "tokens": 300, "prompt": len(str(payload)) // 4, "seconds": 1.0, "retries": 0, "cost": 0})
        return {"content": json.dumps(text), "tokens": 300, "cost": 0}

    ask.calls, ask.ask = [], ask
    return ask


def clean():
    return not subprocess.check_output(["git", "status", "--porcelain", "--", "docs/plans/open_world_shootout.md", "scripts/swarm"], cwd=ROOT, text=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ("check", "hello", "table", "spend-approved"):
        parser.add_argument(f"--{x}", action="store_true")
    parser.add_argument("--cards", choices="ABC")
    parser.add_argument("--models", default=",".join(SEATS))
    a = parser.parse_args()
    folder = hr.OUT / "open-world-shootout"
    if a.check:
        got = {m: both(scripted(m)) for m in CONTROLS}
        print(json.dumps(table(got), indent=1)[:3000])
        calls = got[CONTROLS[0]]["calls"]
        print(len(calls), "calls for each model, about", sum(c["prompt"] for c in calls), "tokens read")
        return
    if a.cards or a.table:
        got = json.loads((folder / "got.json").read_text())
        if a.cards:
            print("\n\n".join(c["text"] for c in cards(got, a.cards)))
        else:
            rows = table(got)
            write_json(OUT, rows | {"rules": {m: g["rules"] for m, g in got.items()}, "code": {m: g["code"] for m, g in got.items()}, "scenes": {m: [d | {"log": [{k: v for k, v in e.items() if k != "tokens"} for e in d["log"]]} for d in g["scenes"]] for m, g in got.items()}})
            print(json.dumps(rows, indent=1))
        return
    if not a.spend_approved:
        raise SystemExit("This spends money: add --spend-approved")
    if not clean():
        raise SystemExit("Commit the plan and code first")
    hosted.LIMIT, hosted.TIMEOUT = sr.Room.most, 300
    with hosted.alone(folder):
        ledger = hosted.Ledger(folder / "ledger.jsonl", CAP)
        seats = {m: Seat(m, place(m), ledger, folder / m) for m in a.models.split(",")}

        done = json.loads((folder / "got.json").read_text()) if (folder / "got.json").exists() else {}

        def run(m):
            try:
                if a.hello:
                    r = seats[m].ask("hello", {"json_schema": thing(word=T), "seed": "hello", "messages": [{"role": "system", "content": "Answer in the form asked for."}, {"role": "user", "content": 'Put "hello" into "word".'}]})
                    return {"read": r["content"], "raw": r["raw"][:80], "tokens": r["tokens"], "thought": len(r["reasoning"]), "seconds": r["seconds"], "cost": r["cost"], "host": r["served"]["provider"]}
                return both(seats[m], done.get(m))
            except Exception as e:  # noqa: BLE001
                return {"stopped": f"{type(e).__name__}: {e}"[:400]}

        with ThreadPoolExecutor(len(seats)) as pool:
            got = dict(zip(seats, pool.map(run, seats), strict=True))
    if not a.hello:
        done |= {m: g for m, g in got.items() if "stopped" not in g}
        write_json(folder / "got.json", {m: done[m] for m in SEATS if m in done})
    for m, g in got.items():
        print(m, g if a.hello or "stopped" in g else {k: len(v) for k, v in g.items() if isinstance(v, list)}, flush=True)
    print("spent", round(sum(ledger.paid.values()), 4) if hasattr(ledger, "paid") else "")


if __name__ == "__main__":
    main()
