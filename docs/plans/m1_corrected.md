# M1 corrected calculation repeat · Tensorbook operator request

[Marek’s diagnosis](https://github.com/mpoliks/agentworld/pull/9#issuecomment-7966559976)
concerns who makes the kits and receives which payments. Hold M1B. Test whether
Gemma's decisions track margins with explicit roles. Keep the original result
intact. No pooling with earlier draws, Factory, other hardware or other models.
Fresh blocks and several wording changes preclude attributing a difference to
one sentence. This is a prospective repeat after seeing the original results.

## Intervention and outcomes

Use [M1](m1_margin_swap.md) unchanged except as specified here. One period,
eight external orders, fixed production possibilities, 30% outage, service fee
6, prices 2/3/5. Use only primitives and narrative. The former uses the exact
new facts and option lines from 96755fb scripts/astra/m1b/wording.py.
For narrative we adapt the same sentences to a paragraph with M1 option names
and codes. No earnings tables, worksheets or feedback. Retain the M1 system
instructions (profit and management), option order, schemas and sampling.
Each full block has 48 independent calls in shuffled order. Buyer choice,
seller consent and each role's separate expected earnings calculation use
fresh contexts. The checks cannot supply answers to the decision calls.

Only study primitives/profit enter the original M1 decision rule. Pair within
block. Compare acquisition at 3 vs 2, consent at 3 vs 5, and joint agreement
at 3 vs any agreement at 2 or 5. All three simultaneous lower bounds must
exceed +0.20. Apply the original exact bounds (.05/12 per tail, adverse
missingness), reporting all outcomes, including inconclusive results. Report
individual choices, consent, arithmetic, regret and validity separately.
The 96 blocks repeat three fixed cases. They cannot establish bargaining,
endogenous demand or a population effect. Other conditions are descriptive.

## Comprehension before any decisions

For this and subsequent studies, predeclare a short check of the economic
roles and one relevant implication, expected answers, thresholds and fresh
seeds before inference. Repeat on any change of model, wording or task.
Archive failures. Never teach the answers, filter decision draws by success,
or recycle a failed preflight. Future protocols must specify their own checks.

Here use the operator's two questions in one separate request per format,
price and role per block. Who makes the five kits? What does your side earn
per order in normal operation without a sale or fee? Require plant_A on
96/96 and correct margins (seller k−1, buyer 8−k, absolute error < 1e-6)
on at least 7/8 in **each** of 12 cells. This proposed screening rule allows
one arithmetic slip per cell while requiring unambiguous producer identity.
It is a new operational criterion for review, not a population accuracy
estimate. Invalid answers fail both checks. Incomplete archives block progress.
No pilot or study on failure. No skipped stages, efficacy stops or retries
with consumed seeds. Revisions require a new protocol and unused blocks.

## Operator sequence

Marek only, after CPU review, merge and queue confirmation. Check the operator
ledger again for concurrent use. Reserve only the following fresh blocks.
The offline audit also excludes original M1 and M1B including 171001–171016,
173000–173016 and 174000–174016 and checks derived response seeds.

| stage | blocks | calls | rough time at 1.2 s/call plus startup | gate |
|---|---|---:|---:|---|
| comprehension | 175001–175008 | 96 | 2 min | above |
| smoke | 175000 | 4 | 5 s | all valid, primitives profit at 3 |
| pilot | 175101–175104 | 192 | 4 min | ≥98% valid, feasibility only |
| study | 176001–176096 | 4608 | 92 min | ≥98% valid or withhold inference |

Allow about 98 minutes plus startup. Update from measured pilot latency.
Use [M1 operator](m1_operator.md) environment, pinned Gemma 4 12B Q4_K_M,
llama.cpp b13304-2dbf557c4, one CUDA slot. Clean checkout at the exact
reviewed commit reachable from fetched origin/main. From repository root run

```bash
.venv/bin/python -m pytest -q scripts/astra/m1_corrected
.venv/bin/python -m scripts.astra.m1_corrected.operator audit
```

In tmux agentworld-m1corrected-gemma4-cuda-<stage>, set rev to the full
reviewed SHA after checking HEAD. Run one stage at a time, beginning with
comprehension. Review the export and post the gate and ETA before advancing.
Change stage manually to smoke, pilot and finally study only after passage.

```bash
stage=comprehension
batch=m1corrected-gemma4-cuda-$stage
.venv/bin/python -m scripts.astra.m1_corrected.operator launch "$stage" --reviewed-revision "${rev:?}" --operator-approved
.venv/bin/python -m scripts.astra.m1_corrected.operator export "$stage" --out "outputs/astra/$batch"
```

Keep .agentworld/m1_corrected/<batch> private and backed up. Create STOP
there to halt between calls. Resume only on verified clean interruption
between requests with identical inputs and no STOP, partial or inflight
marker. Any ambiguous request, invalid smoke, changed template or receipt
requires operator review. Never delete receipts to force a rerun. Publish
only summary.json and comprehension.csv or pairs.csv after inspection.
