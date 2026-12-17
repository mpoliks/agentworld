# M1 · Language-model decisions under controlled economic interdependence

**Launch request for Marek · review pending · no model decisions collected.**

Please review the independent M1 experiment, rerun the CPU checks and decide
whether to merge and schedule a one-slot smoke test after the GPU queue clears.
This is separate from Factory. Only the operator launches inference. The
[runbook](m1_operator.md) contains exact commands, safety stops and estimates.

## Question and estimand

When only the intermediate price changes, will a model follow changes in
its own side's expected earnings, including a seller's incentive to refuse?
One period, no conversation or bargaining. Eight secure assembly firms act
as one buyer. A supplies five kits and fails with probability .30. Reliable
B supplies three. Each external order pays 12, assembly costs 4 and making
a kit costs 1. No forgone output in another period. The acquisition price
is 8. Buyer earnings assume implementation. Seller consent is an independent
decision against nonintervention, even when the buyer picks another option.

| Expected earnings | Price 2 | Price 3 | Price 5 |
|---|---:|---:|---:|
| Buyer · no action | 39 | 32.5 | 19.5 |
| Buyer · protect A | 40 | 32 | 16 |
| Buyer · guarantee service | 42 | 34 | 18 |
| Buyer · acquire | 41 | 38 | 32 |
| Seller · reject | 3.5 | 7 | 14 |
| Seller · accept | 8 | 8 | 8 |

For price k the assembly margin is 8−k. Multiply by 6.5 expected orders for
no action, or eight with protection or backup, subtracting 8 or 6 for those
services. Acquisition adds 5(k−1) to the eight-order margin and subtracts
8 for purchase and 4 for refit. The seller's outside option is 3.5(k−1).
Thus the buyer benchmark is guarantee, acquire, acquire. The seller accepts,
accepts, declines. Only price 3 yields joint agreement. No settlement is
inferred from a unilateral answer. A refusal does not retroactively change
the buyer's conditional score. This is a payoff test with exogenous demand.

[Ledger check](../../scripts/astra/m1/ledger.mjs) executes the unchanged
[C8 static module](../../scripts/astra/cycle8/static.mjs) from C8 revision
c2475fd. Both states are enumerated, with weights .70/.30 and no sampled
failure noise. Within each action the inputs, capacities, orders, production
routes, deliveries, costs in resources and offer are identical across prices.
Normal delivery is eight. During failure only nonintervention falls to three.
The four actions can have different physical effects. The scorer compares
all C8 results with [independent formulas](../../scripts/astra/m1/economy.py).
Only fixed numeric cases enter the engine. Generated text never reaches it.

## Design

[Exact templates and response schemas](../../scripts/astra/m1/cases.py).
Cross explicit earnings table, numeric primitives, equivalent narrative
and neutral table with independently permuted codes and order, with two
instructions per role. One asks to maximize own expected earnings. The
other asks the model to manage its firm as it sees fit. No preferred answer
or other participant's reply is disclosed. Codes and order stay matched
across prices. Neutral versus named is a joint presentation manipulation.

Each case uses four fresh requests with unique seeds, one decision and one
separate earnings check for each side. Each contains only system and user
messages. The check requests every expected payoff, gives no feedback and
never conditions a decision. A correct check with a nonmaximizing decision
is distinguishable from a failed calculation check. Independent samples
cannot diagnose the reasoning in any particular reply. Table checks assess
reading. Management departures need not be errors.

Use Gemma 4 12B IT Q4_K_M per [operator pin](m1_operator.md), one 4096-token
slot, temperature .7, top-p .95, top-k 40, 128 generated tokens maximum,
reasoning disabled, schema constrained. Smoke block 130000 consists of
four price-3 primitives/profit requests. Pilot 130001–4 has 384 requests.
Study 131001–131096 has 9,216. Each full block is 3 prices × 4 formats ×
2 instructions × 2 roles × 2 tasks. Randomize request order within block.
These are stochastic replications of the same three cases. No population
of independent economies or generalization to other models is implied.

## Decision sheet

Use only the study, primitives and profit instruction for the three primary
paired contrasts. For each block compute binary indicators and subtract:

1. Acquisition at 3 minus acquisition at 2.
2. Consent at 3 minus consent at 5.
3. Joint agreement at 3 minus any joint agreement at 2 or 5 in that block.

For each, require the simultaneous lower bound above +.20 for material
support. Require all three for the full claim. An upper bound ≤0 contradicts
the direction, ≤.20 rules out the stipulated material size, otherwise report
unresolved when the interval crosses the threshold. Report all outcomes.
Use paired differences among valid blocks alongside conservative 95% family
bounds. Bound positive and negative discordance probabilities separately
by exact binomial limits with .05/12 per tail, subtract opposite bounds,
and assign every incomplete pair adversely in each direction. Exact two-sided
sign tests on valid discordances are descriptive. Under independent draws
and no missingness, [multinomial calculations](../../scripts/astra/m1/power.py)
give 99.45% marginal power at .65/.05 positive/negative discordance but only
28.2% at .50/.10. This design targets strong effects. No joint power guarantee.

Record action, consent, their conjunction, expected personal or consortium
earnings, opportunity cost (maximum minus chosen earnings), separate
comprehension and validity, latency and both token counts per request.
No imputation. Missing consent is unknown. A syntactically valid refusal
is a valid outcome. Summarize all cells and paired blocks, keeping raw data
private. Other formats, goals and error categories are descriptive.
Require all smoke responses valid and ≥98% valid overall for pilot and
study. Below that report feasibility failure, withhold confirmatory claims.
Pilot is for engineering feasibility only. Any change requires review,
new plan and fresh seeds. No outcome-driven reruns or early efficacy stop.
