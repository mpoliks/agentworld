# Cycle 4B · What persists when a simulation continues?

17 December 2026 · CPU research note for review. Scope is the experimental
lineage used in Astra cycles 1–4, with the shared Factory and Swarm controls
for context. See [measurements](temporal_results.md) and
[prospective questions](temporal_protocol.md). All times are model turns.
There is no calibrated conversion to years.

## Units of evidence

A **turn** makes one transition from a state to its successor. A
**trajectory** is the ordered history from one initialization under one
policy and intervention schedule. A **seed** indexes a pseudo-random
realization. Reuse it to put different economies through comparable supply
conditions. Subtract their outcomes within seed before calculating uncertainty.
A nested prefix, a policy variant, a rerun of an archive or a different
ledger applied to the same transactions adds no independent seed.

Imagine eight shops that use the same six wholesalers. A common closure can
hurt all eight shops simultaneously. A 10,000-turn experiment contains
80,000 order opportunities per arm but one realized history. It can estimate
within-history means precisely while telling us little about the distribution
of histories. We treat separately keyed seeds as approximately independent
under the simulator, without assuming independent human observations.
Reusing numerical IDs across panels also precludes simply adding sample sizes.

| Experiment | Decisions or entities | Time and sampling | Independent seed blocks |
|---|---|---|---|
| Cycle 1 H3 scale | 6,000 human and 60,000 agent prototypes, up to 10× | 30 steps, 200k or 2m proposed pairs/step | 6 legacy, 12 component with first six IDs overlapping |
| H3 candidate | 600 + 6,000 prototypes | 30 × 20k, saved candidate and matched alternatives | 16 external-to-search world seeds, seed 0 historical replay |
| Cycle 2 H3/E3 | 600 + 6,000 or twice that | 30 × 20k or 40k | 6 exploration, 12 held out, same draws across ledgers |
| Cycle 2 necessity probe | 600 + 6,000 | 30 × 20k | 6 base and 6 new stress seeds |
| Cycle 3 N1–3 | 8 buyers, 6 sources, one passive service | 160 | 16 pilot, 32 internal holdout |
| Cycle 4 risk | 8 buyers, 6 sources, full service | 120 | 8 pilot, 48 internal holdout shared with N4 |
| Cycle 4 N4 | same buyer and source counts, two registries and possible successor | 160 | same 48, 33 network and 72 risk paths per seed |
| 4B | 8–512 buyers, six shared sources | 160–100,000 | 2 benchmark, 16 exploratory, subsets specified in results |

## Cycles 1–2 · macroeconomic simulation

In [World.step](../../engine/core/world.py) a step samples many potential
transactions among weighted prototypes. A prototype represents population
mass. Partner choice uses global or network sampling, then feasibility,
friction and surplus calculations determine exchanges. Transaction gains
update wealth. Folding generates additional nominal transactions and can
subtract or credit material surplus. EBI is cumulative nominal activity
divided by cumulative real welfare, subject to engine safeguards. A stable
cumulative ratio can hide continuing changes in marginal activity.

For an outcome y, including zero on rejection, the weighted ledger sums
b y over attempted pairs with b = w_i w_j / sum(w). Changing resolution
changes b. Cycle 2 replays H sum(b y)/sum(b) and H mean(y) for H represented
humans on matched tapes. The two estimators answer different questions.
The [exposure code](../../scripts/astra/cycle2/exposure.py) preserves the
canonical step for dynamic populations. The [ledger](../../scripts/astra/cycle2/ledger.py)
replays depth-dependent contributions against aligned folding noise. A
depth-specific slope times variance absorption is capped by a fraction of
base surplus. The sweep searches for a crossing by bisection. This is
researcher optimization over a stipulated credit, with no deliberating broker.
The original adversarial parameter search likewise optimized a scenario.
Replaying its winner does not create independent discoveries.

**Memory.** Wealth, cumulative flows, firm membership, capabilities,
strategy rewards and fiscal stocks can carry over where enabled. Stochastic
fold persistence and conditional parameter updates are distinct from learning
new commercial relationships. Some worlds use fixed rules, others activate
adaptation. Cycle 2's diagnostic switched folding on at step 6, withdrew
credit at 16 and removed folding at 21 except retention. It compared wealth,
skills, firms, sector and stack. Productive fold credit alone does not give
an operator a customer book or train the transaction reward mechanism.
Shared random generators can change later draws when code paths differ.
The scale experiment's medium graph exceeded the 200,000-node cap. Its
fallback changed topology. When pressure feedback is enabled the driver
uses elapsed step fraction times alpha. Changing the horizon can therefore
change early incentives. No direct extension of those worlds to 100k is
implied here. See [H3](h3_scale.md), [E3](cycle2_productivity.md) and
[the original state audit](cycle2_necessity.md).

## Cycle 3 · the passive market

Each turn draws six independent availability indicators with probability
.65 and a priority order and lapse shocks for each buyer. All buyers see
the same supply availability. A buyer begins with two contacts, can idle,
produce directly or ask a passive matcher. The service never predicts the
future, excludes a buyer or sets prices. One finished unit is worth 18.
Making it uses 4 effort. Direct handling costs 3. Brokerage handling costs
0 initially and 3 from turn 81. Transfers of 2 to the seller and 1 to the
broker affect the buyer's return. The social account cancels transfers.

For sale indicator y, direct d, broker b, protected count m, new link a
and service handling h, base effort is
E = 4y + 3d + hb + (m−d) + 5a ≤ 10.
N3 sets paid maintenance to zero. Social W = 18y − E and private
cash = W − 2y − b. The budget replenishes every turn. No savings, debt,
stock of output or history of cash enters tomorrow's feasible actions.
A direct sale renews its link. A new link is usable next turn. Unprotected
links survive independently with probability .85. With k starting links,
K' = m + a + Binomial(k−m,.85). Supplier identities determine correlated
access across buyers. Exchangeability makes k sufficient for a buyer's
expected private decision given availability.

The [policy table](../../scripts/astra/passive/market.py) enumerates legal
actions after observing availability z. The rational policy iterates
V(k) = sum_z P(z|k) max_action [cash + .93 E V(K')] to convergence.
It assumes today's regime persists. Bounded planning uses two updates.
The simple rule prioritizes a trade, operating return, direct ties and
minimal protective action. Choices are recomputed from state via fixed
tables. No buyer estimates probabilities from experience. Supplier ordering
and link lapses are stochastic. No language model participates.

The direct-only first 20 turns precede entry. Removal occurs at 101.
Controls keep the advantage, restore handling parity, retain service, ramp
handling, exchange provider labels or impose a matched one-turn outage.
N2 promotes ever-brokered suppliers to usable direct links at removal.
That history is bounded by six IDs. Under stable links, contact loss is
disabled. Policy, fee and cost variants reuse the same indexed shocks.
The original 32 × 4 settings × 2 maintenance levels × 3 policies × 10 arms
give 7,680 held-out paths. [Frozen decisions](passive_protocol.md) stand.

## Cycle 4 · two distinct decision systems

**Risk.** The [solver](../../scripts/astra/cycle4/core.mjs) adds service
state e in {online, cheap outage, expensive outage}. A transition after
an online turn fails with subjective probability p, split between setup
cost 3 and 8. The initial regime is online with setup 5. During an outage
the cost type persists until recovery, probability .2 per turn under the
true process. If service is available the matcher reaches all live sources.
For k contacts the three observation probabilities are .35^6,
.35^k − .35^6, and 1 − .35^k. They represent no supply, only outside
supply and some direct supply. Backward induction maximizes
u(cash) + discount × E V_previous(K',e') conditional on each observation,
starting with zero terminal value. Utility is linear or −exp(−.18 cash).
The original policy looks ahead min(turns remaining, configured horizon).
A separate recursion evaluates the policy under believed and actual laws.
Risk beliefs, repair beliefs, severity, horizon, discount and constraints
are parameters. They do not update through learning. The actual outage
stream is independent of the policy. A matched uninterrupted path measures
the cost of failure. No autonomy premium is present.

**N4.** Each operator audits each supplier with probability .18 each turn.
Active records cover six turns. The last timestamp per supplier can also
identify whether it was ever audited. Brokers compete through random
allocation among viable offers. A fresh entrant starts empty. A clone
inherits A's book and stream. Publication exposes names, with separate
validation effort. Local search checks affordable contacts sequentially.
The commons performs shared lookup. Four affirmative reach-benefit votes
start collective reconstruction on the following turn. Organization is
a one-way flag in that arm. Its future financing is assumed. The public
list stays fixed. No price competition, congestion or endogenous code
maintenance occurs.

Buyers use the full-service policy's link target under continuity as a
heuristic when matching exists. They prefer direct trade at parity and
target two links without access. Operators consume common effort split
among buyers. W deducts these costs outside personal budgets. No N4 buyer
solves a multi-institution equilibrium. See [costs and arms](cycle4_results.md).
The handling change and withdrawal dates are scripted. Continuing service
can preserve an advantage through reach even at equal handling effort.

## Shared controls and inference boundary

Swarm V0 controls used eight agents, four human demand sources, four
conditions, three seeds and 40 rounds. Posted jobs, deadlines, subcontract
ancestry and settlement connect turns. Rootless jobs lack external value
by construction. Factory V1 uses eight agents, eight warmup turns, three
taper turns and two ten-turn windows through 31. Five scripted policies
across three seeds supply controls. Factory state includes stocks, offers,
cash, energy, tools, contracts and agent memos. Feasible actions are
settled against market rules. The next decision can respond to state and
memo without changing model weights.

[Factory V2 stage 1](factory_v2_stage1.md) forked V1 after 8 into eight
arms through 31, three paired seeds, 552 new rounds. [Stage 2](factory_v2_stage2.md)
used eight fresh seeds, eight warmup rounds and seven arms through 51.
Spoilage can destroy eight-turn-old goods, rest and eating change energy.
These rules can produce stock accumulation or destruction. Archived
Gemma decisions came from inference on Marek's Tensorbook. Local controls
use scripted functions. No independent inference evidence is added here.
Stage 3 is reserved to the operator. No partial data inspected.

## Runtime provenance

Most earlier programs did not log monotonic start and stop times. Exact
historical wall times cannot be recovered for every experiment. Local
filesystem spans below are differences of output modification times and
exclude setup, initial computation and final analysis where applicable.
They can be affected by scheduling. New representative measurements use
the current M1 and exclude imports and archive writing.

| Family | Earlier local output span | New measured computation |
|---|---:|---:|
| H3 scale | 212.54 s legacy, 217.59 s split, overlapping | one small split path 2.164 s |
| Saved candidate | unknown | one evaluation 0.091 s |
| Cycle 2 exposure | 27.22 s discovery, 60.18 s held out | one candidate network path 0.352 s |
| Cycle 2 necessity and E3 | unknown | four-world probe 0.573 s, held-out tape sweep 3.417 s |
| Cycle 3 | plan to index 105.16 s pilot, 65.36 s holdout | 240 paths for one seed 3.870 s |
| Cycle 4 | first gzip to manifest 1.82 s pilot rerun, 12.75 s holdout | cold 72 risk paths 0.998 s then 33 N4 paths 0.080 s |
| Factory V2 stage 2 | operator reports about 80 min/seed | no local inference |

Historical Swarm, V1 and stage 1 wall times were unavailable in the
reviewed summaries. The JS timing includes policy compilation and caching,
so multiplying the first seed time by 48 exaggerates batch cost.
See [Python measurements](../../outputs/astra/cycle4b/timing-python.json),
[JS measurements](../../outputs/astra/cycle4b/timing-js.json) and
[the new benchmark](temporal_results.md).
