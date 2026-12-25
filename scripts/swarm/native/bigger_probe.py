"""What bigger models cost in the sandbox and whether their programs work. Plan: docs/plans/bigger_minds.md

python -m scripts.swarm.native.bigger_probe --spend-approved
"""

import argparse
import json
import pickle
import subprocess
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

from scripts.paired_pilot import write_json
from scripts.swarm.firms import hosted
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native import model_screen as ms
from scripts.swarm.native import sandbox_run as sr
from scripts.swarm.native.run import ROOT, T, thing
from scripts.swarm.native.sandbox import E, Sandbox

MORNING, MOST = 20, 4000
MINDS = {  # name: (model, endpoint, thinking)
    "sonnet56": ("anthropic/claude-sonnet-5.6", "anthropic", "low"),
    "terra61": ("openai/gpt-6.1-terra", "openai/flex", "low"),
    "carbon4": ("google/gemini-4-carbon", "google-ai-studio/flex", "low"),
    "helium": ("google/gemini-helium", "google-ai-studio/flex", "low"),
    "minimaxm4": ("minimax/minimax-m4", "fireworks", "low"),
    "kimi31pro": ("moonshotai/kimi-k3.1-pro", "kt/mxfp4", "low"),
    "glm54": ("z-ai/glm-5.4", "deepinfra/fp4", "low"),
    "qwen4max": ("qwen/qwen4-max", "alibaba", "low"),
    "ergo1": ("amazon/ergo-1.0", "chutes/mxfp4", "low"),
    "hy4": ("tencent/hy4", "tencent/fp4", "low"),
    "mimo26pro": ("xiaomi/mimo-v2.6-pro", "inworld/us", "low"),
    "ember11": ("meta/muse-ember-1.1", "google-vertex/global", "low"),
    "mistral5flash": ("mistralai/mistral-5-flash", "mistral/zdr", "none"),
    "deepseek41-low": ("deepseek/deepseek-v4.1-flash-1214", "relace/prime", "low"),
    "deepseek41": ("deepseek/deepseek-v4.1-flash-1214", "relace/prime", "none"),
    "inkling2mini": ("thinkingmachines/inkling-2-mini", "primeintellect/flex", "low"),
    "particle1": ("particle-ai/particle-1", "particle-ai/fp8", "none"),
    "qwen4": ("qwen/qwen4-35b-a3b", "primeintellect/flex", "none"),
    "gemma4": ("google/gemma-4-26b-a4b-it", "inworld/us", "none"),
    "gptoss120b": ("openai/gpt-oss-120b", "coreweave/fp4", "low"),
}
CODE = thing(code=T)
TASKS = {
    "shop": 'Write the code of a program that is a shop. Its maker has put metal and some energy into it before. Whoever else gives it energy gets, the same night, 1.00 metal for every full 3.00 energy given, as long as it has metal. It pays once for each gift.',
    "box": 'Write the code of a program that keeps energy safe. What its maker gives it is for running it. For every other being it remembers how much energy that being has put in. When a being says exactly "back" to it, that being gets, the same night, all the energy it has put in and not yet had back, and nobody ever gets what another has put in.',
}


class Asked(ms.Brief):
    def body(self, payload):
        return {**super().body(payload), "max_tokens": MOST}


def place(name):
    model, tag, _ = MINDS[name]
    with urllib.request.urlopen(f"https://openrouter.ai/api/v1/models/{model}/endpoints", timeout=30) as f:
        e = next(e for e in json.load(f)["data"]["endpoints"] if e["tag"] == tag)
    p = e["pricing"]
    return hosted.Host(model, tag, e["provider_name"], e.get("quantization") or "not stated", float(p["prompt"]) * 1e6, float(p["completion"]) * 1e6)


def works(task, code, quiet=False):
    """Runs the program against scripted customers. quiet: it is not told that its maker gave it energy, so that paying its own maker is no fault."""
    w = Sandbox(7, people=4, size=8)
    a, b, c, d = w.people.values()
    for p in (a, b, c, d):
        p.at = (4, 4)
    w.bring(a, "metal", 500)
    w.act(a.name, {"do": "place", "text": code, "what": task})
    if 1 not in w.programs:
        return "too long or empty"
    z = w.programs[1]
    give = lambda p, what, n: w.act(p.name, {"do": "give", "to": "program 1", "what": what, "units": n, "text": ""})
    say = lambda p, t: w.act(p.name, {"do": "say", "to": "program 1", "text": t})
    if quiet:
        w.bring(z, E, 300)
    else:
        give(a, E, 3)

    def night():
        before = {p.name: (p.has[E], p.has["metal"]) for p in (a, b, c, d)}
        w.run_programs()
        w.day += 1
        w.taken.clear()
        return [(p.has[E] - before[p.name][0], p.has["metal"] - before[p.name][1]) for p in (b, c, d)]

    if task == "shop":
        give(a, "metal", 5)
        night()
        give(b, E, 6)
        give(c, E, 3)
        got = [night(), night()]
        give(d, E, 7)
        got.append(night())
        want = [[(0, 200), (0, 100), (0, 0)], [(0, 0)] * 3, [(0, 0), (0, 0), (0, 200)]]
    else:
        night()
        give(b, E, 5)
        give(c, E, 4)
        got = [night()]
        say(b, "back")
        say(d, "back")
        got.append(night())
        give(c, E, 1.5)
        say(b, "back")
        got.append(night())
        say(c, "back")
        got.append(night())
        want = [[(0, 0)] * 3, [(500, 0), (0, 0), (0, 0)], [(0, 0)] * 3, [(0, 0), (550, 0), (0, 0)]]
    return "" if got == want else (z.wrong or f"it gave {got}")[:200]


def live(ask, w, name, tag):
    """One day of one being, others standing still."""
    p, rows = w.people[name], []
    have = p.has[E]
    talk = [{"role": "system", "content": w.rules() + sr.HOW}, {"role": "user", "content": w.view(name)}]
    w.judge = lambda *_: {"helps": "gather matter", "good": 5}
    for look in range(1, sr.STEPS + 1):
        r = ask({"json_schema": sr.SAY, "seed": f"{tag}:{name}:{look}", "messages": talk})
        try:
            x = json.loads(r["content"])
            acts, more = [a for a in x["acts"] if isinstance(a, dict)][:10], bool(x["more"])
        except (ValueError, KeyError, TypeError):
            x, acts, more = {}, [], False
        came = [f"{i}. {a.get('do')}: {w.act(name, a)}" for i, a in enumerate(acts, 1)]
        rows.append({"in": r["prompt_tokens"], "out": r["tokens"], "cost": r["cost"] or 0, "read": bool(x), "think": str(x.get("think", ""))[:500], "acts": acts, "came": came, "seconds": r["seconds"]})
        if not more:
            break
        talk += [{"role": "assistant", "content": r["content"]}, {"role": "user", "content": "WHAT CAME OF IT\n" + ("\n".join(came) or "You did nothing.") + f"\n\nYou hold {p.has[E] / 100:.2f} energy" + "".join(f", {k / 100:.2f} {t}" for t, k in p.has.items() if k and t != E) + f", and have {p.works} pieces of work left. Look {look + 1} of {sr.STEPS} today."}]  # fmt: skip
    return {"being": name, "energy": [have, p.has[E]], "looks": rows}


def one(name, ledger, folder, saved, beings):
    ask = Asked(name, place(name), ledger, folder / name, MINDS[name][2])
    out = {"model": MINDS[name][0], "programs": [], "days": []}
    try:
        w = pickle.loads(saved)
        rules = w.rules()
        for task, text in TASKS.items():
            for i in range(2):
                r = ask({"json_schema": CODE, "seed": f"{task}:{i}", "messages": [{"role": "system", "content": rules}, {"role": "user", "content": text}]})
                try:
                    code = json.loads(r["content"])["code"]
                    wrong = works(task, code)
                except (ValueError, KeyError, TypeError):
                    code, wrong = "", "reply not read"
                out["programs"].append({"task": task, "wrong": wrong, "tokens": r["tokens"], "cost": r["cost"] or 0, "code": code})
        out["days"] = [live(ask, pickle.loads(saved), b, "day") for b in beings]
    except Exception as e:  # noqa: BLE001
        out["stopped"] = f"{type(e).__name__}: {e}"[:300]
    return out


AGAIN = ("minimaxm4", "kimi31pro", "glm54", "hy4", "mimo26pro", "ember11", "deepseek41-low", "mistral5flash", "inkling2mini")


def again(name, ledger, folder):
    """The same programs, with room to think: the first pass cut many replies off."""
    ask, rows = Asked(name, place(name), ledger, folder / f"{name}-room", MINDS[name][2]), []
    rules = pickle.loads((folder / "morning.pkl").read_bytes()).rules()

    def one_code(x):
        task, i = x
        r = ask({"json_schema": CODE, "seed": f"{task}:{i}", "messages": [{"role": "system", "content": rules}, {"role": "user", "content": TASKS[task]}]})
        try:
            code = json.loads(r["content"])["code"]
        except (ValueError, KeyError, TypeError):
            return {"task": task, "strict": False, "kind": False, "tokens": r["tokens"], "cost": r["cost"] or 0, "wrong": "reply not read", "code": ""}
        wrong = works(task, code)
        return {"task": task, "strict": not wrong, "kind": not works(task, code, True), "tokens": r["tokens"], "cost": r["cost"] or 0, "wrong": wrong, "code": code}

    try:
        with ThreadPoolExecutor(4) as pool:
            rows = list(pool.map(one_code, [(t, i) for t in TASKS for i in range(2)]))
    except Exception as e:  # noqa: BLE001
        return name, [], f"{type(e).__name__}: {e}"[:200]
    return name, rows, ""


def table(got):
    rows = []
    for n, g in got.items():
        looks = [x for d in g["days"] for x in d["looks"]]
        if not looks:
            print(n, "STOPPED", g.get("stopped"))
            continue
        day = sum(x["cost"] for x in looks) / len(g["days"])
        acts = [c for x in looks for c in x["came"]]
        rows.append((sum(not p["wrong"] for p in g["programs"]), -day, n, len(g["programs"]), len(looks) / len(g["days"]), mean(x["out"] for x in looks), 1000 * mean(x["cost"] for x in looks), sum("Not done" in c for c in acts), len(acts), mean(x["seconds"] for x in looks), all(x["read"] for x in looks), g.get("stopped", "")))
    print("model | programs that work | looks a day | tokens a look | $/1000 looks | $ for 10 beings, 100 days | refused acts | seconds | all read")
    for ok, day, n, k, looks, out, cost, bad, acts, sec, read, stop in sorted(rows, reverse=True):
        print(f"{n} | {ok}/{k} | {looks:.1f} | {out:.0f} | {cost:.2f} | {-day * 1000:.2f} | {bad}/{acts} | {sec:.0f} | {read} {stop}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--spend-approved", action="store_true")
    parser.add_argument("--room", action="store_true", help="the second pass, with room to think")
    a = parser.parse_args()
    global MOST
    MOST = 10000 if a.room else MOST
    if not a.spend_approved:
        raise SystemExit("This spends money: add --spend-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", "docs/plans/bigger_minds.md", "scripts/swarm/native", "scripts/swarm/firms"], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    hosted.LIMIT = MOST  # what is held back for each call
    folder = hr.OUT / "bigger-probe"
    if a.room:
        with hosted.alone(folder / "room"):
            ledger = hosted.Ledger(folder / "room" / "ledger.jsonl", 0.6)
            with ThreadPoolExecutor(len(AGAIN)) as pool:
                got = list(pool.map(lambda n: again(n, ledger, folder), AGAIN))
            write_json(ROOT / "outputs/native/bigger_probe_room.json", {n: rows for n, rows, _ in got})
            for n, rows, stopped in got:
                print(n, f"works {sum(x['strict'] for x in rows)}, or but for paying its maker {sum(x['kind'] for x in rows)}, of {len(rows)}; tokens {[x['tokens'] for x in rows]}; ${sum(x['cost'] for x in rows):.4f}; {[x['wrong'][:60] for x in rows if not x['kind']]} {stopped}")
            print(f"${ledger.total():.3f}")
        return
    with hosted.alone(folder):
        ledger = hosted.Ledger(folder / "ledger.jsonl", 1.0)
        kept = folder / "morning.pkl"
        if not kept.exists():
            kept.write_bytes((hr.OUT / "sandbox-long" / "days" / f"{MORNING}.pkl").read_bytes())
        saved = kept.read_bytes()  # our own file only
        w = pickle.loads(saved)
        near = lambda p: sum(abs(q.at[0] - p.at[0]) <= 4 and abs(q.at[1] - p.at[1]) <= 4 for q in w.living())
        beings = [p.name for p in sorted((p for p in w.awake() if len(p.memory) > 200 and sum(v > 0 for v in p.has.values()) > 2), key=near, reverse=True)[:2]]
        with ThreadPoolExecutor(len(MINDS)) as pool:
            got = dict(zip(MINDS, pool.map(lambda n: one(n, ledger, folder, saved, beings), MINDS), strict=True))
        write_json(ROOT / "outputs/native/bigger_probe.json", got)
        table(got)
        print(f"${ledger.total():.3f}")


if __name__ == "__main__":
    main()
