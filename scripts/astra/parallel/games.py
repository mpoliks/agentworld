"""One Factory control trajectory per seed through a loopback-only vLLM tunnel."""

import argparse
import fcntl
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed, wait
from dataclasses import asdict, dataclass
from http.client import HTTPConnection, HTTPException
from pathlib import Path

from scripts.paired_pilot import write_json
from scripts.swarm.agents import parse, request_seed
from scripts.swarm.factory import AGENTS, WARMUP
from scripts.swarm.factory_v2.protocol2 import Protocol2
from scripts.swarm.factory_v2.stage2 import END2, run_seed
from scripts.swarm.factory_v2.stage3 import STAGE3, request_seed_base, source
from scripts.swarm.factory_v2.study import digest
from scripts.swarm.run import ROUND_TIMEOUT, SAMPLING, Stalled

VERSION = "0.20.0"
TIMEOUT = 180


@dataclass(frozen=True)
class Server:
    port: int
    model: str
    revision: str
    configuration: str
    timeout: int = TIMEOUT

    def query(self, payload):
        body = dict(payload)
        schema = body.pop("json_schema")
        body.update(
            model=self.model,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "factory_turn", "schema": schema},
            },
        )
        conn = HTTPConnection("127.0.0.1", self.port, timeout=self.timeout)
        path = "/v1/chat/completions"
        try:
            conn.request("POST", path, json.dumps(body), {"Content-Type": "application/json"})
            reply = conn.getresponse()
            data = reply.read()
            if reply.status != 200:
                raise RuntimeError(f"{path}: HTTP {reply.status}: {data[:500]!r}")
            return json.loads(data)
        finally:
            conn.close()


def decider(server, seed, root):
    protocol = Protocol2()
    systems = {}

    def ask(m, a, memo):
        if a not in systems:
            systems[a] = protocol.system_prompt(m, a, None)
        user = protocol.observation(m, a, memo)
        payload = {
            **SAMPLING,
            "seed": request_seed(seed, m.round, a),
            "json_schema": protocol.schema(m),
            "messages": [
                {"role": "system", "content": systems[a]},
                {"role": "user", "content": user},
            ],
        }
        start = time.monotonic()
        try:
            reply = server.query(payload)
            raw = reply["choices"][0]["message"]["content"]
            usage = reply.get("usage", {})
            if not isinstance(raw, str) or not isinstance(usage, dict):
                raise TypeError("Malformed response")
            actions, memo, error = parse(raw)
            if len(actions) != 1 or not isinstance(actions[0], dict):
                error = error or "invalid reply"
        except (
            OSError,
            HTTPException,
            RuntimeError,
            KeyError,
            IndexError,
            ValueError,
            TypeError,
        ) as exc:
            raw, usage, actions, memo, error = (
                None,
                {},
                [],
                "",
                f"request {type(exc).__name__}: {exc}",
            )
        return (
            actions,
            memo,
            {
                "observation": user,
                "raw": raw,
                "error": error,
                "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": usage.get("completion_tokens"),
                "seconds": round(time.monotonic() - start, 2),
            },
        )

    def decide(m, memos):
        pool = ThreadPoolExecutor(len(AGENTS))
        try:
            jobs = {a: pool.submit(ask, m, a, memos[a]) for a in AGENTS}
            _, late = wait(jobs.values(), timeout=ROUND_TIMEOUT)
            if late:
                raise Stalled(f"round {m.round}: {len(late)} replies after {ROUND_TIMEOUT}s")
            turns = {a: f.result() for a, f in jobs.items()}
            if any(info["error"] for _, _, info in turns.values()):
                write_json(root / f"errors-{m.round}-{time.time_ns()}.json", turns)
            return turns
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    return decide


def run(out, seeds, server, games=1, end=END2):
    """Reuse the pinned round replay. Failed rounds are retried only on explicit resume."""
    seeds = list(seeds)
    if not seeds or len(set(seeds)) != len(seeds) or games < 1 or not WARMUP < end <= END2:
        raise ValueError("Need distinct seeds, positive game limit and valid horizon")
    out.mkdir(exist_ok=True, parents=True)
    config = asdict(server)
    del config["port"]  # SSH tunnel port may move
    meta = {
        "transport": "vllm",
        "version": VERSION,
        "server": config,
        "sampling": SAMPLING,
        "stage3": source(),
        "client": digest(Path(__file__).read_bytes()),
        "timeout": TIMEOUT,
        "round_timeout": ROUND_TIMEOUT,
    }

    def game(seed):
        root = out / f"s{seed}"
        if (root / "STOP").exists():
            raise Stalled("Remove STOP before resuming")

        def make(arm):
            return decider(server, request_seed_base(seed, arm), root)

        def checkpoint(message):
            if (root / "STOP").exists():
                raise Stalled(f"Stop after {message}")

        return run_seed(out, seed, make, meta, STAGE3[:1], end, log=checkpoint)

    failures = {}
    with (out / ".parallel.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest = out / "parallel.json"
        plan = {"seeds": sorted(seeds), "end": end, "policy": meta}
        if manifest.exists():
            if json.loads(manifest.read_text()) != plan:
                raise ValueError("Changed batch inputs")
        else:
            if any(f.name != ".parallel.lock" for f in out.iterdir()):
                raise ValueError("Use an empty directory")
            write_json(manifest, plan)
        with ThreadPoolExecutor(games) as pool:
            jobs = {pool.submit(game, s): s for s in seeds}
            for job in as_completed(jobs):
                try:
                    job.result()
                except Exception as exc:  # noqa: BLE001 - isolate each seed and report failures
                    seed = jobs[job]
                    failures[seed] = f"{type(exc).__name__}: {exc}"
                    write_json(
                        out / f"s{seed}-failure-{time.time_ns()}.json", {"error": failures[seed]}
                    )
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--seeds", required=True, type=int, nargs="+")
    parser.add_argument("--games", type=int, default=1)
    parser.add_argument("--port", type=int, required=True)
    for field in ("model", "revision", "configuration"):
        parser.add_argument("--" + field, required=True)
    args = parser.parse_args()
    failed = run(
        args.out,
        args.seeds,
        Server(args.port, args.model, args.revision, args.configuration),
        args.games,
    )
    if failed:
        raise SystemExit(f"Inspect local failure records for seeds {sorted(failed)}")


if __name__ == "__main__":
    main()
