# Tensorbook pilot: productive folding and agent markets

The CPU runs the economy. The GPU runs agent-market experiments, in which
local models act as first-party traders. No model sets a simulation parameter
or supplies ground truth. Inference uses a short-lived offline llama.cpp
worker on a private Unix socket. No cloud inference, TCP listener, API key or
model-supplied Python is needed.

The earlier open-model judge panels (V1 and V2), which asked models to choose
between economies, are archived at the `archive/pre-cleanup-2026-12-16` tag.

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
.venv/bin/python -m pytest -q engine/tests/test_local_pilot.py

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
.agentworld/runs/folding-v2`. Keep all generated files under `.agentworld/` (ignored by Git).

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
[Factory V2 handoff](plans/factory_v2.md).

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
