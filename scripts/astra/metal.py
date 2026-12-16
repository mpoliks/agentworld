"""Operator-authorized Apple Silicon timing probe. Never runs a study or writes decisions."""

import argparse
import json
import re
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import jsonschema

from scripts.local_llama import BUILD, SERVER, LocalConnection
from scripts.open_models import CACHE, MODELS, verify
from scripts.swarm.agents import parse, request_seed
from scripts.swarm.factory import AGENTS
from scripts.swarm.factory_v2.mechanisms import Factory3
from scripts.swarm.factory_v2.protocol2 import Protocol2
from scripts.swarm.run import SAMPLING, server_flags

MODEL = MODELS["gemma4"]
SLOTS = (1, 2, 4, 8)


def memory():
    raw = subprocess.check_output(
        ["sysctl", "vm.swapusage", "kern.memorystatus_vm_pressure_level"], text=True
    )
    swap = float(re.search(r"used =\s*([\d.]+)M", raw)[1])
    level = int(raw.split()[-1])
    return {"swap_mib": swap, "pressure": level}


def payloads():
    market = Factory3(87001)
    market.memo = dict.fromkeys(AGENTS, "")
    market.begin("closed")
    market.observe()
    p = Protocol2()
    return [
        {
            **SAMPLING,
            "seed": request_seed("astra-portability", market.round, a),
            "json_schema": p.schema(market),
            "messages": [
                {"role": "system", "content": p.system_prompt(market, a)},
                {"role": "user", "content": p.observation(market, a, "")},
            ],
        }
        for a in AGENTS
    ]


def ask(sock, payload):
    reply = LocalConnection(sock).query("/v1/chat/completions", payload)
    raw = reply["choices"][0]["message"]["content"]
    actions, _, error = parse(raw)
    valid = (
        not error
        and len(actions) == 1
        and jsonschema.Draft7Validator(payload["json_schema"]).is_valid(json.loads(raw))
    )
    timings = reply["timings"]
    return {
        "valid": valid,
        **{k: timings[k] for k in ("prompt_n", "prompt_ms", "predicted_n", "predicted_ms")},
    }


def rates(rows, seconds):
    result = {"wall_s": seconds, "valid": sum(r["valid"] for r in rows), "requests": len(rows)}
    for phase in ("prompt", "predicted"):
        tokens = sum(r[phase + "_n"] for r in rows)
        result[phase + "_tokens"] = tokens
        result[phase + "_tps_per_stream"] = 1000 * tokens / sum(r[phase + "_ms"] for r in rows)
    result["generated_per_wall_s"] = result["predicted_tokens"] / seconds
    for stage, rounds in ((2, 309), (3, 180)):
        result[f"stage{stage}_seed_h"] = seconds * rounds / 3600
        result[f"stage{stage}_seeds_8h"] = int(28800 / (seconds * rounds))
    return result


def guard(mem, baseline, elapsed):
    if mem["pressure"] != 1:
        raise RuntimeError(f"Memory pressure level {mem['pressure']}")
    if mem["swap_mib"] > baseline + 256:
        raise RuntimeError("Swap grew over 256 MiB")
    if elapsed > 300:
        raise RuntimeError("300s time cap")


def probe(n, root, requests, baseline, record):
    flags = [*server_flags(n), "--device", "MTL0", "--cache-ram", "0"]
    record.update(slots=n, flags=flags, before=memory())
    guard(record["before"], baseline, 0)
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp, (root / f"{n}.log").open("x") as log:
        sock = str(Path(tmp) / "worker.sock")
        cmd = [SERVER, "--model", CACHE / MODEL.filename, "--host", sock, *flags]
        start = time.monotonic()
        stop = threading.Event()
        with subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT) as proc:

            def monitor():
                try:
                    while not stop.wait(1) and proc.poll() is None:
                        mem = memory()
                        rss = (
                            int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(proc.pid)]))
                            / 1024
                        )
                        record["peak_rss_mib"] = max(rss, record.get("peak_rss_mib", 0))
                        record["peak_swap_mib"] = max(
                            mem["swap_mib"], record.get("peak_swap_mib", 0)
                        )
                        record["max_pressure"] = max(mem["pressure"], record.get("max_pressure", 0))
                        guard(mem, baseline, time.monotonic() - start)
                except Exception as exc:  # noqa: BLE001 - fail closed if telemetry is lost
                    if not stop.is_set():
                        record["stop"] = str(exc)
                        proc.kill()

            watcher = threading.Thread(target=monitor, daemon=True)
            watcher.start()
            try:
                while True:
                    if proc.poll() is not None:
                        raise RuntimeError("Worker exited during startup")
                    try:
                        props = LocalConnection(sock).query("/props")
                        if props:
                            break
                    except (FileNotFoundError, ConnectionRefusedError):
                        pass
                    time.sleep(0.25)
                if props["build_info"] != BUILD or not props.get("chat_template"):
                    raise RuntimeError("Unexpected server build or template")
                record["context"] = props["default_generation_settings"]["n_ctx"]
                if record["context"] < 4096 or props["total_slots"] != n:
                    raise RuntimeError("Unexpected slot configuration")
                record["load_s"] = time.monotonic() - start
                t = time.monotonic()
                with ThreadPoolExecutor(n) as pool:
                    rows = list(pool.map(lambda p: ask(sock, p), requests))
                record.update(rates(rows, time.monotonic() - t))
                if not all(r["valid"] for r in rows):
                    raise RuntimeError("Invalid reply")
            finally:
                stop.set()
                watcher.join()
                proc.terminate()
                try:
                    proc.wait(10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                record["after"] = memory()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    verify(CACHE / MODEL.filename, MODEL)
    devices = subprocess.check_output(
        [SERVER, "--list-devices"], stderr=subprocess.STDOUT, text=True
    )
    if "MTL0:" not in devices:
        raise RuntimeError("No Apple Metal device")
    requests = payloads()
    baseline = memory()["swap_mib"]
    for n in SLOTS:
        record = {"model_sha256": MODEL.sha256, "build": BUILD}
        try:
            probe(n, args.out, requests, baseline, record)
        except Exception as exc:
            record.setdefault("stop", str(exc))
            raise
        finally:
            print(json.dumps(record), flush=True)
            (args.out / f"{n}.json").write_text(json.dumps(record, indent=2) + "\n")
        if "stop" in record:
            break
        time.sleep(5)


if __name__ == "__main__":
    main()
