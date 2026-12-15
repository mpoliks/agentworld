# Handoff: the Tensorbook takes over

Written 2026-12-14, at the end of week 1, on the Mac. From here on, the Lambda
Tensorbook is where models run and experiments happen. This page gives the
state of the work, the setup, the week-1 pilot that is still to run, and a
brief for a Claude Code session on the Tensorbook.

## State of the work

- **Branch:** `lab-week1`, branched from `main`. It holds:
  - the repo reorganisation;
  - the research report (`reports/`, notes in `research_notes/`);
  - the 4-week plan (`docs/plans/experiment_generator.md`);
  - the original simulations, moved to `legacy/`;
  - the new platform in `lab/`.
- **Built and checked:**
  - double-entry ledger and double auction;
  - zero-intelligence and scripted baselines;
  - model policies for local open-weight models (any OpenAI-compatible server) and for Jev;
  - runner with spending cap, run logs and manifests, `awlab` CLI, and trace inspector;
  - 26 tests;
  - `awlab check-zi` passes: ZI-C efficiency 0.98 against ZI-U 0.83, the Gode and Sunder result.
- **Not yet done:** no real model has run. Every model-path test used an offline stand-in. That is the first job on the Tensorbook.

## Decisions already made (carry these forward)

The full log is [`docs/decisions.md`](../decisions.md), and every piece of research is indexed in [`research_notes/README.md`](../../research_notes/README.md).

- **Models:** local first. Free baselines and local open-weight models do the bulk of the work; TypeSafe's Jev is the cheap hosted arm. The Claude API is optional and off by default. Any paid backend needs `--max-usd`.
- **Headline experiment:** Experiment 3, the Exocapitalism module (instruction set, lift/drag/last mile, convex suppression, performativity). Experiments 1 and 2 are instrument checks only.
- **Definitions:** `docs/concepts/exocapitalism.md` and `empire.md` are canonical. Marek corrects them before pre-registration, at the end of week 2.
- **Venues:** a theory-journal paper and methods preprint, plus a long-form Antikythera / e-flux piece.
- **Code:** new work goes in `lab/`. `legacy/` is reference only.

## 1. Check the machine

```bash
nvidia-smi
```

Note the GPU model and its memory. That decides the model size:

| GPU memory | Start with | Also try |
| --- | --- | --- |
| 16 GB or more | `qwen3:8b` | `qwen3:14b`, `gemma3:12b` |
| 8 GB | `qwen3:8b` (the default 4-bit build is about 5 GB) | `qwen3:4b` if the 8B model is slow |
| less | `qwen3:4b` | |

## 2. Install the tools

uv manages Python and the project environment. Ollama serves the model.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

```bash
ollama pull qwen3:8b
```

Ollama answers 4 requests at once by default. To match the cards' `max_concurrency: 4`, or to raise both, set `OLLAMA_NUM_PARALLEL` in the Ollama service environment.

## 3. Get the code and check it

```bash
git clone https://github.com/mpoliks/agentworld.git && cd agentworld && git checkout lab-week1
```

```bash
cd lab && uv sync --extra dev && uv run pytest && uv run awlab check-zi
```

Expect 26 passed, then `PASS: ZI-C 0.980 >= 0.90 and > ZI-U 0.826`. If those numbers differ, stop and find out why before running models: the engine is seeded and should reproduce them exactly.

## 4. One real decision

```bash
uv run awlab ping cards/pilot_local.yaml local
```

This sends one trading decision to the local model and prints:
- the raw reply;
- any reasoning the model returned (`qwen3` thinks inside `<think>` tags, which the adapter splits out);
- the parsed action and the parse status;
- tokens and latency.

The parsed action should be a `bid` with a price. If the parse status shows an error, look at the raw reply before going further:
- **Reasoning that stops mid-sentence and no JSON** means the reply hit its token limit. Reasoning counts against `max_tokens`, set to 4096 in the pilot card's `params`. Raise it.
- **JSON with wrong field names** means the server ignored the JSON schema in `response_format`. Update Ollama; the parser still accepts a JSON object anywhere in the reply.

## 5. The week-1 pilot

The pilot measures what a model decision costs in time on this machine, and whether the model trades sensibly. Start with one seed:

```bash
uv run awlab run cards/pilot_local.yaml -p zic -p local_standard -p local_neutral --seeds 1
```

Then, if one seed took less than about 20 minutes, run all three:

```bash
uv run awlab run cards/pilot_local.yaml -p zic -p local_standard -p local_neutral
```

The summary prints efficiency per population, model calls, errors and cost ($0 for local runs). Open a run in the inspector:

```bash
uv run awlab inspect runs/<batch>/<run_id>
```

Record the results in a new file, `docs/pilots/week1_pilot.md`, and commit it. Run outputs under `lab/runs/` are not committed. Record:
- GPU, model name, and the weights digest from the run's `manifest.json`;
- seconds per decision: mean of `latency_s` in `calls.jsonl`, and the wall time of the run;
- tokens in and out per decision;
- parse-error rate;
- efficiency for `zic`, `local_standard` and `local_neutral`, paired by seed;
- anything odd seen in the inspector: losing trades, repeated rejected orders, reasoning that misreads the rules.

These numbers set how many model cells fit in weeks 2 and 3. Update the plan's budget section with them.

### If generation is slow

`qwen3` reasons at length before answering. If decisions take well over 10 seconds, measure first, and only then try options in this order:
1. a smaller model;
2. `OLLAMA_NUM_PARALLEL=8` with `max_concurrency: 8` in the card;
3. turning reasoning off for a comparison arm. That makes reasoning a factor in the experiment rather than a silent setting, so add it to the card as its own population and backend.

### Jev (optional)

- **Hosted:** set `TYPESAFE_BASE_URL` and `TYPESAFE_API_KEY`, add `price_per_mtok` to the `jev` backend in the card, then run with `-p jev_local --max-usd <cap>`. Before any paid run, confirm the hosted URL, the auth scheme and the price against TypeSafe's documentation. The adapter follows the wire format described by the community local-jev project and has only been tested against a mock.
- **Local:** the community `local-jev` server implements the same API with its own small local models. It is a third-party project, so review it before installing. Its default port, 8765, clashes with `legacy/`'s dashboard server.

## 6. Then week 2

From the plan:
1. Build the Experiment 3 environments:
   - 3B, the claims market with last-mile workers who can refuse work, layers of claims anyone can issue, and paid legibility work as drag;
   - 3C, the suppression and peg environment with arbitrageurs;
   - 3D, the performativity environment.
2. Add the experiment-card schema for those environments and the design-matrix generator. Run every card's full grid on the free baselines first.
3. Run the remaining instrument checks on local models: first-proposal bias and unprompted duopoly pricing.
4. Write the ODD+LLM documentation.
5. File the pre-registration on OSF at the end of week 2, after Marek's corrections to the concept docs.

## Brief for a Claude Code session on the Tensorbook

Paste this as the first message. Claude's memory from the Mac does not travel with the repo.

> We're continuing Agentworld Lab on this machine (a Lambda Tensorbook) from the `lab-week1` branch. Read `docs/plans/tensorbook_handoff.md`, then `docs/plans/experiment_generator.md` and `lab/README.md`.
>
> Decisions so far:
> - Models are local first: free baselines, Ollama on this GPU, and Jev as an optional hosted arm. No Claude API, and no paid call without `--max-usd`.
> - Experiment 3 (the Exocapitalism module) is the headline.
> - `docs/concepts/exocapitalism.md` is canonical.
>
> Start with sections 1–5 of the handoff: check the GPU, install uv and Ollama, verify the tests and `check-zi`, ping the model, run the one-seed pilot, and write up `docs/pilots/week1_pilot.md`. Ask me before installing anything beyond uv, Ollama and the model, and before pushing.
