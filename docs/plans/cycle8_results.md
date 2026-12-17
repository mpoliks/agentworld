**Scripted simulations — no LLM decisions**

# Cycle 8 · The material interdependence of autonomy

[Static predictions](cycle8_design.md) · [History](cycle8_history.md) ·
[Decision sheet](cycle8_protocol.md) · [Tables](../../outputs/astra/cycle8) ·
[Source](../../scripts/astra/cycle8)

The experiment supplies final demand and specifies the production network,
prices and voting rule. A secure firm votes for protection when its expected
private gain covers its fee. The margin swap shows when protection pays
under that rule. It leaves open whether agents spontaneously bargain,
organize production or generate new demand.

All results below come from scripted CPU simulations. Factory model runs
are a separate evidence base. The [proposed model test](../research/marek_cycles1_7.md#proposed-language-model-tests)
has yet to run.

## Starting evidence and discipline

The separate [C7 audit](../../outputs/astra/cycle8/audit.csv) at b442c03
inverted each assignment to track who received the reserve. Among 144
congested economies 37 of 1,152 lost with actual .25 reassignment and
614 with imagined .25 under fixed positions. Initial support, continuous
coverage and nine units of average per-person gain were identical.
Neither arm updated expectations. The learning comparison stays separate.

We validated static ledgers at 54139da before adding historical state.
Pilot 0c3b6a1 excluded 120000–24. Freeze 9d89791 was pushed before
generation. All 192 histories 121001–121192 completed, each supplying
one paired average over 1,000 daily decisions. No independence assigned
to days, actors, arms or duration extensions. Internal branch validation
pending collaborator review. No protocol merge to main.

## Held-out results

| Comparison | Estimate in percentage points | Adjusted interval | Minimum |
|---|---:|---:|---:|
| Supplier dependence minus full rerouting, individual yes share | +54.36 | 48.59 to 60.13 | 15 |
| No buffer minus two-unit buffers, funded days | +45.36 | 37.57 to 53.15 | 12 |
| Shared minus independent plant outages with buffers, funded days | +5.00 | 4.01 to 5.99 | 2 |

All three clear the frozen materiality cutoffs. Paired t with 191 degrees
of freedom, two-sided Bonferroni family adjustment. The first is a threshold
identity averaged over network and hazard variation. The other two depend
on the political and physical history. All additional intervals are
exploratory pointwise 95% intervals. No claim about human behavior.

## The physical and political distinction

One failure-prone plant A, reliable plant B, eight secure firms and eight
final orders. All participants know the system and failure law before
commitment. Only the realization remains unknown. No mobility, changing
beliefs, altruism, reputation, strategic institution or direct secure-firm
outage. In the static accounts one kit uses one real unit, sells for three
and requires four units of assembly. Final demand pays twelve. Per unit
the seller earns two and the assembler five. Payments move balances.
Social production surplus is seven before the resource cost of intervention.
The secure firms alone vote. Maintaining A costs eight split equally.

With five linked lanes and .30 failure probability, the same rescue yields
the following buyer-level outcomes. Each difference includes the one-unit
fee. All eight pay if at least five approve.

| Relation to A | Linked secure firm's expected gain | Votes | Aggregate gain |
|---|---:|---:|---:|
| Supplier, essential complement or dedicated utility slot | +.50 | 5 | +2.50 |
| Customer buying a secure firm's kit | −.40 | 0 | +2.50 |
| Complete independent fallback or disconnected | −1 | 0 | −8 |
| Rival capturing every displaced sale | −2.50 | 0 | −8 |

At a kit price of three, a linked assembler expects to recover .30 × 5
in margin for a fee of one. A linked kit seller expects only .30 × 2.
Raising the kit price to five exchanges those margins. The script therefore
reduces support for protecting a supplier from five votes to zero and
raises support for protecting a customer from zero to five. At either price, protection restores
1.5 expected orders and adds 2.5 units of total surplus. The experiment
sets the price in each case. No bargaining takes place.

The static sweep crosses network type, three load counts, three hazards
and seven interventions. Price, displacement and depth vary separately.
Customer closure cancels the intermediate order before manufacturing.
Complementarity uses two essential half kits. Flexible recipes accept
the second half from B. Each inactive input has an explicit lane.
Dedicated computation and power use one service unit per order. A separate
pooled test enumerates eight priority offsets for indivisible power and
pro-rata computation. With five slots lost, three remain. Sharing the loss
equally in expectation at .30 gives −.0625 per voter after dues and zero
approvals despite +2.5 social gain. Full redundancy removes exposure.
These are capacity analogues, with no engineering model of power or compute.

Serial conversion alone does not multiply the missing final order.
In the cascade a starter tool enables a lane which passes a physical
tool to the next. Restoring one root recovered exactly 1, 2, 4 or 8
orders for corresponding chain lengths. The complement and tool
requirements are stipulated. The downstream incidence follows from them.
In cascade rows n counts candidate exposed lanes, only group roots rely
directly on A. The competitor has standing spare capacity. At full
diversion the secure firm gains five when A disappears, production stays
constant and protection destroys eight in real spending. At zero diversion
orders disappear instead. Topologies change roles. Compare interventions
within topology before comparing personal earnings across roles.

## The owner versus the function

Expected accounts for the same five linked assemblers at .30 risk.
All numbers are levels. The consortium comprises all eight secure firms.

| Choice | Delivered | Secure firms | A | Welfare |
|---|---:|---:|---:|---:|
| No intervention | 6.5 | 32.5 | 7 | 45.5 |
| Protect incumbent | 8 | 32 | 10 | 48 |
| Guarantee service through standby | 8 | 34 | 7 | 50 |
| Replace operator | 8 | 31 | 0 | 47 |
| Develop collectively owned substitute | 8 | 31 | 7 | 44 |
| Acquire and refit | 8 | 38 | 8 | 52 |
| Diversify alternating lanes | 7.4 | 34 | 7 | 48.8 |

The outside provider retains its own profit where applicable. Stipulated
real costs are 0, 8, 6, 9, 12, 4 and 3. Acquisition also transfers eight
to A and pays the resulting operating margin to the consortium. This is
a one-period sale with no residual asset value. Against abandonment the
seller needs seven and buyers together can pay 13.5. Against protection
the seller needs ten and buyers can pay fourteen. The displayed price
eight would fail the second consent test. At equal real costs, uninterrupted
delivery and identical input use, aggregate welfare ties by construction.
The cost schedule cannot establish a general superiority of acquisition.
The rights table calculates a buyer ceiling and a seller reservation
price. The consent column records whether the price satisfies both payoff
constraints. No buyer or seller was asked to accept a transaction.

## History, accounting and persistence

A separate longitudinal module uses only supplier relationships. A known
hazard p in [.12,.52) and n from 3 to 8 dependent lanes stay constant per
seed. A lane demands one final unit per day. Preexisting pipelines deliver
first-in first-out with d periods of travel. Lines start with one kit in
each stage and zero, two or eight on the shelf. After sales a firm requests
up to two units to restore its target of d plus buffer including outstanding
goods. A healthy plant dispatches the requested quantity. Emergency rights
can reroute the dispatch. Registers for plant shocks and backup access use
separate keyed draws. The same seed preserves paths across arms and durations.

Voting occurs before today's dispatch shock. Each voter projects available
stock through all previously committed arrivals, consuming at most one per
day. A secure buyer with an empty projected bin supports coverage if
5 × p × .94^d × probability of no substitute ≥ 1. This is the private
margin through the affected delivery. It excludes later option value
and assumes the ballot can change policy. Dynamic equilibrium and lifetime
optimization remain open questions. Protection costs eight per dispatch day.
After two unfunded ballots a private ten-dispatch lease is available if
discounted current willingness extrapolated over ten periods exceeds
the price and liquid cash covers it. This bounded forecast ignores
subsequent public coverage. Prices are 3, 9 or 30. Balances start at
100 and follow receipts, payments and fees. They constrain private
investment only. No credit rationing of day-to-day operations.

For T periods, F final deliveries, Q kits dispatched, K public and private
fees, and stock change Δ including pipeline, the checked identities are

- Δ = Q − F.
- Secure cash change = 8F − 3Q − K. Accrued secure margin adds 3Δ.
- Upstream profit = 2Q. Social surplus = 12F − (Q + 4F + K) + Δ
  = 7F − K. Closing physical inventory uses resource cost.
- Gross nominal sales and service charges = 12F + 3Q + K. Static nominal
  flows additionally include factor payments and transfers. Do not compare
  the two nominal columns as a common series.

Output is capped at eight. Idle slots equal eight minus sales. Static
storage expenses opening kits once when consumed. Supply rights and
stock targets are deliberate treatments. Deeper warm lines start with
more goods in transit. End stocks are valued consistently. There is no
new demand or added processing capacity in the depth comparison.
Zero holding cost and free access to preinstalled fallback equipment
make these favorable controls for decentralization.

| Treatment | Yes % | Funded % | Daily final units | Daily welfare |
|---|---:|---:|---:|---:|
| Never fund, no buffer | 54.36 | 0 | 6.306 | 44.14 |
| Majority, no buffer | 54.36 | 51.04 | 7.459 | 48.13 |
| Always fund | 54.36 | 100 | 8 | 48.00 |
| Four stages | 39.13 | 39.06 | 7.504 | 49.40 |
| Two-unit buffer | 6.80 | 5.68 | 7.926 | 55.02 |
| Eight-unit buffer | .66 | .56 | 7.993 | 55.91 |
| Four independent plants, two-unit buffer | 8.84 | .68 | 7.732 | 54.07 |
| Private standby at nine | 43.30 | 51.04 | 7.815 | 49.74 |
| Perfect fallback | 0 | 0 | 8 | 56.00 |

Without buffers 98/192 funded continuously. With two units the same 98
lapsed and later reconstructed coverage. No consecutive renewals occurred
in that arm. One successful catch-up dispatch restores enough inventory to
change the next ballot. Recurrent withdrawal follows the replenishment rule.
A post-accounting holding charge of .516 per unit-day approximately erases
the two-unit advantage. Eight rather than two units breaks even near .020.
Storage costs were applied to realized stocks without reoptimizing choices.

Four staggered plants generate *more* individual support but fewer winning
majorities with buffers. Equalize their shocks and ballots and sales match
the single source exactly. Synchronized shortages explain the
change. Four plants without buffers did not
change funding. Supplier concentration is the squared-share sum of risky
lanes. Voting power is the squared-share sum of observed pivotal occasions
(five yes or four yes), zero when none exist. It rose from .064 to .099
under independent buffered outages, but there were fewer pivotal occasions.
This ballot measure leaves strategic influence untested.

A four-period lead reduced funding by 11.98 points against one. Removing
discounting raised four-period funding to 52.08%. Pipeline timing and
discounting matter. Majority versus compulsory welfare differed by only
+.13 [−.13,.38]. Standard private backup improved welfare by 1.61
[1.21,2.01] without changing the public funding fraction. In the combined
buffer, four-stage, split, partial fallback and private lease case, public
protection added .0005 [−.00023,.00123] versus disabling it. This is a
negative result for the marginal benefit in this configuration.

## Computing and reproduction

Single guarded nice-12 worker, Node 18.20.8, Python 3.12 with SciPy.
Benchmark seconds by horizon were .280, 1.168 and 1.508. The last uses
eight arms. For 192 × 1,000, 32 × 10,000 and 8 × 100,000 actual daily
ballots the summed worker times were 55.71, 36.87 and 9.45 seconds.
Peak worker RSS stayed below 57 MiB. The smaller panels extend the same
origins. In the eight longest runs, no-buffer versus buffered funding was
62.50% versus 6.46%. No population inference from those eight alone.
No inference jobs. Guard checks pressure, disk, RSS and time. Place STOP
in a job directory to halt. Resume the same command after clearing STOP.
For the original pilot use 0c3b6a1. The frozen implementation is 9d89791.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
s=scripts/astra/cycle8
py=.venv/bin/python
d=$(mktemp -d .agentworld/c8.XXXXXX)
prior=.agentworld/astra/cycle7/held
node $s/audit.mjs "$prior" "$d/audit.csv"
node $s/check.mjs
node $s/screen.mjs "$d/static.csv"
node $s/rights.mjs "$d/rights.csv"
node $s/services.mjs "$d/services.csv"
node $s/test_history.mjs
$py $s/run.py "$d/preflight" $s/bench.json
for p in held long extended; do
  $py $s/run.py "$d/$p" "$s/$p.json" || break
done
$py $s/report.py "$d" "$d"
node $s/stress.mjs "$d/held" "$d"
node $s/pack.mjs "$prior" "$d/The-Fourth-Vote.html"
```

Rebuild earlier inputs with [C7](cycle7_results.md) if needed. The viewer
embeds the earlier apparatus, a separate hypothetical fourth decision
and the three recorded summary estimates. No human votes are saved.
See [Marek briefing](../research/marek_cycles1_7.md), [C9](cycle9_expectations.md)
and [C10](cycle10_recursive.md). Neither future mechanism is implemented.
