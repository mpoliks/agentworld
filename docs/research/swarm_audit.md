# What kept the swarms awake?

**Exploratory analysis, 25 December 2026.** Hosted Inkling 2 Mini decisions from [the registered suite](../plans/native_suite.md) at 7b3a6f7, followed by scripted offline interventions. This concerns the native swarm world only. Factory and the deferred staff comparison are separate. [Published scores](../../outputs/native/suite.md) are unchanged.

The independent unit is the map. Eight maps each had five matched games lasting 30 days. Each game began with three swarms of 30 members. A planner controls one swarm, never the whole world. Each swarm pools its inventory, so ordinary production and internal redistribution need no market. A completed shift extracts material. A member-day measures wakefulness, not utility, profits or the value of the goods made.

## Where the difference appeared

Across eight maps the 12-pass planner kept 1,535 more member-days awake than individual decision makers. Only 72 of that difference came in days 1–10. This interval was selected retrospectively to examine work while populations were similar. By day 10 the planner had already completed 1,898 additional shifts.

| Map | Extra shifts, days 1–10 | Extra shifts, all days | Extra member-days | Extra USD, rounded |
|---|---:|---:|---:|---:|
| 2 | 271 | −72 | −537 | −0.197 |
| 3 | 278 | 451 | 14 | 0.170 |
| 4 | 220 | 878 | 660 | 0.446 |
| 5 | 235 | 709 | 570 | 0.384 |
| 6 | 148 | 511 | 378 | 0.178 |
| 7 | 251 | 785 | 57 | 0.116 |
| 8 | 160 | 219 | 101 | 0.160 |
| 9 | 335 | 1,018 | 292 | 0.024 |

Differences are planner minus individual. Map 2 is a counterexample to any claim that the early pattern guarantees survival. On map 7 the planner completed 785 more shifts for only 57 more member-days. Site yield, composition, spoilage and timing matter.

| Days 1–10 | Individual | 12-pass planner |
|---|---:|---:|
| Work requests | 5,953 | 6,178 |
| Entered a site's queue | 5,890 | 6,178 |
| Guard exclusions | 23 | 6 |
| Eligible but over capacity | 1,829 | 236 |
| Completed | 4,038 | 5,936 |
| Completed / queued | 68.6% | 96.1% |

The shift gap decomposes exactly into 288 extra queued requests, 17 fewer exclusions and 1,593 fewer crowding losses (84% of the gap). This accounts for shifts, not 84% of survival. The silent arm lost 2,663 early shifts to crowding. Whether writing alleviates crowding is a separate, unregistered question.

In one-day forks on days 1–29 we raised each site's slots to at least its queued demand immediately before production, leaving guards, depletion, orders and the original shuffle intact. Across those 232 comparisons per arm the individuals gained 2,768 shifts and 84 additional next-morning awake counts, 47 of them on map 9. The 12-pass planner gained 439 shifts and two awake counts. No fork feeds into another. Free additional capacity changes scarcity and cannot establish a full-history treatment effect.

The single-pass planner also filled 5,353 of 5,961 queued shifts in the first ten days, yet finished 334 member-days behind individual decision makers overall. Centralized assignment, twelve opportunities to revise, broader information, lower or higher API bills and how long a swarm survives all vary together. We cannot identify a causal return to additional deliberation here. The primary many versus one result remains unresolved (p = .547). The planner with 12 passes led on seven maps, averaging +191.875 member-days (p = .1875, adjusted .5625). The other two corrected tests were also unresolved.

Two measurement cautions deserve attention.

- The 12-pass arm cost $8.45 versus $7.17 for individual decisions, about 18% more overall. Seven maps with higher costs are also the seven with more planner member-days. Survival itself creates additional calls. Within the world the planner is charged one normal turn per member, while individuals are charged output tokens divided by 600, averaging 0.588 turns. Forcing a one-turn charge on each individual for one day at a time changed the sum of next-morning awake counts by −15 over 232 comparisons. That sum is not a continuous policy effect.
- 2,700 is an initial-population reference. Growth is legal. The individual and silent arms had 28 and 55 mornings respectively above 90 awake members. Future studies should report births and starting-cohort persistence separately and avoid treating 2,700 as a mathematical upper bound.

## Where exchange stopped

All 47,626 cached replies matched their reconstructed request hashes and reproduced the complete event logs. This includes intermediate plans. No nonempty offer, answer or gift field appeared. The 2,762 refused actions included no attempts of these kinds. The model used the available schema for other actions. The evidence cannot distinguish lack of comprehension from low incentives or task salience.

At least two awake members of different swarms were within three tiles on 1,016 of 1,200 decision mornings. This differs from the earlier evening count because waking is settled after the daily snapshot. Posting to anyone does not require proximity. Acceptance requires a later day, proximity, holdings and payment of freight by the accepting side. A scripted control checks same-day exclusion, next-day acceptance and distance. No model demonstrated comprehension of these steps.

### Scripted swap probes

Each intervention starts from an unmodified morning, after order shuffling. The other model orders are frozen. Days 2–29 allow a previous posting and a next morning inside the measured game. For each ordered swarm pair choose the nearest awake pair within range where the buyer acts first and the seller acted yesterday without changing swarm. For two distinct raw goods g and r require crossed stock differences. Set quantity to the smaller of five units and the two positive stock differences, with a one-unit minimum. Choose the largest quantity, then shortest distance, then lexicographically greatest names and goods. Insert the equivalent of an outstanding one-use public offer from yesterday and add acceptance to the buyer's orders. The engine executes the actions, including any earlier withdrawals from the same pooled store. Compare each trading swarm's next awake count to the matched no-change replay.

This is an informed external intervention. The offer is backdated using morning information and the evaluation knows action order. Buyers and sellers did not possess that information. We test one available transaction per selected day, without claiming optimality or voluntary consent. A movement of inventory is not inherently a welfare gain.

| Rule | Settled out of 812 candidates | Both gain | At least one gains and neither loses | Either loses |
|---|---:|---:|---:|---:|
| Normal freight | 729 | 0 | 1 | 3 |
| Zero freight | 729 | 0 | 1 | 3 |
| One unit, normal freight | 755 | 0 | 2 | 3 |
| Normal freight, one further idle day | 729 | 2 | 26 | 17 |
| Zero freight, one further idle day | 729 | 2 | 26 | 16 |
| One unit, one further idle day | 755 | 0 | 25 | 10 |

Of 1,120 eligible game-days, 812 met the rule. In the main probe 725 settled swaps left both next-morning counts unchanged. Removing freight alone barely moved these outcomes. The stress test adds a day with no production and one usual thinking charge per awake member on both paths, retaining ordinary upkeep and decay. Its two strict mutual gains occurred within **one game** (silent, map 3). The last stress morning can extend to day 31. Small swaps removed both gains. These are sensitivity checks, not independent samples. This design omits future bargaining, alternative prices, composed goods, new work allocations, opportunity costs of search and longer-run reserves. Neither impossibility nor irrationality follows.

## What to test next

First separate comprehension from incentives in a disjoint, unscored screen. Present fixed inventories, distances, deadlines and terms. Ask each role separately about eligibility today versus tomorrow, how much the buyer pays and what each store holds after acceptance. Independently validate each case with engine fixtures, including an out-of-range offer, insufficient stock, a losing swap and a no-trade optimum. Require all answers correct on 12 fixed cases per role before games. Freeze wording, scoring, model endpoints, budgets and unused IDs with Marek first. Never send solutions to the model. A failed gate ends that version.

Then use paired fresh maps for a cheap scripted test. Hold total resource endowments and site capacity constant. Compare complementary and balanced starting stores by permuting who holds each input. Cross this with normal and free freight. Measure whether an oracle can produce two-sided gains before testing whether unaided agents voluntarily propose and accept exchanges. Include independent production as an outside option. Measure offers and consent separately. Do not instruct models to trade in the scored condition.

For the coordination question, vary site capacity concentration while keeping total slots fixed, and compare the same model with one planner or individual control. Report labor utilization and member-days separately. Freeze one primary contrast. The eight explored maps must not enter that test.

## Power and stronger-planner proposal

For budget planning I chose 135 member-days, equivalent to 4.5 additional members awake per day, as a provisional meaningful effect. It has no privileged theoretical status. For a **new single primary comparison**, estimate the probability of a positive mean and a two-sided sign-flip p below .05. Standard deviation of the eight 12-pass minus individual differences was 377.2. Draw centered differences with replacement, symmetrize their signs, scale by √(8/7) and add a constant benefit. Use 4,000 synthetic studies per cell, exact flips for eight maps, otherwise 1,999 flips with plus-one correction and shared signs per batch of 100. Seed 8055522216 plus sample size. Approximate percentages follow.

| Independent new maps | +90 | +135 | +180 |
|---|---:|---:|---:|
| 8 | 6 | 11 | 23 |
| 32 | 25 | 49 | 74 |
| 48 | 37 | 70 | 91 |
| 64 | 46 | 80 | 96 |
| 80 | 56 | 88 | 99 |
| 144 | 80 | 99 | 100 |

Variance estimation from eight maps dominates simulation precision. The residual model assumes symmetry and ignores constraints on achievable outcomes. For +135 a normal approximation gives about 20 maps for single-pass versus many and 62 for 12-pass versus many. A 25% larger standard deviation would increase the latter to about 96. Multiple testing, changed rules or a different model require fresh sizing. Neither the 40 games nor the 89,085 member turns are independent replicates.

**Candidate for Marek.** Test [DeepSeek V3.2](https://openrouter.ai/deepseek/deepseek-v3.2) as a candidate stronger planner. Its superiority on this task is unknown. The [public endpoint list](https://openrouter.ai/api/v1/models/deepseek/deepseek-v3.2/endpoints) on 25 December listed structured outputs on DeepInfra fp4 at $0.26 per million prompt tokens and $0.38 per million completion tokens. Applying those rates to the 621 Inkling single-pass planner replies gives $0.297 per map. A rough three-pass extrapolation gives $0.892 versus $0.896 for individual decisions. Later passes add previous orders, tokenization differs and reasoning may extend completions. No live access or price guarantee is implied.

1. Before scoring, use held-out calibration worlds to fix the endpoint, reasoning mode, output cap and integer pass schedule. Keep the same information, order schema and normal in-world charge for both planners. Target equal expected USD per active swarm-day, counting all prompt, output and reasoning tokens. Require calibration within 5%, otherwise pause. No free fallback, post-hoc resampling, payment for padding or ending a game early to match costs. Publish actual bills per active day and per map. Equal dollars do not imply equal computations.
2. Primary candidate comparison for isolating planner quality under a budget is DeepSeek versus Inkling 12-pass, each with a common expected allowance per active swarm-day. Use the same hidden maps and horizon. At the observed Inkling bill per active planner-day ($8.45 / 678), a simple three-pass DeepSeek proxy is about 15% above target, so calibrate a fixed mixture of two and three passes on a predetermined day schedule. Compare with a contemporaneous individual Inkling arm only as a separate contrast. A cross-model comparison against individuals changes model and organization together.
3. For scale, repeating just the original two Inkling arms on 64 maps at observed rates costs roughly $125. A 64-map three-arm study with three DeepSeek passes would be about $182 before pilots and retries. The power table is for the original contrast only. Reserve disjoint seeds with the operator and freeze a new protocol before any spending. No new job scheduled.

## Reproduction

From the branch root with the project environment, run the public summary checks and power calculation. The second command needs the operator's private native run directory and writes only aggregate values to stdout. The last two commands check the regenerated summaries and test engine behavior. Run Python with assertions enabled.

```bash
OPENBLAS_NUM_THREADS=1 python -m scripts.astra.swarm_design
python -m scripts.astra.swarm_audit "$PRIVATE_NATIVE_ROOT" > /tmp/swarm-replay.json
cmp docs/research/swarm_maps.json /tmp/swarm-replay.json
python -m pytest -q scripts/astra/test_swarm_audit.py engine/tests/test_native_suite.py engine/tests/test_native_hive.py
```

[Map summaries](swarm_maps.json) contain aggregate counters only. Absent event counts are zero. The [replay](../../scripts/astra/swarm_audit.py) uses a cache-only callback and verifies all events. The [design script](../../scripts/astra/swarm_design.py) reproduces the four unadjusted tests and the power scenarios. No model replies, checkpoints or private ledgers are published.
