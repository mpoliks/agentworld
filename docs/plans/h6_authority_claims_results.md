# When does cheaper coordination add a financial layer?

**Scripted simulations — no LLM decisions.** [Original design a2f2f16 and exploratory scale amendment bd5a285](h6_authority_claims.md). Independent of the [two-world Transition proposal](https://github.com/mpoliks/agentworld/blob/0067c4e/docs/plans/transition.md#after-the-review-the-same-agents-twice). These are exact comparisons of supplied arrangements with illustrative costs. The primary joint prediction failed.

## Four producers

A producer can make its own decisions, negotiate each task, or give the buyer authority over ten tasks. Producers may retain output, share risk directly, or exchange their output for claims on a passive pool. Every producer has the same opportunities and preferences. We select the symmetric plan with the highest certainty equivalent (CE), the guaranteed amount worth the same as the uncertain payoff.

| Independent success | Both fees | Who decides | Sharing | Gross output | Net output | CE |
|---:|---:|---|---|---:|---:|---:|
| 60% | .20 | Buyer under delegation | None | .95 | .83 | .7414 |
| 60% | .06 | Fresh agreement | One neighbour | .95 | .86 | .8276 |
| 98% | .20 | Producer | None | .98 | .98 | .9399 |
| 98% | .06 | Producer | None | .98 | .98 | .9399 |

All four optima are strict. Lowering fees alone ends delegation and adds direct insurance. Raising capability alone ends delegation and leaves no claims. Changing both raises net output by .15 and CE by .1985, with no increase in claim depth. The interaction (joint change minus both single changes) is −.03 net, −.0862 CE, −1 layer and +1 for the binary delegation indicator because either change already removes authority.

At 60% independent success, reducing only the task negotiation fee ends delegation with no insurance. Reducing only the financial fee retains delegation and adds direct insurance. Risk sharing cuts consumption variance from .0475 to .02375 while costing .03 per task. The price of specifying work and the price of sharing risk are separately consequential.

The intermediary never strictly wins in the [2,601 baseline combinations](h6_claim_data/surface.csv). This is a grid, not a population frequency. At higher risk aversion (4), it wins in 715 cells. With capability .60 and both fees .06 it beats the best direct plan by .00564 CE while reducing net output from .83 to .82. At capability .98 the same fees select bilateral sharing. When all risks coincide, risk aversion vanishes or external specification never fails, the baseline variants select no financial contracts. See [paired corners](h6_claim_data/corners.csv) and [all variant counts](h6_claim_data/counts.csv).

## Why eight changes the result

Exploratory extension after the four-unit null result. Eight producers can share all risk by signing 28 bilateral agreements or joining a pool through eight agreements. Direct sharing with fewer partners is also available. At low fees, direct links suffice. At intermediate fees, the pool economizes on contracting. At high fees, producers accept greater exposure and fewer links.

![Risk-adjusted gain from the intermediary](h6_claim_data/pool.png)

At .60 independent success, fees .02 and risk aversion 2, the group negotiates production for .95 success. The best bilateral arrangement shares with two neighbours. Adding the pool lowers private variance from .01583 to .00594. Net material output falls from .91 to .90. CE rises by .00304. A flat agreement signed by all eight yields the same risk sharing, costs .01 less per member than the pool, and eliminates its advantage. This last result follows directly from granting the flat agreement the same reach and lower cost.

For the same full sharing at these prices, trace each participant's expected claims and output.

| Settlement | Gross promises | Assigned to other producers | Mean absolute change from own output before fees | Net output |
|---|---:|---:|---:|---:|
| All bilateral links | .83125 | .83125 | .083125 | .86 |
| Flat multilateral | .83125 | .83125 | .083125 | .91 |
| Pool | 1.90 | .83125 | .083125 | .90 |

The pool records output going in and claims coming back out. Its larger gross count says nothing by itself about extra production or who bears risk. In the linked four-unit endpoint plans (.60, .20) and (.98, .06), all three claim measures are zero. At (.60, .06), gross and external claims are .475 and absolute redistribution is .0475.

## Boundary and controls

For independent Bernoulli production at success s and risk aversion r, the pre-fee certainty equivalent for sharing across k units including oneself is B(k) = −(k/r) log(1−s+s exp(−r/k)). The pool must satisfy B(N) − f − .01 > B(k) − (k−1)f/2 for **every** k from 1 to N. At k=3 the fee cancels. For four producers at s=.95, r=2 the extra risk reduction over three sources is worth .00561, below administration cost. No price can bridge the gap. At eight the additional protection is worth .01304.

| Eligible producers | Strict pool advantage at s=.95, r=2, fixed .01 administration |
|---:|---|
| 2 or 4 | None |
| 8 | .00567 < f < .03203 |
| 16 | .00288 < f < .03868 |
| 32 | .00206 < f < .04182 |
| 64 | .00174 < f < .04335 |

[Bounds](h6_claim_data/bounds.csv) are conditional on success .95. The other production costs cancel when comparing settlement forms. All winning ranges lie within the region of task-by-task bargaining when p=.60 and costs are linked. The shared fee approaching zero restores direct full sharing. At p=.98 the pool never wins on the baseline scale grid. Charging per directed promise narrows the region. Doubling administration on each doubling above four, or making half the risk common, removes the strict baseline advantage across tested sizes and prices. Higher risk aversion can restore it. [Scale grid](h6_claim_data/scale.csv) and [scale corners](h6_claim_data/scale_corners.csv).

## Interpretation for Agentworld

The distinction between authority over work and control of settlement is measurable. Neither implies the other. The positive result depends on a cheap way to coordinate many signatures and diversifiable risk. A pool is one way of providing that service. The design offers only one additional layer. There is no resale, collateral, insolvency or spontaneous financial invention. Capability improves accuracy by assumption. No conclusion about real AI, durable dependence or the prevalence of lift follows.

For a future comparison hold physical production and beneficiaries fixed. Give direct settlement and the intermediary equal access to counterparties. Vary verification work separately from bargaining. Record both legs of each obligation and trace through to final recipients. Look for an independent reason the intermediary survives once the signing advantage is removed.

## Reproduce

Python 3.12 from this branch, with Matplotlib for the figure. No sampled histories or model seeds. Four-unit outcome probabilities are enumerated analytically for a representative producer using the same success law for each matched comparison. The tests independently settle all eight regular labelled networks under all 16 binary outcome vectors. They check conservation, each producer's moments, the closed form, ties and the fee boundary. Exact here means finite enumeration or analytic integration with floating point arithmetic.

```sh
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
python -m pytest -q scripts/astra/test_{authority_claims,repeat_exchange,lineage}.py
d=$(mktemp -d)
python -m scripts.astra.authority_claims "$d/data"
python -m scripts.astra.claims_scale "$d/data"
python -m scripts.astra.claims_boundary "$d/data"
for f in "$d"/data/*.csv; do
  cmp "$f" "docs/plans/h6_claim_data/${f##*/}" || exit 1
done
```
