# P1 · Single GPU speed test for #17

**CPU validation only. No rental or inference yet.** The private funding
agreement and operator scheduling precede rental. Use one 48 GB GPU.
Check the quoted price, driver support, free space and provider shutdown
controls before allocating. No second GPU or study. Record Qwen separately
if later approved. This implementation targets Gemma only.

## CPU preparation

In the repo's Python 3.12 environment ensure jsonschema==4.26.0 is installed.
This is a benchmark-only dependency. The first command only prints the plan.
The tests use local scripted replies, including a barrier for each target load.

```bash
.venv/bin/python -m scripts.astra.parallel.benchmark --out unused
.venv/bin/python -m pytest -q scripts/astra/parallel
```

The client reuses P1's HTTP schema translation, with a different server
version for [reasoning budgets](https://github.com/vllm-project/vllm/blob/v0.35.0/docs/features/reasoning_outputs.md).
The [four-bit checkpoint](https://huggingface.co/cyankiwi/gemma-4-12B-it-AWQ-INT4/tree/26b1ea81593d6a085d7bd2c202f6c7b697741f14)
uses compressed tensors. Treat this as a new deployment, separate from GGUF
and llama.cpp. Public model metadata and versioned sources were checked.
Runtime compatibility, speed and memory remain unverified.

## Human operator only

Use a private GPU environment with SSH. Expose no inference port publicly.
Set a provider-side termination deadline within the agreed remaining budget.
Client time limits do not terminate a rental. On the host use vLLM 0.35.0,
record the actual image digest, GPU, drivers, startup command and model
revision in a private launch record. Check downloaded revision locally.
Start a separate memory log before warmup and keep it through shutdown.

```bash
nvidia-smi --query-gpu=timestamp,memory.used,memory.total,utilization.gpu --format=csv -l 1 > gpu.csv &
vllm serve cyankiwi/gemma-4-12B-it-AWQ-INT4 \
  --revision 26b1ea81593d6a085d7bd2c202f6c7b697741f14 \
  --host 127.0.0.1 --port 8000 --reasoning-parser gemma4 \
  --language-model-only --max-model-len 4096 --max-num-seqs 128 \
  --gpu-memory-utilization 0.90 --no-enable-prefix-caching --generation-config vllm
```

From the client forward loopback port 18000 to remote 127.0.0.1:8000 over
SSH. Use a fresh private destination outside the repository. Record setup
seconds since rental started and the actual hourly compute rate. Supply
the lowercase SHA256 of the launch record. The client checks /version
and /v1/models. These do not independently authenticate the weights.

```bash
.venv/bin/python -m scripts.astra.parallel.benchmark --operator-approved \
  --out "${PRIVATE_OUT:?}" --port 18000 --configuration "${LAUNCH_SHA256:?}" \
  --usd-hour "${RATE:?}" --setup-seconds "${SETUP_SECONDS:?}"
.venv/bin/python -m scripts.astra.parallel.note "$PRIVATE_OUT"
```

**Always terminate the rental on completion or failure.** Preserve logs
privately first. Check for remaining volumes and verify the billing rate
has stopped. Record actual charges separately. Never publish account
identifiers, credentials, endpoints, raw prompts or replies.

## What is timed

Replay 1,632 observations from four scripted 51-turn closed Factory control
games, seeds 830001–830004. Output never enters game state. Report actual
prompt lengths against the target of about 880. No prefix caching. Each load
uses a distinct range starting at 830000000 + 2000000 × zero-based load index.
The modes intentionally share the same ordered prompt and seed prefix for
a load. Faster modes can see more calls. No inference about behaviour or
independence from this workload.

Run off then on at 8, 32, 64 and 128 concurrent client requests. Each cell
warms up sequentially with eight requests. On includes a 32-token forced
budget probe requiring exactly 32 reported thinking tokens and a valid
answer. Early natural termination can conservatively block the test.
Subsequent on calls allow 2,000 thinking tokens plus 700 for the answer.
Off allows 700. Stop for unexpected or missing accounting. Cap fraction
counts reported equality, which cannot distinguish natural stops exactly
at the limit. Validity requires a normal stop and schema-valid JSON. This
does not check economic competence or action feasibility.

Each timed cell admits work for 180 seconds, replacing completed calls up
to its concurrency limit. Include final drain in throughput. Eight windows
total 24 minutes plus warmup, setup and drain. A timed timeout or subthreshold
coverage/validity ends admission and skips higher loads in that mode only.
Preflight, accounting, server errors and STOP still halt both modes.
Create STOP in the output directory to prevent further admission. The
client checks a one-hour deadline between submissions and allows up to
600 s socket timeout per benchmark call. Count calls over 180 s and timeouts. Log each completed call immediately.
A failed attempt stays in the denominator. Preserve failed loads and
mark subsequent unavailable cells. No automatic replay. Verify any
suspected OOM against server logs. Review any new attempt on fresh seeds.

Median and nearest-rank p95 include failed attempts. Token averages use
calls with accounting. Timed compute cost per 408 calls equals hourly rate
times 408 divided by attempted calls/hour. Also report cost per 408 valid
calls. These estimates assume saturation and exclude game synchronization,
setup, idle time and storage. Compare actual incurred charges separately.
Review at least 98% validity and cost against the API before the separate
rules screen. No registered game, training or economic result here.
