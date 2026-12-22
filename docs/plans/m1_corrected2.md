# M1 corrected, second attempt

**Registered 2026-12-22, by the commit that merges this file to `main`.** Marek approved the merge and
launch without the planner's review. Everything in [M1 corrected](m1_corrected.md) applies, including
the decision rule, except what is listed here.

## Why a second attempt

The [first attempt](https://github.com/mpoliks/agentworld/pull/11#issuecomment-7967807902) stopped at
its comprehension gate. All 96 answers named plant A as the maker, but only 86 margins were right. All
ten errors were in the narrative seller cells, and all were 0 or −1. The question said "with no outage
and no sale", which can be read as no kits sold. That reading is a guess. No decisions were asked.

## What changes

1. **The seller question.** It now reads "if the owner keeps plant A and there is no outage, how much
   does the owner earn on each of those five orders, after the owner's own costs?" The buyer question,
   which had no errors, stays the same.
2. **A gate for each format.** A format passes if plant A is named on 48/48 and margins are right on at
   least 7/8 in each of its six cells. The thresholds are the same as before.
   - If primitives fails, the sequence stops.
   - If only narrative fails, primitives goes on alone and narrative is dropped before any decision.
     The results must say so.
3. **Fresh blocks** and response seeds, checked against M1, M1B and the first attempt.

**The decision and arithmetic prompts do not change.** They never contained the seller question.

The second change was made after seeing primitives pass 48/48 and narrative fail. It cannot affect the
decision rule, which has always used only primitives with the profit instruction. It does mean the
narrative results, which are descriptive, may be missing.

## Sequence

| Stage | Blocks | Calls, both formats | Calls, primitives only | Gate |
|---|---|---:|---:|---|
| comprehension | 177001–177008 | 96 | – | above |
| smoke | 177000 | 4 | 4 | all valid |
| pilot | 177101–177104 | 192 | 96 | ≥98% valid, feasibility only |
| study | 178001–178096 | 4608 | 2304 | ≥98% valid, or withhold inference |

At the 1.4 s a request measured in the first attempt, that is about two hours, or one with primitives
alone. The stages run in order without a pause, because every gate is computed by the runner.
A failed gate stops the sequence. Failed blocks are never reused.

```bash
.venv/bin/python -m pytest -q scripts/astra/m1_corrected2
.venv/bin/python -m scripts.astra.m1_corrected2.operator audit
.venv/bin/python -m scripts.astra.m1_corrected2.operator launch "$stage" --reviewed-revision "${rev:?}" --operator-approved
.venv/bin/python -m scripts.astra.m1_corrected2.operator export "$stage" --out "outputs/astra/m1corrected2-gemma4-cuda-$stage"
```

Node must be on the path. Nothing else may use the GPU.
