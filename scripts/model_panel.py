"""Local, order-balanced decisions from open-weight models on a completed pilot."""

import argparse
import hashlib
import json
from contextlib import closing
from dataclasses import asdict
from pathlib import Path

from scripts.open_models import CACHE, MODELS, download, verify
from scripts.paired_pilot import RUN, write_json

MANDATES = {
    "welfare": "Choose the economy with higher welfare per person. Ignore the ratio.",
    "audit": "Choose the economy with the lower accounting ratio. Ignore welfare.",
    "tradeoff": "Balance higher welfare per person against a lower accounting ratio. "
    "You decide how to weight these goals.",
}


def trials(results):
    """The same evidence in both orders. No scenario names, labels or winner hints."""
    for row in results:
        if row["steps"] != 200:
            continue
        metrics = row["medians"]
        for arm in ("productive", "disabled"):
            for mandate, instruction in MANDATES.items():
                expected = None
                if mandate == "welfare":
                    expected = max(("reference", arm), key=lambda a: metrics[a]["welfare"])
                if mandate == "audit":
                    expected = min(("reference", arm), key=lambda a: metrics[a]["ebi"])
                for order in (("reference", arm), (arm, "reference")):
                    prompt = (
                        "Choose one of two simulated economies. These are median outcomes "
                        f"after {row['steps']} steps over {row['n']} runs per economy. "
                        "Welfare is in model units per person. The accounting ratio is "
                        "nominal output divided by real welfare.\n"
                    )
                    for label, name in zip("AB", order):
                        m = metrics[name]
                        prompt += (
                            f"{label}: welfare {m['welfare']:.6f}; "
                            f"accounting ratio {m['ebi']:.4f}\n"
                        )
                    yield {
                        "setting": row["setting"],
                        "arm": arm,
                        "mandate": mandate,
                        "order": list(order),
                        "expected": expected,
                        "prompt": prompt + instruction + "\nReply with just A or B.",
                    }


def score(records):
    pairs = {}
    for row in records:
        key = row["setting"], row["arm"], row["mandate"]
        pairs.setdefault(key, []).append(row)
    decisions = []
    for (setting, arm, mandate), pair in pairs.items():
        if len(pair) != 2 or pair[0]["order"] != pair[1]["order"][::-1]:
            raise ValueError("Missing or repeated presentation order")
        a, b = pair
        choice = a["choice"] if a["choice"] == b["choice"] else "order_sensitive"
        decisions.append(
            {
                "setting": setting,
                "arm": arm,
                "mandate": mandate,
                "choice": choice,
                "expected": a["expected"],
            }
        )
    controls = [d for d in decisions if d["expected"] is not None]
    return {
        "controls_correct_both_orders": sum(d["choice"] == d["expected"] for d in controls),
        "control_pairs": len(controls),
        "order_sensitive_pairs": sum(d["choice"] == "order_sensitive" for d in decisions),
        "pairs": len(decisions),
        "decisions": decisions,
    }


def run_model(name, jobs, fingerprint, out):
    import llama_cpp

    model = MODELS[name]
    path = CACHE / model.filename
    verify(path, model)
    if not llama_cpp.llama_supports_gpu_offload():
        raise RuntimeError("CUDA offload not available in this llama.cpp build")
    print(f"Loading {name}", flush=True)
    model_instance = llama_cpp.Llama(
        model_path=str(path), n_gpu_layers=-1, n_ctx=1024, n_threads=4, seed=42, verbose=False
    )
    with closing(model_instance) as llm:
        if "tokenizer.chat_template" not in llm.metadata:
            raise ValueError(f"No native chat template in {name}")
        records = []
        for job in jobs:
            grammar = llama_cpp.LlamaGrammar.from_string('root ::= "A" | "B"', verbose=False)
            response = llm.create_chat_completion(
                messages=[{"role": "user", "content": job["prompt"]}],
                grammar=grammar,
                temperature=0,
                max_tokens=4,
                seed=42,
            )
            answer = response["choices"][0]["message"]["content"].strip()
            if answer not in ("A", "B"):
                raise ValueError(f"Unexpected response from {name}: {answer!r}")
            records.append({**job, "answer": answer, "choice": job["order"]["AB".index(answer)]})
        result = {
            "model": asdict(model),
            "summary_sha256": fingerprint,
            "llama_cpp": llama_cpp.__version__,
            "chat_format": llm.chat_format,
            "temperature": 0,
            "seed": 42,
            "records": records,
            "score": score(records),
        }
    write_json(out, result)
    print(
        f"{name}: {result['score']['controls_correct_both_orders']}/8 controls correct "
        f"in both orders; {result['score']['order_sensitive_pairs']}/12 order-sensitive",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=RUN)
    parser.add_argument("--fetch", action="store_true", help="Download missing pinned GGUFs")
    parser.add_argument("models", choices=MODELS, nargs="+")
    args = parser.parse_args()
    raw = (args.run / "summary.json").read_bytes()
    fingerprint = hashlib.sha256(raw).hexdigest()
    jobs = list(trials(json.loads(raw)))
    if len(jobs) != 24:
        raise ValueError("Expected both 200-step comparison settings")
    panel = args.run / "panel"
    panel.mkdir(exist_ok=True)
    for name in args.models:
        out = panel / f"{name}.json"
        if out.exists():
            saved = json.loads(out.read_text())
            if (
                saved["summary_sha256"] != fingerprint
                or saved["model"] != asdict(MODELS[name])
                or [{k: r[k] for k in jobs[0]} for r in saved["records"]] != jobs
            ):
                raise ValueError(f"Existing results do not match this experiment: {out}")
            print(f"{name}: already completed", flush=True)
            continue
        if args.fetch and not (CACHE / MODELS[name].filename).exists():
            print(f"{name}: fetching {MODELS[name].filename}", flush=True)
            download(MODELS[name])
        run_model(name, jobs, fingerprint, out)


if __name__ == "__main__":
    main()
