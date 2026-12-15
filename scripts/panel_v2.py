"""Run or inspect the local evidence-first panel without modifying v1 results."""

import argparse
import fcntl
import hashlib
import json
from dataclasses import asdict
from http.client import HTTPException
from pathlib import Path
from subprocess import SubprocessError

from scripts.local_llama import BUILD, FLAGS, worker
from scripts.open_models import CACHE, MODELS, download, verify
from scripts.paired_pilot import RUN, write_json
from scripts.panel_protocol import score, trials

COHORT = ("phi", "nanbeige43", "granite42", "gemma4", "olmo3", "ministral3", "qwen4")
PARAMS = {
    "temperature": 0,
    "seed": 42,
    "max_tokens": 96,
    "cache_prompt": False,
    "chat_template_kwargs": {"enable_thinking": False},
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def resume(out, metadata, jobs):
    if not out.exists():
        return {"metadata": metadata, "records": []}
    saved = json.loads(out.read_text())
    records = saved["records"]
    if (
        saved["metadata"] != metadata
        or len(records) > len(jobs)
        or any(any(r.get(k) != v for k, v in job.items()) for r, job in zip(records, jobs))
        or any("answer" not in r for r in records)
    ):
        raise ValueError(f"Existing results do not match the pinned experiment: {out}")
    return saved


def describe(result):
    s = result["score"]
    return (
        f"evidence {s['evidence_correct']}/{s['trials']}, "
        f"controls {s['controls_correct']}/{s['controls']}, "
        f"tradeoffs {s['tradeoffs']}"
    )


def run_model(name, panel, jobs, metadata, fetch):
    out = panel / f"{name}.json"
    model = MODELS[name]
    result = resume(out, {**metadata, "model": asdict(model)}, jobs)
    records = result["records"]
    if len(records) < len(jobs):
        path = CACHE / model.filename
        print(f"{name}: checking {model.filename}", flush=True)
        if fetch:
            download(model)
        else:
            verify(path, model)
        print(f"{name}: verified, starting local inference", flush=True)
        with worker(path, panel / f"{name}.log") as (client, template):
            fingerprint = digest(template.encode())
            if result.setdefault("template_sha256", fingerprint) != fingerprint:
                raise ValueError("Chat template changed during run")
            for job in jobs[len(records) :]:
                response = client.query(
                    "/v1/chat/completions",
                    {
                        **PARAMS,
                        "messages": [{"role": "user", "content": job["prompt"]}],
                        "grammar": job["grammar"],
                    },
                )
                choice = response["choices"][0]
                records.append(
                    {
                        **job,
                        "answer": choice["message"].get("content"),
                        "finish_reason": choice["finish_reason"],
                    }
                )
                write_json(out, result)
                if len(records) % 8 == 0:
                    print(f"{name}: {len(records)}/{len(jobs)}", flush=True)
    result["score"] = score(records)
    write_json(out, result)
    print(f"{name}: {describe(result)}", flush=True)


def status(panel, names, total):
    for name in names:
        model = MODELS[name]
        path = CACHE / model.filename
        partial = path.with_suffix(".gguf.part")
        out = panel / f"{name}.json"
        error = panel / f"{name}.error.json"
        if error.exists():
            state = f"failed: {json.loads(error.read_text())['error']}"
        elif out.exists():
            result = json.loads(out.read_text())
            state = (
                describe(result) if "score" in result else f"{len(result['records'])}/{total} saved"
            )
        elif path.exists():
            state = "cached"
        elif partial.exists():
            state = f"download {partial.stat().st_size / model.size:.1%}"
        else:
            state = "not downloaded"
        print(f"{name}: {state}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=RUN)
    parser.add_argument("--fetch", action="store_true", help="Fetch missing pinned weights")
    parser.add_argument("--status", action="store_true", help="Read only; never load models")
    parser.add_argument("models", nargs="*", help="Default: " + " ".join(COHORT))
    args = parser.parse_args()
    names = args.models or COHORT
    if set(names) - MODELS.keys() or len(names) != len(set(names)):
        parser.error("Select distinct models from: " + " ".join(MODELS))
    raw = (args.run / "summary.json").read_bytes()
    jobs = list(trials(json.loads(raw)))
    panel = args.run / "panel-v2"
    if args.status:
        status(panel, names, len(jobs))
        return
    metadata = {
        "summary_sha256": digest(raw),
        "protocol_sha256": digest(json.dumps(jobs, sort_keys=True).encode()),
        "build": BUILD,
        "flags": FLAGS,
        "params": PARAMS,
    }
    panel.mkdir(exist_ok=True)
    failed = []
    with (CACHE.parent / "panel-v2.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("A local v2 queue is already running")
        for name in names:
            error = panel / f"{name}.error.json"
            error.unlink(missing_ok=True)
            try:
                run_model(name, panel, jobs, metadata, args.fetch)
            except (
                OSError,
                HTTPException,
                RuntimeError,
                SubprocessError,
                ValueError,
                KeyError,
                IndexError,
            ) as exc:
                # Retain the verified prefix and continue with independent checkpoints.
                failed.append(name)
                message = f"{type(exc).__name__}: {exc}"
                write_json(error, {"error": message})
                print(f"{name}: {message}", flush=True)
    if failed:
        raise SystemExit("Incomplete models: " + ", ".join(failed))


if __name__ == "__main__":
    main()
