**Scripted simulations — no LLM decisions**

# Who can afford to be independent?

Agentworld · Research dossier 01 · Cycles 1–8 · 18 December 2026
Prepared for discussion with Marek Poliks and Roberto Alonso Trillo · transmediale 2027

Imagine eight firms handing an auditor their emergency plans. Every plan names a supplier that can deliver on time. The auditor asks a second question. **Can those suppliers honor all eight promises on the same day?** In one of our experiments, that question removes 13.67 percentage points of apparent coverage. Nobody needs to deceive the auditor. Each firm has counted capacity that someone else also expects to use.

That is our strongest contribution so far. We set out to discover whether an intermediary could make itself indispensable through the cumulative effects of ordinary transactions. The first direct test failed. Buyers rebuilt their own routes. What proved harder to reproduce was the ability of many people to exercise their alternatives at once.

## What to take into the discussion

| Question | Best evidence | What could overturn the interpretation? |
|---|---|---|
| Can a passive service leave users vulnerable? | Yes, for a time. Direct links declined and withdrawal hurt in C3. | Cheap maintenance and portable records reduced the loss. Durable necessity failed. |
| Is exposure always a planning mistake? | At low hazard, informed buyers earned more while retaining fewer routes in C4. | Higher hazard changed the preferred policy. This is conditional on costs and the planning model. |
| Does diversification improve resilience? | Rotation helped at two slots per supplier and hurt at three in C5C. | Change the deadline, allocation rule or bottleneck and the ranking can change. |
| Does collective benefit purchase consent? | Under equal dues, who expects to receive the reserve matters in C6–7. | Learning, mobility and the distribution of commercial margins move the vote. |
| Does protection prove solidarity? | C8 produces votes through private exposure alone. | A different motivation requires a design in which self-interest and concern for others predict different choices. |

**Reading rule.** All decisions in these chapters are calculated or scripted. Counts describe artificial economies under specified rules. Historical audits, exploratory sweeps and internally held-out comparisons have different evidentiary weight. The [separate model research note](model_boundary.md) covers the language-model pilot and Factory. None of their observations enter the estimates here.

## Two scales of inquiry

[Marek’s repository](../../README.md) asks what happens when agents can coordinate cheaply and whether production survives the withdrawal of external buyers. Its large population engine counts economic activity and welfare. Its exo-engine treats the work of making things legible as a productive operation. Factory gives language models repeated opportunities to act in a market.

The Astra work first audits the large engine, then constructs smaller economies in which a mechanism can be removed or priced separately. A supplier can be available in one comparison and congested in another. An institution can disappear while its records survive. A price can change without altering a single delivery. These interventions help identify what produces a result. They also narrow its scope. The cycles are different models, not consecutive years in one economy.

**How to read the numbers.** A seed fixes a history of random events. A matched comparison runs alternatives against the same underlying shocks. We count one contrast per independent history when the design calls for it. Eight buyers who share a shortage and twenty successive ballots do not create 160 independent economies. A percentage point is a difference between two percentages. A movement from 90% to 95% is five points. Welfare is defined locally in each model. We never add welfare levels across engines.

## 01 · A counterexample loses its comparator

**Audit.** The original search asked whether a heavily intermediated economy could beat a reference economy called Paradise. The saved candidate reproduced at welfare 0.266219, above the old 0.265439. At revision 464d06d, Paradise acquired different network and noise defaults while the candidate retained its earlier construction. The new reference reached 0.411965. A sector-block network alone produced 0.419599 in the same seed check. The registered scenario also differed from the saved search point.

The candidate was reproducible. Its ranking depended on which Paradise we meant. Separately, changing the numerical library did not cure the two known failures. No test threshold was relaxed. In the scale audit even the direction of a two-seed difference reversed with six seeds. With separate random streams and matched mixing, the small–medium EBI gap was −7 [−43, 32] across twelve seeds. Network construction accounted for much of the earlier gap.

**Consequence.** Replaying a candidate without replaying its comparator can preserve a number and change its meaning. Future claims should name the revision, sampling rule and baseline together.

[Historical reconstruction](../plans/h3_replay.md) · [Scale and sampling](../plans/h3_scale.md)

## 02 · Count encounters before pricing their value

**Derivation and held-out checks.** The exo-baroque index, EBI, divides nominal economic activity by modeled real welfare. A ratio can look stable while both quantities shrink. Suppose each simulated buyer represents half as many people and each seller also represents half as many. The weight of a buyer–seller pair falls to one quarter. Doubling the number of draws restores only half the original exposure when other distributions stay fixed.

Across twelve held-out seeds the local Cathedral example produced a doubled/base welfare ratio of 0.503 under the original accounting. Fixing expected encounter exposure produced 1.006 [0.988, 1.027]. This correction revalues a given flow. It cannot tell us how agents would reoptimize under a different ledger.

A second test varied the productivity credit assigned to intermediation. At depth six, the candidate beat Paradise by 0.892 units with credit and trailed by 4.764 without it. At the pinned setting the cap bound on every sampled step. Reducing the nominal multiplier from three to one raised the estimated crossing about 159-fold. The model tells us how much assumed credit changes the ranking. Independent evidence that brokers actually generate that benefit would require measuring an avoided loss or additional delivery.

[Exposure derivation](../plans/cycle2_exposure.md) · [Productivity sweep](../plans/cycle2_productivity.md)

## 03 · Remove the broker, then wait

**Internally held out, 32 histories.** Buyers divide effort among production, direct relationships and a passive directory. The directory cannot exclude anyone. At first it is cheap. Later its handling advantage disappears, though its broader reach remains. At turn 100, previously served buyers had 2.215 fewer active links on average. A buyer can let a relationship lapse simply because maintaining it consumes resources.

Three comparisons answer different questions. Keeping the directory measures the value of continuing service. Never introducing it measures the legacy of prior use. Transferring records at withdrawal isolates the usefulness of information.

| Paired welfare difference per potential order | Estimate | 95% seed bootstrap interval |
|---|---:|---:|
| Retain minus remove, turns 101–120 | 3.536 | 3.373 to 3.696 |
| Never served minus remove, turns 101–120 | 1.291 | 1.149 to 1.438 |
| Transfer records minus remove, turns 101–120 | 1.966 | 1.823 to 2.109 |
| Never served minus remove, turns 141–160 | −0.018 | −0.133 to 0.092 |

**The durable-dependency prediction failed.** There was an early penalty even relative to never having had the service. Buyers rebuilt and finished ahead over the full horizon. An early snapshot would have exaggerated the persistence of the loss. The late interval leaves small differences unresolved.

[Decision sheet](../plans/passive_protocol.md) · [Withdrawal results](../plans/passive_results.md) · [Seed rows](../../outputs/astra/cycle3/holdout.csv)

## 04 · A rational buyer can choose exposure

**Internally held out, 48 histories.** Give the buyer an accurate failure probability. Compare a risk-neutral planner free to choose with a requirement to maintain one independent route. At 5% hazard per online turn, discretion gained 49.02 [42.04, 56.14] welfare units over 120 turns per buyer. Yet fulfillment when failure began fell by 46.34 percentage points [42.45, 50.28]. Both evaluations can be correct. One values every turn and the other measures performance at the moment of need.

At 20% hazard, calibration increased protected links and realized welfare relative to assuming continuity. The second panel distinguished a particular broker from the function it provides. An equivalent replacement could preserve service. Public records still required time and effort to use. Treating every act of coordination as brokerage would make the necessity claim impossible to refute.

[Anticipation and institutional alternatives](../plans/cycle4_results.md)

## 04B · The economy recovers. Does history disappear?

**Exploratory extension.** We held the intervention date fixed while lengthening observation, and separately varied pre-withdrawal exposure. The average post-withdrawal gap between previously served and never-served paths shrank from −0.407 over 60 post turns to −0.0027 over 9,900. At 99,900 post turns the estimate was −0.0012 [−0.0077, 0.0054], based on just four histories. Reusing shorter prefixes gives us more time points without adding independent histories.

A small average can bury a finite early loss. The final twenty turns at 10,000 still showed a gap of −0.183 [−0.343, −0.022]. At 100,000 that endpoint was much less precise. Interchangeable supply, replenished effort and limited feedback from past earnings constrain what can persist. These runs cannot rule out enduring dependence in economies with irreversible capital.

In one architecture the identities of trading partners could remain different indefinitely. Did the institution leave an exceptional imprint? C5 checked all possible supplier-pair assignments under independent reconstruction. Conditional on 128 original networks, ordinary redraws gave a 58.5% probability that **all** output distributions changed. We saw all change. The observed mean absolute risk change was 1.028 points against an expectation of 1.069. Random reconstruction remains an adequate explanation.

[Time audit](../plans/temporal_results.md) · [Architecture](../plans/temporal_methods.md) · [Exact reconstruction](../plans/cycle5_pilot.md)

## 05 and 05B · The next supplier matters more than the average one

**Exploratory mechanisms, then 96 held-out histories of 10,000 turns.** Suppliers begin with equal capabilities. Buyers start with two randomly assigned credentials. Use develops skills, inactivity can depreciate them, and knowledge can belong to a commercial pair. These learning rules are stipulated. Which alternatives remain near enough in cost to be useful is measured.

Suppose two suppliers know a buyer well and four have never worked with it. The field is highly unequal, yet a near-perfect replacement may be available. We therefore track both the average effort difference across pairs and the extra effort of switching from the best to the second best.

Rotation narrowed average differences by 0.09037 but widened the closest-substitute gap by 0.01356 [0.00653, 0.02060]. The direction replicated. The interval spans the proposed minimum of 0.02. Only 58 of 96 histories saw the gap increase. Mean welfare fell by 0.19664 per buyer-turn. Broadening competence can cost resources without securing the route that matters tomorrow. This mechanism can operate without a broker.

[Mechanisms](../plans/cycle5_pilot.md) · [Rotation results](../plans/cycle5b_results.md) · [Replay](../plans/cycle5b_replay.md)

## 05C · A promise can be counted twice

**Exact allocation and 320 fresh histories.** Each buyer must reserve an alternative within twelve turns. Individual viability asks whether a buyer can find one feasible supplier. Collective coverage asks how many can be assigned at once without exceeding supplier capacity. A maximum matching gives the best feasible allocation. A decentralized process may achieve less. A reservation still has to become a delivery.

Consider three buyers whose sole usable fallback has two slots. Each passes the individual audit. At least one must fail the joint audit even if other suppliers have idle capacity. This example illustrates the constraint. The table gives measured maxima across the held-out economies.

| Slots per supplier | Fixed relationships | Rotating relationships |
|---|---:|---:|
| 1 | 56.29% | 69.11% |
| 2 | 86.33% | 92.62% |
| 3 | 97.07% | 92.97% |
| 4 | 99.49% | 92.98% |

At two slots, the individual–collective gap under fixed relationships was **13.67 points [12.31, 15.03]**. Rotation gained 6.29 points [4.83, 7.75]. At three it lost 4.10 points [−5.09, −3.11]. These are adjusted intervals for the three prespecified contrasts. Each seed contributes one average across five dates and eight buyers. Never sum the dates as independent replications.

When capacity is scarce, spreading claims can help. When it is ample, the cost of keeping a timely alternative becomes more visible. The ranking is conditional on the allocation and deadline. Our strongest collective result is about simultaneous feasibility, not the superiority of any particular political institution.

[Protocol](../plans/cycle5c_protocol.md) · [Allocation and failures](../plans/cycle5c_results.md) · [Primary results](../../outputs/astra/cycle5c/primary.csv)

## 06 · Who would vote for the reserve?

**Internally held out, 192 histories.** A reserve can rescue a denied order, but somebody must pay. Under the assumed prior, before disclosure everyone expected enough benefit to cover equal dues. After seeing their own positions, only 36.33% approved. All 558 exposed participants approved and all 978 secure participants rejected. Lower the prior congestion probability from 75% to 25% and even the initial unanimous endorsement disappears. The ballot is exceptionally informative about exposure and tells us little about generosity.

In 146 economies screened protection improved aggregate welfare. In 119 of these a majority initially rejected it. The institutional comparison also overturned our pilot. Voluntary pledges had led compulsory equal funding by 4.18 units in the pilot. They trailed by 4.51 [−7.42, −1.59] per person per 500 modeled days in the fresh sample. Mutual enrollment gained 2.11 [0.68, 3.54] over screened equal funding. These packages differ in costs and collection procedures. No general ranking of voluntary and compulsory provision follows.

A separate audit exposed the sensitivity of the word “hurt.” Removing the incremental cost of monitoring while holding actions fixed lowered the count losing in a prior 512-person comparison from 343 to 199. Yet 31 of 64 economies still showed aggregate improvement alongside losses for a majority. Count small losses and report their size. Otherwise one bookkeeping convention can dominate the interpretation.

[Costs and voting](../plans/cycle6_results.md) · [Adjusted estimates](../../outputs/astra/cycle6/primary.csv)

## 07 · Insurance for a future self

**Internally held out, 192 histories.** Keep all positions and supplier loads fixed. Sometimes reshuffle who occupies each position. The first period is known. A five-period lease covers four further opportunities to move. The reserve rescues one order worth 108 when there is congestion. Everyone owes 4.50 per period if five of eight approve.

A currently secure buyer has no reason under the rule to pay for a one-period lease. Over five periods that same person can face denial. With equal weight on every period, the break-even probability of a uniform reshuffle is about 20.43% per period in a congested economy. That number follows from the model. At fixed positions 23 of 192 economies funded protection. With correctly anticipated 25% mobility, 144 did. The adjusted gain was 63.02 points [54.58, 71.46]. Heterogeneous beliefs and horizons weaken continuity. When mobility stops, learned support can linger and then decline.

**A counterfactual with identical ballots.** Give people the same 25% forecast but never move them. Under both actual and imagined mobility, the same 144 congested economies fund continuously. In that subset the mean gain is nine units per person per emergency epoch in either case. Compare each person with their own unprotected path under matched lotteries.

| Conditional on the 144 congested histories | People ending behind | Share |
|---|---:|---:|
| Positions actually move | 37 of 1,152 | 3.21% |
| Positions stay fixed despite the forecast | 614 of 1,152 | 53.30% |

Across **all** 192 histories the corresponding shares are 2.41% and 39.97%. The denominator explains the difference. Equal votes and equal average gains conceal who spends a lifetime underwriting somebody else's rescue. Neither arm learns. This is a fixed-belief counterfactual.

[Mobility results](../plans/cycle7_results.md) · [Person-level count audit by history](../../outputs/astra/cycle8/audit.csv) · [Threshold derivation](../plans/cycle7_design.md)

## 08 · Protecting a supplier or protecting a margin?

**Static identity.** Eight secure firms have externally supplied orders. Five depend on a plant with a 30% failure probability. Saving the plant costs eight, split equally. A linked buyer retaining five units per sale expects to save 1.50 for a fee of one. It votes yes. Give it only two units per sale and expected recovery falls to 0.60. It votes no.

At kit price three the linked assemblers supply the five votes required. At price five none approve. In the corresponding customer relationship the direction reverses. Conditional on intervention, the same physical rescue restores 1.5 expected orders and adds 2.5 units of aggregate surplus. The experimenter sets margins. The vote follows a rule. No one here negotiates a price or creates the final order.

**Historical comparison.** Across 192 new histories of 1,000 daily decisions, all three internally frozen comparisons cleared their prespecified minima.

| Contrast | Difference in percentage points | Adjusted interval |
|---|---:|---:|
| Supplier dependence versus full rerouting, individual support | +54.36 | 48.59 to 60.13 |
| No buffer versus two units, days funded | +45.36 | 37.57 to 53.15 |
| Shared versus independent outages with buffers, days funded | +5.00 | 4.01 to 5.99 |

The first result averages a threshold identity over different networks and risks. The other two depend on events and inventories over time. A participant may value the delivery, the service or ownership of the supplier differently. Future experiments must record whose consent is required before describing a transfer of ownership.

[Full results](../plans/cycle8_results.md) · [Decision sheet](../plans/cycle8_protocol.md) · [Primary contrasts](../../outputs/astra/cycle8/primary.csv)

## What this contributes to Exocapitalism

**A claim on capacity is itself an economic object.** A credential, a contact and a reserve contract each represent ways to act in the future. Their costs can appear on separate balance sheets. Their material backing can be shared. Our proposed contribution is a way to measure the difference between individually credible promises and collectively executable claims. It remains meaningful even when the institutions making those promises are passive and replaceable.

The distinction connects three operations in [Exocapitalism](../concepts/exocapitalism.md). Someone expends effort to make an alternative known and usable. This is one candidate instance of drag. Its representation can circulate across organizations. Whether that becomes lift requires evidence about how the representation acquires further uses and value. The last mile reappears when several holders try to redeem it together. The experiments measure parts of this sequence separately. They do not establish that one operation inevitably produces the next.

**A serious rival explanation is ordinary scarcity.** Congestion can arise without an intermediary. Rotation can help by spreading requests. A movement in private margins can change a ballot mechanically. To attribute the shortfall to the production of abstraction itself, a future design would have to hold capacity and feasible routes constant while varying what is recorded, shared and believed. If accurate simultaneous reservations eliminate the gap at modest cost, that favors an information and scheduling explanation.

**What remains open.** We have not demonstrated irreversible dependence, a spontaneous market for calculation, or sustained production without human demand. The most useful future evidence would show who voluntarily pays for information, what is delivered in return, whether anyone is left worse off and whether the same outcome could be obtained through free coordination.

## Reading and reproduction

These chapters synthesize the linked reports at [Astra revision bc7e0a1](https://github.com/mpoliks/agentworld/tree/bc7e0a1). The linked protocols identify exploratory and held-out comparisons. Internal freezes preceded generation on dedicated branches. They do not imply external confirmation. C3 and C4 report pointwise paired bootstrap intervals. C5C through C8 use paired history-level intervals with family adjustment for their three primary comparisons in each study. Exploratory diagnostics retain their original scope. Independent histories across differently defined experiments should never be combined into one sample size.

For the discussion, start with [the simultaneous access test](../plans/cycle5c_results.md), [the incidence audit](../../outputs/astra/cycle8/audit.csv) and [the margin swap](../plans/cycle8_results.md). For the exhibition, see [Eight Promises](eight_promises.md). For the separate language-model evidence and research queue, see [Model decisions](model_boundary.md).

### Offline edition

From this branch's repository root with Python 3.12 and markdown-it-py 4.4.0, run
`python -m scripts.astra.dossier.render /path/to/Agentworld-Dossier.html`.
The HTML contains all three texts and the source-derived figures. The selector switches between recorded aggregates. It never simulates buyers. External links to source material require network access.
