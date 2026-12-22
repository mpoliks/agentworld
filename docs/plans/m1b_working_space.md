# M1B · Does a calculation worksheet change economic choices?

**Draft for review. No launch request.** [Marek’s request](https://github.com/mpoliks/agentworld/pull/4#issuecomment-7955578843)
follows [the completed M1 study](https://github.com/mpoliks/agentworld/blob/e6b2b3e/docs/plans/m1_results.md).
M1B controls are scripted simulations — no new LLM decisions.
Keep AT1, M2, M3 and Runpod on hold. M1 and Factory remain separate.

## Review of M1 · recorded model decisions

Study export e6b2b3e, run a4ef8b1, Gemma 4 12B Q4_K_M on Tensorbook.
All 2,304 paired rows and 9,216 valid request statuses accounted for.
I reproduced the 12 profit rows, earnings, regrets and the registered
discordance counts 0/0, 24/25 and 12/44. The note reports the correct
decisions. Acquisition rules out the target, consent is unresolved and
the joint result contradicts the registered direction. Preserve all three.

The strict summary check fails locally with SciPy 1.17.1. Recursive
comparison found only the consent lower bound and both joint endpoints
different by less than 2e−16. Record the operator environment and keep
this discrepancy visible. No tolerance, export or frozen rule changed.
The private archive and hardware identity were not independently verified.

Two wording recommendations for #8:

- The 17 and 56 tokens are **observed maxima**. The configured cap was 128.
  The response schema had no explicit work field. A failed all-options
  check cannot tell us whether any particular decision involved calculation.
- The −.248 price-blind reference assumes independent draws at the pooled
  consent rate. With equal rates and perfectly correlated answers the old
  statistic could instead be zero. In M1 acquisition was constant, so joint
  counts were 52, 39 and 40. The centered descriptive score below is
  (39 − (52 + 40)/2)/96 = −7/96. This post hoc diagnostic neither replaces
  the registered −32/96 nor demonstrates a reversed price preference.

## Prospective question

Do decisions improve when buyers and sellers can consult their **own**
numerical estimates? A model can fill in a worksheet incorrectly or ignore
a correct one. Measure those failures separately. This tests a structured
two-request procedure. No training, hidden reasoning trace, new calculator,
external correction, negotiation or endogenous orders.

Keep the [M1 physical ledger](m1_margin_swap.md), roles, expected-profit
instruction, kit prices 2, 3 and 5, offer 8, outage probability .30 and
independent seller decision. Only the guarantee fee g varies between
the original 6 and proposed 4. A price change does not change deliveries
within an action. A fee change affects only buyer earnings from guarantee.
The separate seller prompt is identical, so share each seller answer
across fee comparisons. Never count that answer twice as independent.

| Price | Inaction | Protect | Guarantee g=6 / g=4 | Acquire | Seller reject / accept |
|---|---:|---:|---:|---:|---:|
| 2 | 39 | 40 | 42 / 44 | 41 | 3.5 / 8 |
| 3 | 32.5 | 32 | 34 / 36 | 38 | 7 / 8 |
| 5 | 19.5 | 16 | 18 / 20 | 32 | 14 / 8 |

The fee widens the price-2 gap from 1 to 3 and shrinks the price-3 gap
from 4 to 2. Report both prices separately. The fee contrast tests the
response to cheaper backup. It cannot isolate gap size from the fee itself.
The benchmark remains guarantee/acquire/acquire and accept/accept/reject.

## Matched requests

Every block uses the same three prices. Draw a uniform buyer permutation
and a separate seller permutation using the M1 seed helper with namespace
M1B-order, block and role. Reuse each across prices, fees and all new
formats. Shuffle descriptions, worksheet keys, displayed lists and schema
enums together. Keep semantic codes unchanged. Record the realized order.
The fixed-order anchor is the sole exception.

| Request | Information supplied | Purpose |
|---|---|---|
| Anchor | Original fixed-order M1 primitives/profit decision, fee 6, fresh seed | Compare with randomized direct decisions |
| Direct | Shuffled primitives, immediate choice | One-shot comparator |
| Worksheet | Same facts, three numeric entries per action for normal, outage and expected earnings | Isolated calculation |
| Shown | Same facts plus that role's own uncorrected worksheet | Usable working space |
| Masked | Same worksheet layout with X for all entries | Control for reminders and format |
| Table | Shuffled correct expected earnings from the ledger | Reading and selection control |

The worksheet is generated once per block, role, price and applicable fee.
The two downstream calls start clean. Only shown sees the validated numbers.
No cross-price carryover, decision feedback or peer output. Keep incorrect
numbers. Reject duplicate keys, missing or extra fields, booleans, nonfinite
values and magnitudes above one million. On invalid worksheet present X
in both arms, retain the failure and never resample. Parse the final choice
separately. No numeric answer is needed in a decision. Score exact expected
earnings and both state columns separately. Record whether the choice
maximizes the displayed estimates, crediting ties. Do not select only
correct worksheets. Report masked versus direct and shown versus masked.
Numeric content can change prompt length. Calibrate neutral padding on the
actual tokenizer before launch and record any residual length differences.

Keep the same pinned Gemma build and weights, single CUDA slot, 4096 context,
temperature .7, top-p .95, top-k 40, cache off and thinking off. Allow 256
output tokens for the numerical worksheet and 128 for choices. Distinct
response seeds use M1 code("M1B-response", block, price, role, fee, task),
seller fee index 6. Randomize all worksheet requests first, then all choice
requests with separate order seeds. No cache or conversation crosses calls.

## Outcomes and falsification

Within one block and arm let A denote acquisition, S seller acceptance
and J their conjunction. Each is zero or one at each price. Use

    B = A3 − A2
    Scontrast = S3 − S5
    C = J3 − (J2 + J5)/2

Equal marginal joint probabilities imply E[C]=0 by linearity, even when
answers across prices are correlated. A last-position rule with matched
order scores zero. The earnings benchmark scores one. C can obscure a
failure on one side, so always publish individual rates and both side
contrasts. Joint agreement is a conjunction of independent decisions.

Proposed primary family at g=4 on fresh blocks:

1. C shown minus C direct, material gain above .10.
2. C shown minus C masked, material gain above .10.
3. B shown, Scontrast shown and C shown, each above .20.

Require all five for the full claim. The first two test incremental benefit.
The final three test the economic pattern. Report a pattern without benefit
if the direct arm already performs well. A printed table success alone
cannot support the worksheet claim. Report the original fee separately,
position effects, arithmetic accuracy, opportunity losses and compute cost.
A lower regret for one side can coexist with higher regret for the other.

Use one paired estimate per block. Blocks repeat a fixed task, not a
population of independent economies. Require 98% valid in every role and
request type, including worksheets. Below that report feasibility failure.
Missing decisions are unknown. Enumerate legal completions per block and
retain minimum and maximum contrasts, respecting shared seller responses.
Report complete cases alongside conservative bounds. For five endpoints
use two-sided 99% paired t intervals across blocks on the lower and upper
series, taking the outer endpoints for approximate simultaneous 95%
coverage. If either series has fewer than ten observations outside its modal
value, also take the outer envelope with the Hoeffding interval for each
mean, half-width (range width) × sqrt(log(200)/(2N)). Use width 2 for
absolute contrasts and 4 for differences. This avoids zero-width intervals
from constant samples. Validate coverage in simulation before freeze.
Require a lower endpoint above the target. An upper endpoint at or below
target rules out material support, below zero signals harm. Otherwise
unresolved. No interim scoring or extension based on favorable results.

## Cost and gates

Six anchor calls plus nine role/price/fee cells times five requests gives
51 per block. Proposed feasibility seeds 171001–171008 cost 408 calls.
Illustrative 172001–172096 would cost 4,896 calls. No seeds reserved.
At M1's historical 1.2 seconds per call that is about 98 minutes for
96 blocks before worksheet overhead. Measure on the operator machine.
The 96-block example is not a power justification. Before confirmation,
use separate pilot dispersion and simulated paired outcomes including
ceiling, missing and null cases to size for 80% joint power at proposed
true gains .25 and absolute contrasts .45. Freeze N, fallback intervals,
fresh manifest, model, prompts, versions, token budgets and stopping rules
for review. If infeasible, retain exploratory status.

From the review branch with the PR 8 commit available locally

```bash
.venv/bin/python -m scripts.astra.m1b.review
.venv/bin/python -m scripts.astra.m1b.controls
```

[Export diagnostic](../../scripts/astra/m1b/review.py) prints exact
discrepancies. It is not a replacement for the strict M1 verifier.
[Scripted checks](../../scripts/astra/m1b/controls.py) cover the ledger,
all 48 order pairs, state payoffs, worksheet visibility, null and oracle
scores, missing bounds and proposed response seed uniqueness. Before a
pilot require strict raw parser and schema tests, serialized prompt hashes,
full seed collision checks, token audit, interruption recovery and synthetic
end-to-end scoring. No operator implementation or allocation is requested.
