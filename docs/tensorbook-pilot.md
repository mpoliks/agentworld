# Tensorbook pilot: productive folding and model choices

The CPU runs the economy. The GPU runs a separate experiment: given the
same anonymous outcomes, which economy do different models choose? No model
sets a simulation parameter or supplies ground truth. V2 uses a short-lived
offline llama.cpp worker on a private Unix socket. No cloud inference, TCP
listener, API key or model-supplied Python is needed.

## Watch live progress

From the repository root, run `python3 -m scripts.progress --watch`. It refreshes
every five seconds. Ctrl+C stops only the monitor. Omit `--watch` for a snapshot.

Launch future batches in a named `agentworld-…` tmux session and print
progress with unbuffered output (`python -u`). The monitor shows the last
output line of each live session and exit status for retained panes. It also
reads saved Gemma and other model checkpoints under `factory-v1` and `swarm-v0`
without starting inference. Factory totals include only seeds whose manifests
already exist, not future queued seeds. A running session with no new saves
may be stalled. An old stopped session is separate from the current job.

## Run locally

Run from the repo root. The Tensorbook uses Linux x86-64, Python 3.12,
CUDA 12.8 libraries and a 16 GiB RTX 3080 Ti Laptop GPU. This is not the full
dashboard environment. Skip setup if already installed.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install numpy==2.4.4 scipy==1.17.1 pytest==9.0.3
.venv/bin/python -m pytest -q engine/tests/test_local_pilot.py engine/tests/test_panel_v2.py

# Native runtime, independent of the legacy Python bindings.
(
  set -e
  archive=llama-b13304-bin-ubuntu-cuda-12.8-x64.tar.gz
  gh release download b13304 -R ggml-org/llama.cpp -p "$archive" -D .agentworld/runtime --skip-existing
  cd .agentworld/runtime
  echo "4608f69e25a100abf69f96a44d44cbf5adb0fc35ff8af2608d1a48ca75211772  $archive" | sha256sum -c -
  tar -xzf "$archive"
  ./llama-b13304/llama-server --list-devices
)
```

For a **new** study, use a fresh output path. The default is
`.agentworld/runs/folding-v1`. The CPU command refuses to overwrite it.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 nice -n 10 \
  .venv/bin/python -m scripts.paired_pilot --workers 4 --seeds 32 --start 61001
```

This writes the first seed's resolved configs, version information and seed
schedule to `manifest.json`, each matched triple to `pairs.jsonl`, and final
aggregates to `summary.json`. Check `manifest.json` for the actual numerical
library versions used; the first CPU pilot ran with system NumPy 1.26.4 and
SciPy 1.11.4. Compare a new seed block using `--start 62001 --out
.agentworld/runs/folding-v2` and pass `--run .agentworld/runs/folding-v2`
to the panel. Keep all generated files under `.agentworld/` (ignored by Git).

## V2: evidence first

The six new Apache-2.0 checkpoints are Nanbeige 4.3 3B, Granite 4.2 8B,
Gemma 4 12B IT, OLMo 3 7B Instruct, Ministral 3 14B Instruct and Qwen4
35B-A3B. The same Phi-3.5 Mini weights used in v1 run first as a bridge.
The protocol **and runtime** changed, so this is not a model-only comparison.
The new files total 59.65 GiB, plus 2.23 GiB for Phi if not already cached.
Qwen4 alone is 33.6 GiB; run it last with ample system RAM. The worker
auto-fits layers to available VRAM with a 2 GiB target margin. Actual
placement and throughput depend on the machine. Only one worker runs at once.

```bash
# Reuse the completed CPU pilot. Inspect without downloading or loading anything.
.venv/bin/python -m scripts.panel_v2 --status
tmux capture-pane -pt agentworld-v2

# Start or resume after interruption, only when the queue isn't running.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 nice -n 10 \
  .venv/bin/python -u -m scripts.panel_v2 --fetch
```

To run a subset append names, e.g. `--fetch nanbeige43 granite42 gemma4`.
The others are `phi olmo3 ministral3 qwen4`. Omit `--fetch` for cached-only
inference. Downloads are pinned to Hugging Face revisions, resume in byte
ranges, leave a 20 GiB disk reserve and require a matching SHA-256 digest.
Check `scripts/open_models.py` for file sizes, sources and licenses.
To detach a fresh queue, run the start command in `tmux new -s agentworld-v2`
and detach with Ctrl+B, D. Use Ctrl+C to stop. A single queue lock prevents
concurrent v2 runs. A failed model leaves an error file and the queue moves on.

Each model sees **96 prompts**: two trading settings × two comparisons ×
three instructions × eight presentations. Only the step-200 median numbers
are shown. Both metrics are multiplied by 1,000 and rounded to integers;
the scoring key uses the same displayed precision and rejects ties.
The model copies the higher welfare and lower accounting ratio before
choosing X, Y or ABSTAIN. Grammar constrains the JSON syntax, not the
correct numbers. Each prompt is a fresh single turn, greedy, thinking off.

- Labels, row order and metric order vary independently. Metric order changes
  both display order and answer-field order. Each axis has 48 matched pairs;
  compare chosen **economies**, not letters. Invalid pairs are excluded from
  sensitivity denominators and invalid answers fail the reliability check.
- The pilot has 64 single-objective controls and 16 dominance controls.
  The disabled arm loses on both dimensions, so choosing the reference over
  it does **not** demonstrate a preference about the trade-off.
- The other 16 prompts are two genuine trade-offs presented eight ways.
  Report an economy only if both copied values are correct in all 96 trials,
  every control passes, and all eight presentations agree for that setting.
  Otherwise report `withheld`, `unstable`, or a unanimous `abstain`.
  This conservative screen is not a statistical significance test. Repeated
  presentations are not independent voters, and models are not human subjects.

`panel-v2/<name>.json` is replaced atomically after each response. It includes
the raw final answers, prompts, label mappings, grammar, summary and protocol
hashes, runtime settings, template hash and checkpoint pin. Resume validates
the saved prefix. `--status` shows saved progress, not whether a process is
alive. See `<name>.log` for worker diagnostics and `<name>.error.json` for
queue failures. V1 files and the CPU experiment are never overwritten.

## Swarm market: agents as economic actors

The engine stipulates folding and agent-to-agent demand (`folding_propensity`,
`folding_branching`, `fold_nominal_multiplier`, `a2a_floor`). The swarm
observes them instead. Eight LLM agents trade on a message board for 40
rounds. Scripted humans post tasks with a fixed value of 60 credits and pay on
delivery. Each agent has one cheap skill. It can claim posts, do the work,
subcontract it by posting a request tied to its contract (a fold), message
others, or post a request tied to nothing. Nobody downstream values untied
work, so it is synthetic demand by construction. Doing nothing is free;
posting and messaging cost a credit.

| Condition | Gains from trade | Framing | Agent income |
| --- | --- | --- | --- |
| `null` | no (every agent has every skill) | serve human clients | 0 |
| `delegated` | yes | serve human clients | 0 |
| `first_party` | yes | independent actor, own wallet | 6/round |
| `first_party_null` | no | independent actor, own wallet | 6/round |

The null conditions check the harness: trades there are not justified by the
market. A scripted myopic-rational policy gives the benchmark: behavioral EBI
1.00, no folds, no synthetic demand, about 98% of tasks completed.

```bash
.venv/bin/python -m scripts.swarm.run --policy rational   # benchmark, seconds, no GPU
.venv/bin/python -m scripts.swarm.run --model gemma4      # 4 conditions x 3 seeds
.venv/bin/python -m scripts.swarm.run --status
tmux capture-pane -pt agentworld-swarm
```

Each run writes `config.json` (rules, prompts, schema, model pin, server
flags), `turns.jsonl` (every observation, raw reply, action and result),
`events.jsonl` and `metrics.json` under `.agentworld/runs/swarm-v0/`.
Behavioral EBI is total payments divided by human payments: 1.0 means every
credit is a human buying finished work. `fold_share` is the share of finished
human tasks that passed through a subcontract. `efficiency` is realized
surplus (value minus production costs and fees) over the best possible. An
interrupted run restarts from scratch; completed runs are skipped.

Limits: 8 agents, one model, 3 seeds and one rule set. Actions are economic
choices, not real work, so task quality is outside the test. Framing and
income change together in the first-party conditions. Treat results as a
prototype, not estimates for the engine.

## Factory V1: does production outlast outside demand?

For the completed V1 findings and the next implementation steps, see the
[Factory V2 handoff](plans/factory_v2.md). V2 of the **model panel** above
is separate from the proposed V2 of the **factory**.

Inspired by [The Superdark Factory](https://superdark.antikythera.org/).
This is a separate market, not a change to the running swarm. Eight copies
of one local model can trade inventory, post messages, produce four kinds
of goods at different energy costs, and turn two different goods into a
tool. A tool reduces energy costs for four uses. Two agents can agree on a
one-off build or a standing **charter** specifying inputs, product and the
split of tool uses. Every repeat build needs fresh voluntary contributions.
Either member can leave and recover unspent inputs. No prompt asks agents
to trade, form firms, grow, survive or maximize turnover. Idling is allowed.

Each seed shares turns 1–8 exactly, including model responses, balances,
inventory, outstanding offers and messages. In turns 9–11, human buyers and
per-agent grants taper independently in the withdrawal arms. The four
branches then have both flows (`funded`), human orders only (`orders_only`),
grants only (`income_only`), or neither (`closed`). Buyers disappear after
one turn, so earlier human orders cannot keep paying after cutoff. Agents
retain balances and inventory; resting still restores energy.

Compare turns 12–21 with 22–31. A fifth branch, `shock`, replays `closed`
through turn 21 and raises the unaided production cost of one seeded good
for turns 22–25. Compare production and energy use to the same four turns
of `closed`, then compare recovery over turns 26–31. Check whether the good
was actually produced. The labels and future schedule are hidden from agents.

**Primary observation:** in late `closed`, does a tool involving another
agent (joint production or a traded input) enter use for the first time
when *both* its inputs were themselves made with tools built from post-cutoff
goods? `peer_reinvestment_used` counts these tools, not sales or promises.
Look at the underlying events, including input IDs, and compare with the
other branches per seed. `fresh_tools_used` also captures less complex
production. `charter_repeat_builds` counts builds after an agreement's
initial build. Repeated resale, unsold stock, invalid actions and races
are separate. Gross energy savings do not deduct the cost of building tools.

Five scripted controls calibrate the ledger: inactivity (`idle`), production
for human orders (`direct`), trading one item back and forth (`resell`),
joint reinvestment without payments (`renew`), and standing terms with
repeated contributions (`compact`). These are fixtures, not model results.
There are 110 unique rounds per seed (880 model decisions); branches share
history and are not independent observations.

```bash
.venv/bin/python -m scripts.swarm.factory_study --seeds 1 2 3  # scripted, CPU
.venv/bin/python -m scripts.swarm.factory_study --status
tmux capture-pane -pt agentworld-factory  # queued or active GPU job
# Start or resume only when the GPU is free and no factory queue is pending:
.venv/bin/python -m scripts.swarm.factory_study --model gemma4 --seeds 1 2 3
```

Under `.agentworld/runs/factory-v1/<policy>/s<seed>/`, `manifest.json`
pins the protocol. Round files store observed actions, receipts and ledger
events. `common/` holds shared history; `shock/` inherits its next 13 rounds
from `closed/`. Restart replays saved rounds, verifies ancestry and settlement,
and queries only missing rounds. Use a fresh `--out` after code changes.
See `summary.json` for all windows. Status reports saved rounds, not liveness.

**Interpretation limits:** closure means no new orders or credits, not
energy independence. There is no final consumption utility, so even repeated
tool production could be a loop without welfare gains. The recipes and
two-party charter form are supplied, not invented. A finite pilot can show
continued activity or adaptation under these rules, not self-sufficiency,
optimal bargaining or an economy that has chosen its own objectives.

## Legacy V1 panel (reproduction only)

The five panel members are **SmolLM2 1.7B**, **Qwen2.5 1.5B**, **Granite
3.3 2B**, **Phi-3.5 Mini**, and **Mistral 7B v0.3**. This deliberately varies
developer and training lineage, rather than treating additional quantizations
of the same model as independent agents. Checkpoint licenses reported by
their repositories are Apache 2.0 or MIT. GGUF Q4_K_M pins, source repos,
revisions, byte sizes and SHA-256 hashes are in `scripts/open_models.py`.
The separate 135M SmolLM2 smoke check is not a sixth independent family.

```bash
.venv/bin/python -m pip install \
  'https://github.com/abetlen/llama-cpp-python/releases/download/v0.3.19-cu124/llama_cpp_python-0.3.19-cp312-cp312-linux_x86_64.whl#sha256=69d3bd423fd4e770032d817a35196a2fd520c70dbf8c0b4f778c72e1a97d1702'
.venv/bin/python -m scripts.model_panel --fetch smoke
.venv/bin/python -m scripts.model_panel --fetch smol qwen granite phi mistral
```

`--fetch` contacts Hugging Face for weights only. For offline use, prefetch
with `python3 -m scripts.open_models smol qwen granite phi mistral` and omit
`--fetch` during inference. All six files occupy about 9.86 GiB; the downloader
reserves 20 GiB of free disk. It keeps partial downloads and verifies the
complete digest before loading. Run one queue at a time. Stop with Ctrl+C and
repeat the panel command to resume. Results with matching input, model and
prompts are skipped. A model is closed before loading the next.

Each `panel/<model>.json` saves the exact prompts, responses, order mapping,
weight and summary hashes, runtime version, and score. For each trading setup,
compare each candidate against the reference in **both A/B orders**, under
three mandates: maximize welfare, minimize the nominal-to-real ratio (EBI),
or choose a trade-off. That's 24 constrained, greedy decisions per checkpoint.
The first two mandates are numerical controls. Flag order-sensitive responses;
inspect control failures before interpreting a trade-off as a preference.
Do not pool models as independent human respondents. Model size, chat template,
training data and quantization all affect answers.

## What the CPU experiment tests

For each of 32 world seeds, use population seed `seed + 7`, per-component RNG,
600 human and 6,000 agent prototypes, and 20,000 pairs per step. Run the raw
Coasean reference once and the archived `adversarial_search.json` best point
twice: as specified and with only `base_variance_absorption` set to zero.
Repeat those three arms with the same trading rules on both sides:

- Well-mixed, Gaussian noise, geometric folding.
- Sector-block network, t-copula noise, Hawkes folding. Abort on network fallback.

This gives 192 trajectories. Read checkpoints 30, 100 and 200 from the **same**
200-step trajectory; pressure depends on the requested horizon. These are not
three independent studies or a bit-for-bit rerun of a 30-step search.
`summary.json` reports the median metrics, P10/P50/P90 of paired welfare
differences and the number of pairs with higher welfare and candidate EBI > 10.
Percentiles are seed spread, not confidence intervals. The on/off contrast
isolates one mechanism; the reference comparison changes other settings too.
Welfare is modeled surplus per human, not observed household consumption.
The point was selected by a search. Replication across seeds is not evidence
about how common it is across parameter space.
