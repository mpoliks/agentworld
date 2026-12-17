# Cycle 6 · The political economy of collective resilience

17 December 2026 · [Design](cycle6_design.md) · [Decision sheet](cycle6_protocol.md) · [Code](../../scripts/astra/cycle6) · [Data summaries](../../outputs/astra/cycle6)

## Audit before design

Using a new checkpoint directory, reran the original Cycle 5C continuation
from each archived pre-continuation state. Both arms matched all archived
numerical results exactly. A separate ledger calculation on the fixed arm
at 180 gives 46/64 economies ahead, 18 monitoring without purchasing, 31
ahead with a strict majority worse off, eight ahead with four worse off,
one with all eight ahead. Of 343 hurt, 144 belong to the idle group.
Deduct 20 × 40 × .02 / 8 = 2 per person over 100 drills. Harm drops from
343/512 (66.99%) to 199/512 (38.87%). This removes incremental monitoring
only, holding decisions fixed. The 31 majority conflicts survive that
correction (audit.csv). The overall original headline was highly sensitive
to counting a .02 per-drill charge as a loss.

## Prospective internal evidence

Audit b0eba8d, pilot 2b66b1d, branch freeze d349c8e pushed before generation.
No shared protocol merge or external review. Excluded 106001 and 106010–25.
All 192 histories 107001–107192 completed. Each contributes one matched
contrast across eight people and twenty 500-day windows. No independence
assumed across windows, treatments or people. Three two-sided paired t
intervals with 191 degrees of freedom and Bonferroni family adjustment.

| Prespecified contrast | Estimate | Adjusted interval | Prediction |
|---|---:|---:|---|
| Informed minus anonymous equal-levy support | −63.67 pp | −67.87 to −59.47 | Supported conditional on prior |
| Open pledges minus compulsory equal | −4.51 | −7.42 to −1.59 | Contradicted |
| Mutual enrollment minus screened equal | +2.11 | +0.68 to +3.54 | Supported for these packages |

Material estimates are units per person per 500 modeled days. In sixteen
pilots voluntary pledges led by 4.18. We retained the contrary held-out
result. All further contrasts are exploratory, including cost decompositions.
The primary comparison uses a different model from Cycle 5C. Its estimates
must not be spliced onto the earlier loss series.

## Where support breaks

A common advisory vote before disclosure had 100% approval. Disclosure of
position reduced this to 36.33%. After five disruptions it was 35.48% and
after 100 it was 33.98%. Just 0.85% switched between disclosure and the
first renewal. The big change comes from information and the assumed prior.
At the default forecast everyone expects 50.625 in gross benefit against
22.5 in dues. Lower the anonymous congestion prior from .75 to .25 and
everyone initially rejects the same proposal. This deterministic unanimity
follows directly from symmetry and the threshold. Neither ballots nor
preferences are observations of humans.

Screened equal protection improved material welfare against no protection
in 146/192 economies. All 146 had actual excess claims. Of those, 119
rejected the initial informed majority proposal. Open pledges failed to
launch immediately in 32 of 146, eventually launched in all 146 and missed
at least one window in 145. In 143 histories an active voluntary scheme
lapsed, and in 139 it later returned. Mutual coverage was continuous in
all 146. In the 46 uncongested economies the screened scheme still incurs
processing costs. A fully compulsory purchase wastes the entire lease there.

When ordinary daily replenishment fell from .55 to .17, voluntary protection
never formed in 28 of 146 economies benefiting from equal provision. At .08
that count reached 32. The participation lottery and partial pledge are
stipulated. Removing random nonparticipation raised open pledge welfare by
11.91 [10.44, 13.37]. At price 90 open pledges beat the unscreened levy by
3.29 [1.91, 4.67]. At 180 they beat it in 52 histories, and the screened
levy in just six. Full participation with full willingness pledged gave a
mean gain of 36.38. These results rule out a general necessity for coercion.

## Who pays and who benefits

| Rule | Gain over none | Median welfare | Worst welfare | Funded windows % |
|---|---:|---:|---:|---:|
| None | 0 | 4701.40 | 4562.27 | 0 |
| Open voluntary | 24.23 | 4711.47 | 4624.15 | 50.94 |
| Majority | 4.43 | 4707.50 | 4569.61 | 9.90 |
| Six of eight | 4.07 | 4706.83 | 4568.84 | 9.11 |
| Unanimity | −0.26 | 4701.15 | 4562.08 | 0.2 |
| Equal compulsory | 28.73 | 4701.79 | 4670.20 | 94.87 |
| Equal screened | 34.02 | 4707.08 | 4675.49 | 70.91 |
| Liquid resources | 30.89 | 4705.33 | 4675.79 | 100 |
| Anticipated benefits | 27.40 | 4709.32 | 4644.40 | 92.9 |
| Risk adjusted | 27.60 | 4709.52 | 4645.98 | 93.2 |
| Mutual | 36.13 | 4719.13 | 4657.53 | 76.04 |
| Private purchase with spillovers | 19.72 | 4701.18 | 4594.69 | 41.12 |
| Exclusive private sensitivity | 4.60 | 4707.95 | 4575.22 | 73.2 |
| Amendable majority | 29.64 | 4713.69 | 4641.14 | 62.47 |

Median and minimum are calculated within a history on lifetime per-window
averages and then averaged over histories. Gains are mean differences.
The highest mean here need not protect the worst-off best. Under equal
compulsion, the 978 structurally safe people lost 22.08 on average while
558 exposed people gained 117.80. Even open pledges cost safe nonpayers .40
in processing. In 83 open-pledge economies a majority lost while the economy
gained. As in 5C a small common charge can dominate the sign count.

## Isolating the mechanism

- The entire positive mutual comparison comes from 32 histories with 197
  missed screened payments. Mutual led by 14.40 there. In the other 160,
  purchase schedules coincided and mutual trailed by .35. This split is
  selected after treatment. A separate screened credit counterfactual
  funded every congested period. Mutual then trailed by .347. With both
  processing tariffs zero the residual was +.00289 [ .00150, .00429 ].
  The tiny residual is measurable. Mutual enrollment excluded 456 denied
  claims across 37 histories but filled all 14,600 available rescue slots.
  Productive capacity matches, use rights and assignment can differ.
- In the open scheme noncontributors received .278 reserve assignments per
  economy per window. This measures spillovers. Motives are unobserved.
  Under mutual enrollment the safe never pay in the informed baseline.
  Risk selection is built into willingness. Among 143 voluntary histories
  funded in both halves, contribution HHI changed by +.0045 [−.0014, .0104].
  No clear progressive concentration. Exits of safe payers after a binding
  blind charter reflect collective renewal decisions, not strategic exit.
- Under scarce replenishment .08, 318 people across 66 economies under
  equal provision had zero deliveries throughout the final 25 disruptions.
  Reimbursing actual recovery spending into liquidity, while retaining the
  resource expense, reduced this count to 317 and increased mean welfare
  by 1.62 [.61, 2.62]. Unlimited credit increased it by 68.42 [54.32, 82.52].
  Once cash is zero, 88 × .08 = 7.04 cannot pay even the minimum recovery
  bill of 8. This absorbing constraint is mechanical. Entry into it varies
  historically. The unlimited-credit case ignores financing costs.
- Prepayment failure differs from insolvency. An additional supplier-credit
  ledger advances missed dues, suspends new leases while debt remains and
  collects from liquid cash at each review. The investment is expensed once,
  repayments are transfers. At .55 there were missed payments in 32 histories,
  suspensions in eight and closing debt in seven. At .08 all 66 defaulting
  histories suspended, none cleared arrears. Debt is external to household
  welfare. No endogenous interest rate or strategic creditor.
- The first 32 paths were extended to 100,000 days with eleven rules.
  Gains over none were 24.57 voluntary, 26.17 equal, 31.70 screened and
  35.84 mutual. These nested observations do not increase the sample.
  Skill convergence creates near ties, so tiny lifetime rank changes
  deserve less weight than delivery shortfalls. No claim of equilibrium.

## Operational specification

Each seed starts from the Cycle 5 pair removal arm, using the fixed contact
pair captured at turn 160 and its knowledge at 250. Keep the weaker route
for all emergency trade. Thereafter use a separate stylized market. Each
100-day block combines 88 identical work days analytically and one 12-day
commitment. All strongest links fail each time. Supplier capacity is two.
An indexed buyer order assigns ordinary fallback capacity. A second lottery
assigns one portable reserve among denied eligible buyers. No alternative
choice, queue, new supplier or rematching after a liquidity failure. The
identity of the at-risk group is fixed. Agency, survival objectives,
generations and recursive brokerage are absent.

Every five blocks a lease costs 180, same productive unit, duration and
initial budgets across policies. Different procurement success changes
actual spending. For supplier load L the denial probability is
`q=max(0,1−2/L)`. D is total excess claims. A assumes .75/8 probability
of rescue per disruption. B uses q/D or zero when D=0. At renewal average
q with the personal empirical denial frequency smoothed by five prior
observations at q, then divide by D. Denials are counted before rescue.
Value = five times that probability times (120 minus mobilization bill).
The forecast ignores future liquidity, practice gains and enrollment effects.
Willingness is capped by available cash after overhead. The same equal-dues
question is measured across dates. A is advisory except in blind treatments.
Actual votes use proposed dues, with no future outcomes or hidden draws.

Equal charges split eight ways. Simple, qualified and unanimous votes require
5, 6 or 8 approvals. Screened compulsion requires D>0. Resources use cash
shares, benefit uses forecast shares and risk uses square root of exposure.
Zero weights overall revert to equal. Amendable voting alternates equal and
benefit after failure, with exempt buyers assumed to consent. This consent
convention matters. Open pledgers offer half their willingness independently
with .8 participation, prorated on success. A mutual club requotes equal dues
after unaffordable or unwilling buyers exit until stable, with fresh entry
each review. The highest willing private buyer can finance the entire public
slot. The exclusive sensitivity restricts use and scales the valuation to
own denial risk. Pledges are simultaneous thresholds without bargaining.
No credit in the default. One unpaid mandatory share blocks the entire lease.

Cash starts at 210. Ordinary gross production is 9 plus replenishment per
day and subsistence is 9. Excess cash over 240 moves to locked savings at
the end of ordinary work. An affordable assignment costs 18−10K, produces
120 and adds .08(1−K) to skill. Otherwise skill decays by 2%. Emergency
subsistence consumes up to 96 in liquid funds. Welfare includes production
less actual mobilization, payments and overhead, before consumption.
Unmet consumption has no separate utility penalty. Income, locked assets,
liquidity and capability therefore diverge. Overhead may draw briefly on
the next ordinary income. Free administration removes both processing
charges. Default monitoring costs .10 and administration costs .10–.55
per person per review depending on rule, plus .10 for screening. The no
institution baseline pays zero. Tariffs are assumptions. See model.mjs
for exact coefficients and job.mjs for ablations.

## Reproduction and data guide

Run under Python 3.12 with SciPy and Node 18.20.8. The guard checks memory,
disk and timeout, one nice-12 worker, Node old heap 64 MiB. Place STOP in
the checkpoint directory to halt. Resume using identical code and plan.
The pilot used commit 2b66b1d. Use that revision for the original pilot.
The frozen implementation at d349c8e is used below. To redo the initial
audit first rebuild [5C](cycle5c_results.md) locally or use archived inputs.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
s=scripts/astra/cycle6
py=.venv/bin/python
d=$(mktemp -d .agentworld/c6.XXXXXX)
export C5C_ROOT=.agentworld/astra/cycle5c
e=scripts/astra/cycle5c/extended
$py $e/run.py "$d/replay" $e/fresh.json
$py $s/verify.py "$C5C_ROOT/long" "$d/replay" "$d/audit.csv"
node $s/check.mjs
$py $s/run.py "$d/preflight" $s/bench.json
$py $s/run.py "$d/held" $s/held.json
$py $s/run.py "$d/long" $s/long.json
$py $s/report.py "$d" "$d"
node --max-old-space-size=64 $s/arrears.mjs "$d/held" 192 "$d/arrears.csv"
node --max-old-space-size=64 $s/diagnostics.mjs "$d/held" 192 "$d/diagnostics.csv"
node $s/pack.mjs "$d/held" "$d/The-Second-Vote.html"
```

Measured final benchmark .303/.538 seconds and 67.81/77.38 MiB at 10k/100k
for one full menu. Summed worker times 43.68 seconds held and 10.45 long
(reduced menu), peaks 72.58/70.22 MiB, excluding inter-job pauses. These
are block simulations. No extrapolation to daily inference.

primary.csv uses adjusted intervals. paired.csv uses seed averages.
held.csv and long.csv contain rule means. Rates average across all windows
including inactive periods. HHI and selected risk are zero when unfunded.
Expected is forecast gross incremental benefit before dues. Approval uses
initial due quotes, even where no vote binds. Sufficient checks total
willingness, not actual pledges. Default is failed prepayment. Rebuilt is
return after a lapse. Poor counts end-of-block cash below 25. Persistent
counts people strictly below their economy median in both first and last
quarter. Net uses corresponding low, thin or fixed-skill baseline for
those families and otherwise the ordinary baseline. fixedNone itself is
displayed against ordinary none. See contrasts.csv for specific matched
ablations. incidence.csv separates zero and positive structural risk.
diagnostics.csv and arrears.csv are exploratory history summaries.
Raw individual accounts remain local. The offline apparatus embeds only
one recorded majority trajectory and summary estimates alongside a separate
live mode. Visitor-only ballots are a public demonstration convention.
