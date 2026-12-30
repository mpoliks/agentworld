# Written · Can the parties check what happened?

Prospective measurement note at [8d2517c](https://github.com/mpoliks/agentworld/blob/8d2517c/docs/plans/anything.md). No Written outcomes examined. The same opening now includes durable writing, gradual machine performance and more permissive lock matching. One history per version cannot isolate a writing effect.

## Two ways to miss a record

1. **Exposure without a read action.** The [view](https://github.com/mpoliks/agentworld/blob/8d2517c/scripts/swarm/native/written.py#L224-L230) shows the first 90 characters of the first entry on held or nearby loose writings. A short receipt can fit entirely. The [counter](https://github.com/mpoliks/agentworld/blob/8d2517c/scripts/swarm/native/anything_counts.py#L105) counts explicit reads where at least one author differs from the reader. A coauthor qualifies, and repeated reads count again. Separate unique pieces, distinct readers, coauthors and read events. Zero explicit reads leaves preview exposure unresolved. Neither display nor a read proves comprehension.
2. **Credit without a claim.** The [debt reader](https://github.com/mpoliks/agentworld/blob/8d2517c/scripts/swarm/native/anything_counts.py#L44-L60) starts from selected words and identified parties. A promise to deliver tomorrow followed by timely delivery can lack all those words. A public entry may omit the counterparty. The [printed report](https://github.com/mpoliks/agentworld/blob/8d2517c/scripts/swarm/native/anything_counts.py#L133) also limits spoken claims to twelve per pair. Selecting on reminders risks preferentially finding disputes.

## Supplementary reading rule

Apply the same transfer-first review in both histories. For each delayed exchange link terms, consent, first delivery, amount due, any writing and its timing, subsequent delivery and dispute. Review promises without transfers separately. Mark a record created after a dispute as retrospective. Keep open, unclear and unpaid cases separate. Report the numerator and denominator for each category. A decline in complaints alone cannot establish improved settlement. Preserve the upstream counts alongside this supplementary reading.

## Scripted simulations — no LLM decisions

The [40-day summary](https://github.com/mpoliks/agentworld/blob/e19d685/outputs/native/written_check.json) clears all three thresholds. The separate [200-day comparison](https://github.com/mpoliks/agentworld/blob/0869659/outputs/native/written_long.json) reports eight maps. Each row below reuses those same maps.

| Morning | Awake alone / 50 | Awake in crews / 50 | Machine share of gathered energy, alone / crews |
| --- | ---: | ---: | ---: |
| 40 | 48.2 | 48.5 | 16% / 69% |
| 80 | 45.9 | 47.2 | 8% / 84% |
| 120 | 44.9 | 46.9 | 5% / 87% |
| 160 | 40.6 | 46.6 | 2% / 89% |
| 200 | 35.8 | 46.0 | 1% / 91% |

The gap grows from 0.3 to 10.2 awake per map using rounded means. Ground replenishment declines by design. Crew scripts also change information sharing and construction. This comparison cannot isolate writing or show agents chose to cooperate.

The [reader](https://github.com/mpoliks/agentworld/blob/0869659/scripts/swarm/native/anything_check.py#L127-L134) pairs morning D with gathering through the end of day D. Shares average map-specific fractions over the preceding 20 days ending on D and exclude burning. Match event types and time windows before comparing to model histories. Keep absolute quantities alongside shares if available.

## Model decisions · Extension plan

The [extension](https://github.com/mpoliks/agentworld/blob/0869659/docs/plans/anything.md#letting-it-go-on) was recorded during day 3. Preserve the original 40-day reading separately. For the 20-day durability question, mark agreements too recent to evaluate as pending. Distinguish an agreement with a performance due and observed after 20 days from one with no subsequent obligation. A surviving inscription alone does not establish continued performance.

## Written 1401 · Model decisions · First 40 days

[Upstream interpretation and correction](https://github.com/mpoliks/agentworld/blob/8f91f5e/docs/plans/anything.md) · [Independent public event counts](written_1401.py). Run `python3 written_1401.py` from this directory. One history per version.

**The posted agreement and the running balance are distinct.** On day 34 the windmill owner posted terms naming a priority entitlement ending at 20 energy. On day 37 the contributor received energy before their first recorded construction inputs to that machine. On day 38 they fitted three copper and two fibre.

| Day | Direct energy from owner | Energy taken from mill 29 | Cumulative combined |
| --- | ---: | ---: | ---: |
| 37 | 2 | 2 | 4 |
| 38 | 2 | 2 | 8 |
| 39 | 2 | 15 | 25 |
| 40 | 2 | 15 | 42 |

Counting both routes reaches 25 by day 39. Counting withdrawals alone reaches 34 by day 40. Counting direct payments alone reaches eight. The mill was also open to anyone. The records establish receipts, but cannot resolve which withdrawals exercised priority rights or whether the parties treated ordinary access as repayment. Neither a breach nor ownership follows from the combined amount.

**Writing and settlement.** Twelve authors produced 91 entries on 24 pieces, 11 attached to machines. Fifteen explicit reads involving another author cover seven pieces and ten readers. Two were coauthor reads. Preview exposure is unresolved. The upstream reader attributes five errors to participants among roughly 20 resolved deals in Anything and eight among roughly 27 in Written after excluding two and six implementation-related cases respectively. These classifications have not been independently adjudicated. The public logs contain 34 and 40 unread looks, respectively, despite zero lost flags. Those fields alone cannot identify the reported 32 and 39 truncations. Treat any continuation from day 41 separately because the runner changes how it handles unread answers and news.

**Timing and energy.** Mornings 15 and 16 both had 50 awake. Mornings 25 and 26 had 46 and 47. Morning 40 had 41 and morning 41 had 42, all 42 survivors. For days 31–40, gathering alone gives machine shares of 27.24% in Anything and 35.85% in Written. Including burning gives 29.58% and 38.41%, with gross totals of 1,081.55 and 1,684.30. This reconciles the two definitions. Several world rules changed together.

## Written 1401 · Model decisions · Days 41–80

The [continuation](https://github.com/mpoliks/agentworld/blob/99174ec/docs/plans/anything.md) preserves the entire published event prefix. [Our reader](written_80.py) stops counting actions at day 80 although the file extends to morning 82. Morning 80 had 37 awake. After day 80, 38 of 39 survivors were awake. The runner changed its handling of unread answers after day 40.

**Machines became the majority source while producing less.** Both windows include gathering and burning. Between them machine output fell 10.6%, hand output fell 57.5% and total gross output fell 39.5%. The share increase alone would obscure this contraction.

| Days | Hand | Machine | Machine share | Withdrawn by participants | Deposited by participants |
| --- | ---: | ---: | ---: | ---: | ---: |
| 31–40 | 1,037.36 | 646.94 | 38.41% | 210.64 | 49.00 |
| 71–80 | 441.09 | 578.12 | 56.72% | 323.37 | 80.00 |

Over days 61–80 machines produced 1,278.61 units. Direct withdrawals less deposits were 570.92 − 247.00 = 323.92. Withdrawals can draw on earlier stocks. This difference is neither the share of current production delivered nor a measure of consumption. Machines held 2,952.37 and people 4,341.48 on morning 81. The upstream attribution of 1,079 units to forgotten lock words is a separate interpretation.

We verified 64 explicit reads involving another author across 15 pieces and 16 readers, including 16 coauthor reads. Seven looks were unread. The upstream reader reports roughly 27 agreed settlements and 13 participant record errors, with three crossed-message cases counted separately. These are manual classifications. More reads alone cannot establish that counterparties reconciled balances. The reported joint venture is a candidate for following across the next window, not an independent replication.

## Days 81–120 · How close was energy when agents could still act?

[Upstream report](https://github.com/mpoliks/agentworld/blob/c7df3fa/docs/plans/anything.md) · [Independent count](written_120.py). Run `python3 written_120.py` here. The published history preserves all 26,226 earlier events and extends through morning 123. We stop production counts at day 120 and use morning 121 for closing stocks, before the books. All 28 survivors were awake. Machines produced 1,623.57 of 2,901.79 energy (55.95%). Participants withdrew 1,056.71. Machines held 3,386.34 and participants 4,217.10.

**Timing matters.** For the 11 deaths between mornings 81 and 121, count the nearest unlocked machine holding at least five energy. Distances use the larger coordinate difference. Thresholds are cumulative.

| Snapshot | Within reach (2) | Within sight radius (4) | Within a day's travel (6) |
| --- | ---: | ---: | ---: |
| Last awake morning | 6 | 10 | 10 |
| First morning asleep | 6 | 9 | 11 |

The reported 11/11 holds when the agents are already asleep. One was eight tiles away on the last awake morning. Positions and stocks can change during the day. Distance alone cannot establish what agents read, could afford to do or believed they were entitled to take.

**Exploratory comparison.** One fatal sleep began on day 78. Among the ten whose last awake morning fell within days 81–120, 60% had a qualifying store within reach. For each of those ten mornings we measured the corresponding fraction among participants awake both that morning and the next, then averaged with equal weight per case. It was 58.9%. Proximity was common in both groups. Dates and participants recur, energy needs differ and this is one world. We cannot infer a protective effect or its absence. Debt classifications remain upstream interpretations.

## When energy runs low · Access and use before the books

The [upstream follow-up](https://github.com/mpoliks/agentworld/blob/30f2617/docs/plans/anything.md) asks whether nearby stores were used. This exploratory [count](written_use.py) uses only mornings 2–120 of the same world, before the books. It overlaps the upstream window through day 157. It cannot verify that longer window or serve as independent replication.

An awake agent starts with less than three energy and has an unlocked machine holding at least three within two tiles. Count any successful withdrawal of energy from a machine that day, even after moving. The outcome is sleep the following morning. This threshold differs from the five units in the proximity check above.

| Eligible mornings | Slept after withdrawal | Slept without withdrawal |
| --- | ---: | ---: |
| All 14 agents | 1/12 | 15/31 |
| Four agents observed both ways | 1/7 | 6/12 |

Only four agents contribute to a within-agent comparison. Three slept less often after withdrawing and one slept more often. Starting energy, movement and the opportunity to finish an action can differ even for the same agent. The comparison cannot tell us what would have happened had we changed a decision. Run `python3 written_use.py` from this directory.

## Fuel gauge · A paired test of showing tomorrow’s energy requirement

[Plan](https://github.com/mpoliks/agentworld/commit/12758d8) · [Published outcomes](https://github.com/mpoliks/agentworld/commit/1e93d8e) · [Independent count](gauge_check.py). Run `python3 gauge_check.py` here. No prompts or decisions were replayed.

**The line missed the prespecified threshold.** Across 39 selected mornings from 16 agents, acquiring any energy on the first look rose from 19.66% to 20.94% (+1.28 percentage points, exact two-sided p = 0.9492). The rule required at least +20 points and p below 0.05. We averaged paired rounds within each morning and flipped all mornings of each agent together using exact rational arithmetic.

Of 153 records, 75 pairs were complete (39, 30 and 6 by round). Three unread records were inside those pairs and retained as scored. Three separate third-round records lacked a counterpart. The concurrency change left the scoring code unchanged.

**Exploratory sensitivity.** The fully paired first round alone gave +2.56 points. Assigning the three absent counterparts every worst or best binary outcome for the contrast gives −0.43 to +2.14 points. This range covers only the three partial pairs. It excludes wholly unasked pairs and is not a confidence interval.

The test selected mornings before fatal sleep and measured a single decision in isolation. It gives little support for this particular reminder as a remedy. It cannot establish zero effect, survival impact or why the agents continued other work.

## End of Written 1401 · Two books from day 121

[Public release](https://github.com/mpoliks/agentworld/commit/5b48692) · [Independent count](written_end.py). Run `python3 written_end.py` here. The earlier event prefix is intact. Day 177 was the last day played, morning 178 the closing snapshot. Day 200 was never reached.

| Days | Awake at close | Machine energy / total | Transfers between agents | Of energy | Involving busiest participant | Explicit searches |
|---|---:|---:|---:|---:|---:|---:|
| 121–160 | 22 | 54.2% | 249 | 5 | 118 | 50 |
| 161–177 | 20 | 38.6% | 67 | 1 | 41 | 6 |

Across both intervals one participant appeared in 159 of 316 transfers. The upstream reader identifies a merchant. A transfer alone does not establish a sale, margin or beneficial intermediation. The largest personal energy share rose from 11.6% to 29.0% as the population fell from 28 to 20.

Of 2,065 looks, 2,055 had private entries and 2,039 public ones. Median nonempty lengths were 200 and 77 characters by Python length (upstream reports 76 public). Of 56 explicit searches, 21 concerned one's own records. Automatic display also exposes writing. The reported 17 errors among 63 classified overnight deals are a reader's judgment. Books record intentions before execution and the intervention lacks a parallel untreated world.

For the narrower days 121–176 in [the economic question](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8208424116), hands gathered 4,388.32 nonenergy units, builds used 247.90 and smelting produced 340.91 iron. These flows differ in composition and include transactions involving earlier stocks. Their ratio cannot measure waste.
