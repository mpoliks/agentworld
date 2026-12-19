# M2 — The Temporality of Solidarity under Model Decisions

**Proposed preregistration behind M1 · scripted CPU checks only · no LLM decisions**

For the subsequent CPU-only [three-ballot disclosure extension](m2_disclosure.md), see its separate settlement checks. The commands below apply only to the original first-ballot design. Both remain on hold.

[Marek’s question](https://github.com/mpoliks/agentworld/commit/b335e6bd4509016a01db8472ab398adcd60185e4#commitcomment-215818750)
asks whether buyers given the C7 economic facts independently vote as the
analytical benchmark predicts. This draft replicates the **first ballot**.
It cannot establish renewals, learning, bargaining or motives. M1 has first
inference priority. This document neither requests nor authorizes a launch.

## What each buyer sees

Reconstruct the original 192 [C7](cycle7_protocol.md) networks, seeds
112001–112192. At time zero each of eight buyers sees their own supplier,
the six supplier loads, two slots per supplier, uniform rationing, an order
worth 108, one uniformly allocated rescue among denied orders, and the
lease terms. Five votes bind all eight. Each owes 4.50 per period if funded,
22.50 over five periods. C7 fixes affordability for everyone and has no
cash balance or wealth feedback. Mobility uniformly permutes positions
before each subsequent period with the stated probability. No reshuffle
precedes the first vote. All material conditions stay matched across rates.

[Exact prompts](../../scripts/astra/m2/ballot.mjs) ask for an independent
yes/no vote. Each call starts fresh. No peer votes, previous cases, forecast,
decision criterion, preferred outcome, threshold or C7 totals. Only payload
may cross the model boundary. The five-vote procedure is public. The
individual decision rule is withheld. Option order alternates across buyers
and stays fixed within buyer. Private ballots are aggregated afterwards.
These synthetic groups have no opportunity to deliberate.

## Predictions withheld from the model

For supplier load m let q=max(0,1−2/m) and D be the sum of q across
positions. In congested markets the rescue probability in period t,
starting at zero, is (1−p)^t q/D + [1−(1−p)^t]/8. With D=0 it is zero.
The C7 benchmark votes yes when mean rescue probability times 108 covers
4.50. It assumes equal period weights, risk neutrality and sincere voting.
For secure buyers in congested markets the five-period crossing is
20.4324%. The [scripted check](../../outputs/astra/m2/fixtures/benchmark.json)
reconstructs the following totals. Blank model columns are intentionally
omitted until a reviewed run exists.

| Lease | Reset probability | Funded / 192 | Secure yes / 613 in congested markets |
|---|---:|---:|---:|
| Five | 0% | 23 | 0 |
| Five | 20% | 23 | 0 |
| Five | 21% | 144 | 613 |
| Five | 25% | 144 | 613 |
| One | 0% | 23 | 0 |
| One | 25% | 23 | 0 |

## Proposed comparisons

1. Funding at 25% minus 0% over five periods, paired within all 192 networks.
   Benchmark +121/192. Include the 48 uncongested networks.
2. Secure yes share at 21% minus 20% over five periods, averaged equally
   over the 143 congested networks containing a secure position. Benchmark
   +1. One congested network contains only exposed buyers.
3. Negative control on the same 143 networks, one period at 25% minus 0%.
   Benchmark zero. Reassignment after expiry cannot help in this ballot.

Report levels, paired changes, vote agreement, validity by cell, and all
unresolved ballots. Require ≥98% valid in every cell for interpretation.
Five definite yes votes settle passage. If even all missing votes cannot
produce five, passage fails. Otherwise bound the result both ways.
[Comparator](../../scripts/astra/m2/compare.mjs) takes one {id,raw} receipt
per case, with null for missing. It rejects duplicate or absent records.
Subtract opposing endpoints and report paired network standard errors
with approximate Bonferroni intervals (2.43 SE each side for three contrasts).
These describe network variation under independent sampling assumptions.
Zero empirical variance does not imply certainty about future decodings.

Propose positive lower limits for both directional effects and a control
interval wholly within ±0.10 for timing specificity. Upper limits ≤0
contradict a positive direction. Otherwise report unresolved or failed
control as applicable. Report distances from the scripted magnitudes even
if signs agree. A broad increase without a local jump is consistent with
gradual sensitivity. Two adjacent rates cannot identify an exact model
threshold. Yes votes in uncongested markets test unconditional support.
An open instruction permits preferences other than own earnings.

## CPU reproduction and operator boundary

From the repository root with Node 18.20.8 or compatible, run

```bash
node scripts/astra/m2/check.mjs | diff - outputs/astra/m2/fixtures/benchmark.json
node scripts/astra/m2/check.mjs --plan | wc -l
# Optional local check against the archived C7 inputs
node scripts/astra/m2/check.mjs --verify .agentworld/astra/cycle7/held
```

The proposed study uses 192 × 8 × 6 = 9,216 requests, one per buyer per
condition, decoding seeds 20000000–20009215, shuffled with 140001.
The networks are reused, not fresh economic draws. Use the reviewed M1
Gemma 4 12B Q4_K_M pin, one slot, temperature .7, top-p .95, top-k 40,
reasoning disabled, 32 completion tokens. At an assumed 3 s/request allow
7.68 hours plus overhead. Rebudget after M1. No GPU reservation.

## Sensitivity and interpretation

The study is a fixed replication of C7's first ballot. The 9,216 planned
calls contain only 6,348 distinct user texts. Economies can present identical
loads to different people. Treat each network as one paired observation and
report results conditional on these cases and this model.

[Planning calculations](../../outputs/astra/m2/fixtures/power.json) assume
independent paired network differences, a known standard deviation and no
missing votes. For n=143 and SD .30, approximate power for a +10 percentage
point change is 94%, and for the short control falling entirely within ±10
points when the true effect is zero it is 88%. At SD .50 these fall to
48% and zero under the fixed-SE approximation. The latter interval is wider
than the equivalence region even when centered at zero. Approximately 345
eligible networks would be needed for 80% equivalence power in that scenario.
Variance is unknown. These are sensitivity scenarios, not a joint guarantee.
Keep the original sample fixed. Report unresolved controls and do not add
histories after viewing outcomes. The ten-point margin is a proposed
tolerance for a spurious response to irrelevant information, subject to
human review. Report exact estimates regardless of this convention.

## Presentation and operator stages

[Plan generator](../../scripts/astra/m2/plan.mjs) audits 3,072 within-buyer
and term groups. Rate changes leave all other prompt text fixed. The audit
checks for explicit advice and answer leakage. It cannot rule out framing
effects or memorized information. The uncongested markets, single-period
ballots and pilot repeat give three distinct negative controls.

- Smoke uses network 140100 and the five-period 25% case. Eight votes.
- Pilot uses networks 140101–140108, all arms and buyers. Each of the 384
  ballots gets four independent contexts. Repeat unchanged, reverse the
  yes/no order in both prompt and schema, and replace “reserve” with “extra
  slot” alongside the base prompt. Record within-ballot disagreement against
  base for each variant and compare to ordinary stochastic disagreement.
  Inspect validity, timing, tokens and vote counts. The eight networks are
  diagnostic only. Never select a preferred version from these votes.
- Study uses the unchanged C7 replication above. No pilot votes included.
  The operator exports anonymized votes, valid denominators, counts,
  paired estimates, timing and token summaries. Missing and malformed
  replies are unresolved. Keep the private archive for independent audit.

Smoke decoding seeds are 21000003 + 6i for buyer i=0…7. Pilot seeds are
21001000 + 48n + 6i + a + 10000j, zero-based network, buyer, arm and variant
indices in generator order (base, order, wording, repeat). All stages
are disjoint from M1. Require every smoke reply valid, and ≥98% in each
pilot arm by variant and each study arm. Do not interpret invalid runs.
Any protocol revision requires new review and unused seeds.

### Reproduction and clearance

Use the M1 environment and CUDA pin in [the runbook](m1_operator.md).
Only the human operator may launch, after M1, review and merge into main,
queue clearance, clean checkout and GPU checks. No cloud delegation.
The branch depends on the Astra C4/C5/C7 reconstruction modules and M1.
Review the dependency set before proposing integration into main.
Run these CPU checks first.

```bash
node scripts/astra/m2/plan.mjs audit
.venv/bin/python -m scripts.astra.m2.power
.venv/bin/python -m pytest -q scripts/astra/m2
```

[Adapter](../../scripts/astra/m2/operator.py) shares the one-slot M1 lock.
Schedule each stage individually in tmux agentworld-m2-gemma4-cuda-STAGE.
At 3 s/request allow 24 seconds, 76.8 minutes and 7.68 hours respectively
plus loading, verification and export. Replace assumptions with measured
rates. For the operator after approval, use the commands below once for
smoke. Change stage to pilot and then study only after separate clearance
and inspection of prior outputs, actual offload and validity.

```bash
stage=smoke
rev=$(git rev-parse HEAD)
.venv/bin/python -m scripts.astra.m2.operator launch "$stage" --reviewed-revision "$rev" --operator-approved-after-m1
.venv/bin/python -m scripts.astra.m2.operator export "$stage" --reviewed-revision "$rev"
```

Raw receipts and logs stay under .agentworld/m2/m2-gemma4-cuda-STAGE.
STOP in the batch directory halts work. Inspect partial files and failures
before continuation. Resume only unchanged commands after human clearance,
never replacing a saved response. Archive raw files with checksums.
Only reviewed exports under outputs/astra/m2/model belong in Git.
