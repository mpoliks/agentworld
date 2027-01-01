"""The firm pilot on hosted models, through OpenRouter. No GPU.

Plan: docs/plans/firm_hosted.md. Rules, prompts, questions, histories and scoring are pilot.py's and pilot2.py's.
The key comes from OPENROUTER_API_KEY or ~/.config/agentworld-openrouter-key and is never printed or saved.

python -m scripts.swarm.firms.hosted --smoke                  # one paid question per model
python -m scripts.swarm.firms.hosted --run --spend-approved   # questions, practice, then the pilots
python -m scripts.swarm.firms.hosted --score intellect4
python -m scripts.swarm.firms.hosted --spent
"""

import argparse
import copy
import fcntl
import hashlib
import json
import os
import random
import subprocess
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from http.client import HTTPException
from pathlib import Path
from statistics import mean
from unittest.mock import patch

from scripts.open_models import ROOT
from scripts.paired_pilot import write_json
from scripts.swarm.factory_v2 import screen_think
from scripts.swarm.firms import pilot, pilot2

URL = "https://openrouter.ai/api/v1/chat/completions"
KEY = Path.home() / ".config/agentworld-openrouter-key"
OUT = ROOT / ".agentworld/runs/firms/hosted"
SOURCES = ("docs/plans/firm_hosted.md", "scripts/swarm/firms")
CAP = 20.0  # dollars, over every call that this folder's ledger has seen
LIMIT = 16000  # tokens a reply, thinking included
EFFORT = "low"  # the only level that all of these models offer
SLOTS, TRIES, TIMEOUT = 24, 6, 600
NOTE = 200  # characters of note kept, as on the laptop


@dataclass(frozen=True)
class Host:
    model: str
    endpoint: str  # one provider, one precision
    provider: str  # the name that replies must carry
    precision: str
    price_in: float  # dollars per million tokens
    price_out: float


PANEL = {  # also the order in which they get the budget
    "intellect4": Host("prime-intellect/intellect-4", "primeintellect/mxfp8", "PrimeIntellect", "mxfp8", 0.10, 0.40),
    "deepseek4flash": Host("deepseek/deepseek-v4-flash-0731", "coreweave/fp8", "CoreWeave", "fp8", 0.06, 0.18),
    "haiku55": Host("anthropic/claude-haiku-5.5", "anthropic", "Anthropic", "not stated", 0.10, 0.50),
    "glm53flash": Host("z-ai/glm-5.3-flash", "z-ai/fp8", "Z.AI", "fp8", 0.15, 0.50),
    "mistral5flash": Host("mistralai/mistral-5-flash", "mistral/zdr", "Mistral", "not stated", 0.105, 0.30),
    "inkling2mini": Host("thinkingmachines/inkling-2-mini", "primeintellect/fp4", "PrimeIntellect", "fp4", 0.06, 0.24),
    "nemotron3super": Host("nvidia/nemotron-3-super-120b-a12b", "deepinfra/bf16", "DeepInfra", "bf16", 0.075, 0.40),
    "gptoss120b": Host("openai/gpt-oss-120b", "deepinfra/bf16", "DeepInfra", "bf16", 0.037, 0.17),
}  # fmt: skip


class OverBudget(RuntimeError):
    pass


class Refused(RuntimeError):
    """The service will not serve this request, so trying again is no use."""


class Ledger:
    """Counts the worst case of a call before sending it, then what the call really cost.

    A call that never reported its cost stays counted at its worst case, also after a restart."""

    def __init__(self, path, cap=CAP):
        self.path, self.cap, self.lock = path, cap, threading.Lock()
        self.open, self.paid, self.n = {}, {}, 0
        if path.exists():
            for line in path.read_text().splitlines():
                self._apply(json.loads(line))

    def _apply(self, row):
        self.n = max(self.n, row["call"] + 1)
        if "worst" in row:
            self.open[row["call"]] = (row["name"], row["worst"])
        else:
            name, _ = self.open.pop(row["call"])
            self.paid[name] = self.paid.get(name, 0.0) + row["cost"]

    def _write(self, row):
        with self.path.open("a") as f:
            f.write(json.dumps(row) + "\n")
        self._apply(row)

    def total(self):
        return sum(self.paid.values()) + sum(w for _, w in self.open.values())

    def reserve(self, name, worst):
        with self.lock:
            if self.total() + worst > self.cap:
                raise OverBudget(f"${self.total():.2f} counted; the cap is ${self.cap:.2f}")
            call = self.n
            self._write({"call": call, "name": name, "worst": worst})
            return call

    def settle(self, call, cost):
        with self.lock:
            self._write({"call": call, "cost": cost})


def key():
    return os.environ.get("OPENROUTER_API_KEY") or KEY.read_text().strip()


def loose(schema):
    """Drops limits that some providers reject. The prompt and the market still enforce them."""
    props = {}
    for name, p in schema["properties"].items():
        p = {k: v for k, v in p.items() if k not in ("minimum", "maximum", "maxLength")}
        props[name] = {"type": "string", **p} if "enum" in p else p
    return {**schema, "properties": props}


def body(host, payload):
    """pilot.py's request as OpenRouter wants it, with the reply format spelled out."""
    schema = loose(payload["json_schema"])
    messages = copy.deepcopy(payload["messages"])
    messages[0]["content"] += (
        f"\n\nReply with only one JSON object that matches this schema: {json.dumps(schema)}"
    )
    return {
        "model": host.model,
        "messages": messages,
        "max_tokens": LIMIT,
        "reasoning": {"effort": EFFORT},
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "reply", "strict": True, "schema": schema},
        },
        "provider": {
            "only": [host.endpoint],
            "allow_fallbacks": False,
            "require_parameters": True,
            "max_price": {"prompt": host.price_in, "completion": host.price_out},
        },
        "usage": {"include": True},
    }


def fits(value, spec):
    if "enum" in spec:
        return value in spec["enum"]
    kinds = {"integer": int, "number": (int, float), "boolean": bool, "string": str}[spec["type"]]
    return isinstance(value, kinds) and (spec["type"] == "boolean" or not isinstance(value, bool))


def tidy(content, schema):
    """The reply as the laptop's grammar would have left it, or nothing if it is not an answer."""
    text = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
    try:
        said = json.loads(text)
        if not all(fits(said[k], spec) for k, spec in schema["properties"].items()):
            return ""
    except (ValueError, KeyError, TypeError):
        return ""
    if "note" in said:
        said["note"] = said["note"][:NOTE]
    return json.dumps(said)


class Asker:
    """Sends requests and keeps every reply, so that a stopped run picks up where it was."""

    def __init__(self, name, ledger, folder=None, url=URL, wait=2.0, host=None):
        self.name, self.host, self.ledger, self.url, self.wait = name, host or PANEL[name], ledger, url, wait
        self.path = (folder or OUT / name) / "replies.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock, self.kept, self.dead = threading.Lock(), {}, None
        self.spares, self.at = (), 0  # other hosts of the same model at the same precision, and which of all of them is asked now
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                row = json.loads(line)
                self.kept[row["request"]] = row["reply"]

    def body(self, payload):
        return body(self.host, payload)

    def tidy(self, raw, schema):
        return tidy(raw, schema)

    def send(self, sent):
        request = urllib.request.Request(
            self.url,
            json.dumps(sent).encode(),
            {"Content-Type": "application/json", "Authorization": f"Bearer {key()}"},
        )
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return json.loads(response.read())

    def moved(self, sent, host):
        """The same request, for a spare host."""
        return {**sent, "provider": {**sent["provider"], "only": [host.endpoint], "max_price": {"prompt": host.price_in, "completion": host.price_out}}}

    def attempt(self, sent, host=None):
        """One paid call. Returns the reply, or the seconds to wait before the next try."""
        host = host or self.host
        try:
            key()
        except OSError:
            raise Refused("no key: set OPENROUTER_API_KEY") from None  # before anything is put aside for it
        size = len(json.dumps(sent))  # characters: more than the tokens it can become
        worst = (size * host.price_in + sent.get("max_tokens", LIMIT) * host.price_out) / 1e6
        call = self.ledger.reserve(self.name, worst)
        try:
            got = self.send(sent)
        except urllib.error.HTTPError as e:
            said = e.read()[:500].decode(errors="replace")
            self.ledger.settle(call, 0.0)  # refused before any answer
            if e.code not in (408, 429) and e.code < 500:
                raise Refused(f"{self.name}: HTTP {e.code}: {said}") from None
            after = e.headers.get("Retry-After") or ""
            return None, (float(after) if after.isdigit() else 0), f"HTTP {e.code}: {said[:200]}"
        except (OSError, HTTPException, ValueError) as e:
            return None, 0, type(e).__name__  # it may have been charged, so it stays counted
        if not isinstance(got, dict):
            return None, 0, "the reply has no form"
        usage = got.get("usage") if isinstance(got.get("usage"), dict) else {}
        read, wrote, cost = (usage.get(k) for k in ("prompt_tokens", "completion_tokens", "cost"))
        if cost is not None:  # if it is not said, the worst case stays counted: a run may stop early, and never spends more than it was allowed
            self.ledger.settle(call, cost)
        choice = next(iter(got.get("choices") or ()), None) or {}
        if got.get("error") or choice.get("error") or choice.get("finish_reason") in (None, "error"):
            return None, 0, f"error in reply: {str(got.get('error') or choice)[:200]}"
        if got.get("provider") != host.provider:
            raise Refused(f"{self.name}: answered by {got.get('provider')}, not {host.provider}")
        if not isinstance(read, int) or not isinstance(wrote, int) or not isinstance(choice.get("message"), dict):
            return None, 0, "the reply lacks its text or its count"
        return got, 0, None

    def __call__(self, payload):
        sent = self.body(payload)
        # The game's seed is not sent, but it keeps equal-looking turns of different games apart.
        # An answer is kept under the request to the first host, whoever gave it. "served" says who did.
        text = json.dumps([sent, payload["seed"]], sort_keys=True)
        name = hashlib.sha256(text.encode()).hexdigest()
        if name in self.kept:
            return self.kept[name]
        start, why, hosts = time.monotonic(), [], (self.host, *self.spares)
        for i in range(TRIES * len(hosts)):
            if self.dead:
                raise Refused(self.dead)
            k = self.at
            host = hosts[k]
            try:
                got, after, problem = self.attempt(self.moved(sent, host), host) if k else self.attempt(sent)
            except Refused as e:
                if not k:
                    self.dead = str(e)
                    raise
                got, after, problem = None, 0, str(e)
            if got:
                break
            why.append(problem if len(hosts) == 1 else f"{host.endpoint}: {problem}")
            self.at = (k + 1) % len(hosts)  # the next one is asked at once, and stays the one that is asked until it fails too
            if (i + 1) % len(hosts) == 0 and i < TRIES * len(hosts) - 1:
                time.sleep(max(min(after, 120), self.wait * 2 ** (i // len(hosts)) * random.uniform(0.7, 1.3)))
        else:
            raise RuntimeError(f"{self.name}: no reply after {TRIES * len(hosts)} tries: {why}")
        choice, usage = got["choices"][0], got["usage"]
        message = choice["message"]
        raw = message.get("content") or ""
        reply = {
            "content": self.tidy(raw, payload["json_schema"]),
            "raw": raw,
            "reasoning": message.get("reasoning") or "",
            "tokens": usage["completion_tokens"],
            "prompt_tokens": usage["prompt_tokens"],
            "seconds": round(time.monotonic() - start, 2),
            "cost": usage.get("cost"),
            "finish": choice["finish_reason"],
            "served": {"id": got.get("id"), "model": got.get("model"), "provider": got["provider"],
                       "endpoint": host.endpoint, "precision": host.precision},
            "retries": why,
        }  # fmt: skip
        with self.lock, self.path.open("a") as f:
            f.write(json.dumps({"request": name, "reply": reply}) + "\n")
            self.kept[name] = reply
        return reply


@contextmanager
def settings():
    """pilot.py's code with this study's limits. One setting for the whole process."""
    with patch.object(screen_think, "LIMIT", LIMIT), patch.object(pilot, "SLOTS", SLOTS):
        yield


@contextmanager
def alone(out):
    """Two runs at once could each spend up to the cap."""
    out.mkdir(parents=True, exist_ok=True)
    with (out / "lock").open("w") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Another hosted run is using this folder") from None
        yield


def each(names, job):
    """Runs the models side by side. One model's trouble does not stop the others."""

    def one(name):
        try:
            return job(name)
        except Exception as e:  # noqa: BLE001
            print(f"{name} STOPPED {type(e).__name__}: {e}", flush=True)
            return {"stopped": f"{type(e).__name__}: {e}"[:500]}

    if not names:
        return {}
    with ThreadPoolExecutor(len(names)) as pool:
        return dict(zip(names, pool.map(one, names), strict=True))


def afford(names, ledger, out):
    """Which pilots fit in the money left, in PANEL order, judged by what practice cost."""
    left, go = ledger.cap - ledger.total(), []
    games = len(pilot.SEEDS) * len(pilot.ARMS)
    for name in names:
        played = [json.loads(p.read_text()) for p in (out / name / "practice").glob("*.json")]
        costs = [t["cost"] or 0 for g in played for t in g["turns"]]
        need = 1.3 * mean(costs) * games * pilot.AFTER
        print(f"{name} pilot needs up to about ${need:.2f}; ${left:.2f} left", flush=True)
        if need <= left:
            go.append(name)
            left -= need
    return go


def study(names, asks, ledger, out):
    results = each(names, lambda n: pilot2.check("gptoss-medium", asks[n]))  # the same 80 questions
    write_json(out / "check.json", results)
    print(json.dumps(results), flush=True)
    passed = [n for n in names if results[n].get("pass")]
    for n, got in each(passed, lambda n: pilot2.practice(asks[n], out / n / "practice")).items():
        results[n]["practice"] = got
    write_json(out / "check.json", results)
    ready = [n for n in passed if results[n]["practice"].get("pass")]
    print("PRACTICE DONE, ready:", ready, flush=True)
    go = afford(ready, ledger, out)
    jobs = [(s, arm) for s in pilot.SEEDS for arm in pilot.ARMS]

    def play(name):
        pilot.games(jobs, asks[name], out / name / "pilot")
        print(f"PILOT DONE {name}", flush=True)
        return {"done": True}

    done = each(go, play)
    for n in ready:
        results[n]["pilot"] = done.get(n, {"stopped": "not started: too little money left"})
    write_json(out / "check.json", results)
    print(f"ALL DONE ${ledger.total():.2f} counted", flush=True)
    return results


def run(names, approved):
    if not approved:
        raise SystemExit("This spends money: add --spend-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    with alone(OUT), settings():
        write_json(OUT / f"launch-{time.time_ns()}.json", {
            "commit": commit, "panel": {n: asdict(PANEL[n]) for n in names}, "limit": LIMIT, "cap": CAP,
        })  # fmt: skip
        ledger = Ledger(OUT / "ledger.jsonl")
        study(names, {n: Asker(n, ledger) for n in names}, ledger, OUT)


def smoke(names):
    """An already used question and one turn of a history outside the study. Not part of any result."""
    q = pilot.questions()[2]
    m, _ = pilot.history(1)
    m.open()
    turn = pilot.request(pilot.rules("buyer", pilot.SHARE, *pilot.names(1)),
                         pilot.observe(m, *pilot.names(1), "", []), pilot.ORDER, 1)  # fmt: skip
    with alone(OUT), settings():
        ledger = Ledger(OUT / "ledger.jsonl")

        def one(name):
            ask = Asker(name, ledger, OUT / "smoke" / name)
            return [ask(p) for p in (q["payload"], turn)]

        for name, got in each(names, one).items():
            if "stopped" in got:
                continue
            print(name, "RIGHT" if pilot.right(q, got[0]) else "WRONG", flush=True)
            for r in got:
                shown = ("raw", "tokens", "prompt_tokens", "seconds", "cost", "finish", "served", "retries")
                print("  ", len(r["reasoning"]), json.dumps({k: r[k] for k in shown}), flush=True)
        print(f"${ledger.total():.4f} counted")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--smoke", action="store_true")
    action.add_argument("--run", action="store_true")
    action.add_argument("--score", choices=PANEL)
    action.add_argument("--spent", action="store_true")
    parser.add_argument("--models", nargs="+", choices=PANEL, default=list(PANEL))
    parser.add_argument("--spend-approved", action="store_true")
    args = parser.parse_args()
    if args.smoke:
        smoke(args.models)
    elif args.run:
        run(args.models, args.spend_approved)
    elif args.spent:
        ledger = Ledger(OUT / "ledger.jsonl")
        print(json.dumps({"counted": ledger.total(), "paid": ledger.paid, "cap": CAP}, indent=1))
    else:
        with patch.object(pilot, "OUT", OUT / args.score):
            print(json.dumps(pilot.score(), indent=1))


if __name__ == "__main__":
    main()
