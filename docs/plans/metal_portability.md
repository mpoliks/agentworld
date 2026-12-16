# Apple Silicon portability probe

Exploratory equipment test on a separate operator-authorized Mac. No experimental
batch, settled market, saved decisions, F3 seeds, or writes to completed studies.
The Tensorbook remains the reference. Never run this concurrently with another
worker on the same host. Obtain explicit operator authorization before execution.

## Setup

Use Apple arm64 Python 3.12 with the tensorbook extra and jsonschema 4.26.0.
From GitHub ggml-org/llama.cpp release b13304, verify the macos-arm64 archive
against SHA-256 6c4d5ed3789979c6fc1849fea865f81e1bb3cc076eda7c2dfeb5b8a00e27f769
before unpacking into .agentworld/runtime. Check llama-b13304/llama-server
reports MTL0 and commit 2dbf557c4. The model helper checks the repository's
pinned GGUF size and SHA-256. Keep all logs, binaries and weights ignored.

```bash
source .venv/bin/activate
python -m pytest -q scripts/astra/test_metal.py
python -m scripts.open_models gemma4
d=$(mktemp -d .agentworld/metal-XXXXXX)
python -m scripts.astra.metal "$d/probe"
```

## Interpretation

One short-lived offline server on a private Unix socket for each of 1, 2, 4 and
8 slots. Keep 4096 tokens per slot and the swarm sampler. Explicitly select
MTL0 and disable host prompt-cache storage to bound memory. Verify build, chat
template and slot count. Inspect server logs for actual Metal offload.
Stop on memory pressure above normal, more than 256 MiB system swap growth
from initial baseline, telemetry loss, invalid replies or 300 seconds per worker.
Memory sampling at one-second intervals can miss peaks. RSS omits some GPU
allocations. System swap measures the entire machine.

Submit the same eight Factory3 opening observations (fixture 87001, independent
request seed namespace) at each concurrency. Count valid single-action responses
against Protocol2 JSON Schema. This measures format, without asserting feasibility
or performance of a chosen action. Report token totals divided by summed server
phase seconds per stream and generated tokens divided by elapsed wall seconds
for the whole wave. Prefix caching, later market history, sampler variance, retries,
model loading, thermal throttling and settlement overhead can all change timings.

For eight replies in t seconds, Stage 3 takes roughly 180t / 3600 hours per
seed and Stage 2 takes 309t / 3600. Floor 28800 / (rounds × t) for complete
seeds per eight hours. These are planning estimates from one opening round.
No overnight run is part of this test.
