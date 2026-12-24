# M1B · Does a calculation worksheet change economic choices?

**Draft for review. No launch request.** [Marek’s request](https://github.com/mpoliks/agentworld/pull/4#issuecomment-7955578843)
follows [the completed M1 study](https://github.com/mpoliks/agentworld/blob/e6b2b3e/docs/plans/m1_results.md).
M1B controls are scripted simulations — no new LLM decisions.
Keep AT1, M2, M3 and Runpod on hold. M1 and Factory remain separate.

[Revision following Marek’s review](https://github.com/mpoliks/agentworld/pull/9#issuecomment-7959190589).
The proposed primary test now uses a structured calculation. The original
worksheet stays as a diagnostic even if its arithmetic fails. No pilot
has been run. Both the added arm and thresholds are open for review.

## Review of M1 · recorded model decisions

Study export e6b2b3e, run a4ef8b1, Gemma 4 12B Q4_K_M on Tensorbook.
All 2,304 paired rows and 9,216 valid request statuses accounted for.
I reproduced the 12 profit rows, earnings, regrets and the registered
discordance counts 0/0, 24/25 and 12/44. The note reports the correct
decisions. Acquisition rules out the target, consent is unresolved and
the joint result contradicts the registered direction. Preserve all three.

Marek incorporated both wording suggestions below and recorded the operator
environment in [b16921b](https://github.com/mpoliks/agentworld/commit/b16921b).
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
| Basic worksheet | Normal net, outage net and expected earnings per option | Bare numerical estimates |
| Structured worksheet | Normal net, outage net, .70 × normal net, .30 × outage net, sum of the two products | Explicit intermediate calculations |
| Basic shown / masked | Own three estimates or X in each position | Diagnostic effect of seeing basic results |
| Structured shown / masked | Own first, second and fifth entries or X in each position | Primary effect of seeing structured results |
| Table | Shuffled correct expected earnings from the ledger | Reading and selection control |

Generate both worksheets independently for every role, price, block and
applicable fee. Use the same factual inputs, code order, output cap and
instruction to calculate for one's own side without choosing. Ask for
numeric JSON arrays only. For example, with four units of guarantee fee
at price 2, the structured guarantee key is [44, 44, 30.8, 13.2, 44].
Neither the key nor any correction is shown. The extra fields supply a
decomposition and a larger output task together. They cannot isolate the
effect of additional tokens alone.

Fork each worksheet into fresh visible and masked decisions. Both visible
formats present only the respondent's three state and expectation entries
in the same layout. Never recompute the final estimate from the components.
Both masked prompts are identical within a cell, with separate sampling
seeds. They are a negative control for accidental information leakage.
No cross-price carryover, decision feedback, worksheet label or peer output.
Capture duplicate keys, missing or extra fields, booleans, nonfinite values
and magnitudes above one million as invalid. On failure present X in both
branches, record the failure and never resample. Parse choices separately.

Keep incorrect numbers. Score exact expected earnings for all options,
the state columns, the products, internal consistency and all-fields accuracy
separately. Report consistency of choices with displayed estimates, crediting
ties. Never condition the primary analysis on worksheet correctness.
Compare formats on arithmetic accuracy and on the difference between
their shown-minus-masked effects descriptively. A structured advantage
over direct alone cannot establish superiority over the basic worksheet.
Record token counts and latency. Calibrate neutral padding on the actual
tokenizer before launch and report residual length differences.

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

Proposed primary family at g=4 on fresh blocks. Here shown and masked
refer exclusively to the structured worksheet:

1. C structured shown minus C direct, material gain above .10.
2. C structured shown minus C structured masked, material gain above .10.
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

## Prospective pilot gate

Proposed seeds 171001–171008. Run the entire pilot once. Do not select
an arm, remove difficult prices, extend the pilot or replace seeds based
on results. Keep all outcomes even if the gate fails.

1. Require the complete manifest, including explicit missing receipts.
   Apply the existing 98% validity floor to each role and request type.
   With 24 or 48 pilot observations per group, even one invalid response
   fails that group. Do not interpret invalidity as arithmetic failure
   alone. Report the two counts separately.
2. A worksheet earns one accuracy success only if **every option's final
   expected earnings** equals the ledger exactly. Compare decimal values,
   so trailing zeros do not matter. Invalid or missing sheets score zero.
   Require at least **18 of 24** structured successes in each of buyer
   fee 6, buyer fee 4 and seller. Require **at least 4 of 8 at each price**
   in each group. Count the seller once. This asks for a clear majority
   of usable estimates and prevents a failed price being hidden by the
   others. Report identical diagnostics on the basic arm without using it
   to rescue or veto the preselected structured test.
3. Failure stops escalation. Publish the failed cells, errors and choice
   patterns as feasibility evidence. A failed gate does not establish a
   model's general inability to calculate. A pass permits a power and
   protocol review only. Never pool pilot blocks with a future study.

The gate is deliberately demanding. With perfect validity and independent
sheets of identical accuracy, exact binomial enumeration gives all-group
pass probabilities of 21.9%, 52.6% and 97.6% at 75%, 80% and 90% accuracy.
Shared prompts may correlate errors. These are sensitivity examples, not
estimated model performance. Review the risk of stopping before freezing.

## Cost and replication

Six anchors plus nine role/price/fee cells with eight calls each give
78 requests per block. The eight-block pilot costs 624 requests. The
illustrative 172001–172096 study would cost 7,488. No seeds reserved.
At M1's historical 1.2 seconds per call that is about 150 minutes for
96 blocks before worksheet overhead. Measure on the operator machine.
Gemma on Tensorbook first if approved. Qwen4 35B-A3B is a candidate for
a later independent model replication. Its [Factory pilot](https://github.com/mpoliks/agentworld/pull/10)
does not establish arithmetic competence. Require separate model and
template pins, fresh seeds, the same semantic tasks and gates, its own
pilot, power review and clearance. Report separately. Any later Runpod
comparison requires explicit hardware approval and its own reporting.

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
.venv/bin/python -m scripts.astra.m1b.worksheets
.venv/bin/python -m pytest -q scripts/astra/m1b/test_worksheets.py
```

[Export diagnostic](../../scripts/astra/m1b/review.py) prints exact
discrepancies. It is not a replacement for the strict M1 verifier.
[Scripted checks](../../scripts/astra/m1b/controls.py) cover the ledger,
all 48 order pairs, state payoffs, worksheet visibility, null and oracle
scores, missing bounds and proposed response seed uniqueness. [Pilot checks](../../scripts/astra/m1b/worksheets.py)
parse raw sheets and require one status per unique scheduled request.
Before a pilot require duplicate receipt guards, final schema tests, prompt hashes,
full seed collision checks, token audit, interruption recovery and synthetic
end-to-end scoring. No operator implementation or allocation is requested.
