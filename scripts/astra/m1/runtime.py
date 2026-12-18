"""One offline slot. Device and process access only inside an operator launch."""

import json
import re
import subprocess
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from scripts.local_llama import BUILD, FLAGS, SERVER, LocalConnection
from scripts.open_models import CACHE, MODELS, verify

MODEL = MODELS["gemma4"]
DEVICES = {"metal": "MTL0", "cuda": "CUDA0"}


def flags(backend):
    result = [*FLAGS, "--device", DEVICES[backend]]
    if backend == "metal":
        result[result.index("--fit-target") + 1] = "1024"
    return result


def memory():
    raw = subprocess.check_output(
        ["sysctl", "vm.swapusage", "kern.memorystatus_vm_pressure_level"], text=True, timeout=3
    )
    return {
        "pressure": int(raw.split()[-1]),
        "swap_mib": float(re.search(r"used =\s*([\d.]+)M", raw)[1]),
    }


def guard(mem, baseline, elapsed):
    if mem["pressure"] != 1:
        raise RuntimeError("Metal pressure above normal")
    if mem["swap_mib"] > baseline + 256:
        raise RuntimeError("Swap grew over 256 MiB")
    if elapsed > 300:
        raise RuntimeError("Metal 300s worker cap")


def validate(props):
    if props.get("build_info") != BUILD or not props.get("chat_template"):
        raise RuntimeError("Wrong server build or absent template")
    if props["total_slots"] != 1 or props["default_generation_settings"]["n_ctx"] != 4096:
        raise RuntimeError("Expected one 4096-token slot")


def call(client, payload):
    start = time.monotonic()
    reply = client.query("/v1/chat/completions", payload)
    elapsed = time.monotonic() - start
    choices = reply["choices"]
    if len(choices) != 1:
        raise RuntimeError("Unexpected completion count")
    result = choices[0]
    usage = reply.get("usage", {})
    timing = reply.get("timings", {})
    prompt = usage.get("prompt_tokens", timing.get("prompt_n"))
    output = usage.get("completion_tokens", timing.get("predicted_n"))
    if type(prompt) is not int or type(output) is not int or prompt <= 0 or output < 0:
        raise RuntimeError("Missing token usage")
    return {
        "raw": result["message"].get("content"),
        "finish": result.get("finish_reason"),
        "latency_s": elapsed,
        "prompt_tokens": prompt,
        "completion_tokens": output,
        "timings": timing,
    }


@contextmanager
def worker(backend, root):
    metal = backend == "metal"
    baseline = memory()["swap_mib"] if metal else None
    if metal:
        guard(memory(), baseline, 0)
    weights = CACHE / MODEL.filename
    verify(weights, MODEL)
    devices = subprocess.check_output(
        [SERVER, "--list-devices"], stderr=subprocess.STDOUT, text=True, timeout=20
    )
    if DEVICES[backend] + ":" not in devices:
        raise RuntimeError("No requested GPU")
    if metal:
        guard(memory(), baseline, 0)
    stamp = time.time_ns()
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp, (root / f"{stamp}.log").open("x") as log:
        sock = str(Path(tmp) / "m1.sock")
        start = time.monotonic()
        stop = threading.Event()
        errors = []
        with subprocess.Popen(
            [SERVER, "--model", weights, "--host", sock, *flags(backend)],
            stdout=log,
            stderr=subprocess.STDOUT,
        ) as proc:

            def watch():
                try:
                    with (root / f"{stamp}.jsonl").open("x") as f:
                        while not stop.wait(1) and proc.poll() is None:
                            if (root / "STOP").exists():
                                raise RuntimeError("Stop requested")
                            if metal:
                                m = memory()
                                m["elapsed"] = time.monotonic() - start
                                m["rss_mib"] = (
                                    int(
                                        subprocess.check_output(
                                            ["ps", "-o", "rss=", "-p", str(proc.pid)], timeout=3
                                        )
                                    )
                                    / 1024
                                )
                                print(json.dumps(m), file=f, flush=True)
                                guard(m, baseline, m["elapsed"])
                except Exception as exc:  # noqa: BLE001
                    if not stop.is_set():
                        errors.append(str(exc))
                        proc.kill()

            thread = threading.Thread(target=watch, daemon=True)
            thread.start()
            try:
                client = LocalConnection(sock)
                while proc.poll() is None:
                    if time.monotonic() - start >= 300:
                        raise TimeoutError("Startup timeout")
                    try:
                        props = client.query("/props")
                    except (FileNotFoundError, ConnectionRefusedError):
                        props = None
                    if props:
                        validate(props)
                        yield client, props, start
                        break
                    time.sleep(0.25)
                else:
                    raise RuntimeError("Startup failed")
            finally:
                stop.set()
                thread.join()
                proc.terminate()
                try:
                    proc.wait(10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                if errors:
                    raise RuntimeError(errors[0])
