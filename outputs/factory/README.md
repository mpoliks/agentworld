# Factory V2 results (committed summaries)

These are per-seed summaries of agent-market batches, exported from the GPU machine
with `scripts/swarm/factory_v2/export.py`. Raw round files stay on that machine and
are archived separately (test plan task H4).

| Batch | Seeds | Design | Findings |
| --- | --- | --- | --- |
| `stage1-gemma4` | 1–3 | storage × interface × funding, 8 arms | [stage 1](../../docs/plans/factory_v2_stage1.md) |
| `stage2-gemma4` | 101–108 | 7 rule arms including a placebo, horizon 51 | [stage 2](../../docs/plans/factory_v2_stage2.md) |
| `stage3-gemma4` | 201–232 | confirmatory: control, control-rerun, placebo, combination | [stage 3](../../docs/plans/factory_v2_stage3_results.md) |
| `stage4-gemma4` | 301–308 | exploratory: eating control, rerun, idle restores 1 | [stage 4](../../docs/plans/factory_v2_stage4_results.md) |
| `stage5-gemma4` | 309–316 | exploratory: the stage-4 payoff, with and without the comparison stated | [stage 5](../../docs/plans/factory_v2_stage5_results.md) |
| `stage3-granite42` | 401–432 | F5: the stage-3 design on Granite 4.2 8B | [F5](../../docs/plans/factory_v2_f5_results.md) |
| `stage3-qwen4-pilot` | 435–438 | exploratory: control arm only, is Qwen4 usable | [model checks](../../docs/plans/factory_v2_model_checks.md) |

Each batch holds `plan.json`, `index.json` (SHA-256 of every file) and, for each seed,
`summary.json` (metrics by arm and window) and `manifest.json` (pinned source, prompt
and schema hashes).

```bash
.venv/bin/python -m scripts.swarm.factory_v2.analyze2                      # stage 2 vs control
.venv/bin/python -m scripts.swarm.factory_v2.analyze3                      # stage 3 registered test
.venv/bin/python -m scripts.swarm.factory_v2.analyze2 --batch stage3-gemma4
.venv/bin/python -m scripts.swarm.factory_v2.analyze4 --batch stage4-gemma4
.venv/bin/python -m scripts.swarm.factory_v2.analyze2 --batch stage4-gemma4 \
    --control eat-fullrest
.venv/bin/python -m scripts.swarm.factory_v2.analyze5                      # stage 5 readout
.venv/bin/python -m scripts.swarm.factory_v2.analyze3 --batch stage3-granite42
.venv/bin/python -m scripts.swarm.factory_v2.engagement stage3-gemma4 stage3-granite42
.venv/bin/python -m scripts.swarm.factory_v2.pilot --read stage3-qwen4-pilot
.venv/bin/python -m scripts.swarm.factory_v2.analyze2 --batch stage1-gemma4 \
    --control cap6-legacy-closed --window late
```

Stage 1 windows are `taper`, `early` (turns 12–21) and `late` (22–31). Stage 2
windows are `taper`, `t12-21`, `t22-31`, `t32-41`, `t42-51` and `post` (12–51).
Never edit these files. A new batch gets a new name.
