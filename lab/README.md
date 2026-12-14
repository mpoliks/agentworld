# Agentworld Lab

An experiment generator for economies of agents: zero-intelligence and
scripted baselines, local open-weight language models, and typed-decision
models (TypeSafe's Jev) trading in the same institutions, with every flow
booked on a double-entry ledger. The plan it implements is
[`docs/plans/experiment_generator.md`](../docs/plans/experiment_generator.md).

Week 1 status: the instrument is built and checked on free agents. No model
has been run yet. Model runs move to the Tensorbook: see
[`docs/plans/tensorbook_handoff.md`](../docs/plans/tensorbook_handoff.md).

## Setup

```bash
cd lab
uv sync --extra dev
uv run pytest
```

## Commands

```bash
uv run awlab check-zi                      # instrument check: Gode & Sunder ZI result
uv run awlab run cards/instrument_zi.yaml  # write a batch of runs to runs/
uv run awlab run cards/smoke_fake.yaml     # whole model path, offline stand-in models
uv run awlab inspect runs/<batch>/<run>    # open a run in the trace inspector
```

### Local models (free)

The `chat` policy talks to any OpenAI-compatible server: Ollama, vLLM,
llama.cpp's `llama-server`, LM Studio. The server can run on this machine or
on a GPU machine on the network.

```bash
ollama pull qwen3:8b
uv run awlab ping cards/pilot_local.yaml local                     # one real decision
uv run awlab run cards/pilot_local.yaml -p zic -p local_standard -p local_neutral
uv run awlab run cards/pilot_local.yaml --url local=http://<gpu-host>:11434/v1
```

### Jev

The `choice` policy speaks Jev's `/v1/systemone` wire format. Legal moves
(pass, or a bid/ask at each price on a grid) are offered as named options,
and the move is sampled from the returned probabilities with a logged seed.
It defaults to a local-jev server at `http://127.0.0.1:8765`. For hosted Jev, set
`TYPESAFE_BASE_URL` and `TYPESAFE_API_KEY`, give the backend a
`price_per_mtok`, and pass `--max-usd`. The hosted URL, auth scheme and price
are still to be checked against TypeSafe's docs.

### Spending

Backends with a price are refused unless a run has a spending cap above
zero (`max_usd` in the card or `--max-usd`). Each paid request is priced at a
deliberately high estimate before it is sent, and a run stops
(`budget_exhausted`) rather than exceed the cap.

## Layout

| Path | What |
| --- | --- |
| `agentworld_lab/ledger.py` | double-entry ledger, function and layer tags |
| `agentworld_lab/market/` | induced-value markets, round-synchronous double auction |
| `agentworld_lab/agents/` | ZI-C, ZI-U, markup; chat and typed-decision model policies, prompts, framings |
| `agentworld_lab/models/` | OpenAI-compatible, Jev and offline stand-in backends |
| `agentworld_lab/runner.py` | runs every population × seed in lockstep, batching model calls |
| `agentworld_lab/runlog.py` | Parquet logs, manifests, trace export |
| `cards/` | experiment cards |
| `viz/inspector/` | trace inspector (static page) |
| `runs/` | run output (not committed) |

## What every run records

The manifest pins:
- the card digest;
- the git commit and dirty flag;
- digests of the engine source and the prompt templates;
- the seed, which also fixes the market's values and costs, so populations are paired by seed;
- backend details, including the weights digest where Ollama reports it.

Every model request and response goes to `calls.jsonl`, including:
- what the agent saw;
- the returned reasoning or probability distribution;
- tokens, latency and dollars;
- parse failures, which are counted rather than hidden.
