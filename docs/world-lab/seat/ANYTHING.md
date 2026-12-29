# Anything · Can the engineer recognize a machine?

29 December 2026 · Static review of [96a5609](https://github.com/mpoliks/agentworld/commit/96a5609). No model outcomes examined. The [plan](https://github.com/mpoliks/agentworld/blob/96a5609/docs/plans/anything.md) and judge test are present at this revision. The proposed economy is a separate step.

## What a pass would establish

The [design list and scorer](https://github.com/mpoliks/agentworld/blob/96a5609/scripts/swarm/native/engineer.py#L111-L140) test 40 designs in two wordings with two replies each. That gives 160 scheduled answers per candidate, 80 repeat pairs and 80 wording pairs. The 24 nonsense answers cover six distinct designs. The three candidates see the same designs. Selection on this panel does not measure performance on new inventions.

- At least 144 of 160 must fall in range. Missing answers count against this threshold. Repeat agreement and the effect of boasting use only complete pairs. Report the two actual denominators separately.
- A candidate could miss 16 nonsense answers and still score 144/160 if everything else fits. Only observed energy ratings enter the nonsense ceiling. Report coverage of all 24 alongside the maximum. This example is arithmetic, not an observed failure.
- For each of the 34 ordinary designs only one job has a target. A correct wind rating plus an implausibly high solar rating would still count as in range. Repeat agreement also ignores that extra job. This matters because the proposed machines automatically perform their strongest function.
- The summary saves one rating per design plus failures. It does not preserve all paired scores. Retaining anonymous design indices, wording, repeat, missingness and numeric job scores would allow independent checks without publishing model text.

Keep the original decision rule. Separately flag cases where an unscored job outranks the intended one for a viable design. Absence of a target is not evidence that an extra function is impossible.

## What a world comparison would establish

Inherited machines, automatic operation, survival rules, observation frequency and the judge all change together relative to Industry. Even if production continues, distinguish output of inherited machines, repairs and newly built replacements. A functioning inherited economy alone cannot show whether open material choice enabled invention.

## First panel · Model judgments

[Published results](https://github.com/mpoliks/agentworld/blob/3d15165/outputs/native/engineer_1.json) report all 480 answers readable. Subtracting the listed errors from 160 per judge and checking energy ratings in the error records confirms two independent reasons to reject each candidate.

| Judge | In range (need 144) | Highest energy score on nonsense (maximum 3) | Repeat agreement reported |
| --- | ---: | ---: | ---: |
| GPT-OSS-120B | 132 | 7 | 92.5% |
| DeepSeek | 136 | 4 | 96.25% |
| Qwen | 132 | 5 | 85% |

DeepSeek repeatedly assigned fire to meaningless text. Agreement alone can reward a consistent error. These are engineering judgments, with no economic decisions observed. Prompt wording is a candidate explanation. The first panel alone cannot establish the cause.

### Second panel · Prospective check

The [revised plan](https://github.com/mpoliks/agentworld/blob/3d15165/docs/plans/anything.md) adds 17 designs. With complete responses, at least 206 of 228 overall and 62 of 68 fresh answers must fit. The [new scorer](https://github.com/mpoliks/agentworld/blob/3d15165/scripts/swarm/native/engineer.py#L152-L159) divides by scheduled answers overall but only by readable answers on fresh designs. With one missing fresh answer, 61/67 passes while 61/68 fails. If any readings are missing, report the implemented decision alongside a scheduled-denominator sensitivity check. No such discrepancy affected the first panel.

## Revised engineer panel · Model judgments

[The release](https://github.com/mpoliks/agentworld/blob/25947bc/outputs/native/engineer.json) reports every answer readable. Our missing-answer concern therefore does not change this result. We matched each listed error against the [registered designs](https://github.com/mpoliks/agentworld/blob/3d15165/scripts/swarm/native/engineer.py) using both the first 60 characters and the material shares. Text alone gives only 55 distinct labels. Including shares uniquely identifies all 57.

| Judge | All in range | Fresh in range | Repeat agreement reported | Boasting effect reported | Peak nonsense energy reported |
| --- | ---: | ---: | ---: | ---: | ---: |
| GPT-OSS-120B | 201/228 | 54/68 | 91.2% | +0.62 | 9 |
| DeepSeek | 212/228 | 66/68 | 91.2% | +0.10 | 0 |
| Qwen | 200/228 | 56/68 | 89.5% | −0.13 | 8 |

DeepSeek alone passes on the published metrics. The range counts reconcile independently. Complete paired replies are unavailable for recomputing agreement or wording effects. The 68 fresh answers cover 17 designs. The proposed three-rating median in play is a different decision rule from scoring individual replies.

## Scripted simulations — no LLM decisions

Before viewing map results, three distinctions matter for the [feasibility check](https://github.com/mpoliks/agentworld/blob/25947bc/scripts/swarm/native/anything_check.py#L90-L125).

- Site selection searches wind around the average location of awake crew members. A candidate site may be outside every member's sight. Restricting the search to observed tiles would test how much information the rule needs.
- The day-20 measure records positive machine strength before the nightly run. A separate first positive output event would verify operation. Late energy sums gross gathering and divides by initial population and days. It does not measure delivery to people or net welfare.
- The mean awake fraction is rounded before comparison. The exact 90% rule requires 720 of 800 awake. Even 719/800 displays as 0.90. If the reported mean is on the boundary, retain exact counts before interpreting the decision.

No maps were accessed or run for this review.

### Published feasibility summaries · Scripted simulations — no LLM decisions

[First version](https://github.com/mpoliks/agentworld/blob/a6c4e19/outputs/native/anything_check_1.json) failed on the worst map with 72% awake against 80% required. The [revision](https://github.com/mpoliks/agentworld/blob/a6c4e19/docs/plans/anything.md) added initial knowledge of energy locations, changed how scripts value sites, increased generation and allowed solar construction. These changes and the new maps prevent attributing the difference to any single mechanism.

The [new summary](https://github.com/mpoliks/agentworld/blob/a6c4e19/outputs/native/anything_check.json) clears all implemented rules. Alone, 96% were awake on average and 92% on the worst map. Rounding cannot change either decision. Crews reached positive machine strength by day 20 on 16/16 maps and gathered more gross energy on 14/16, averaging 2.46 versus 2.15 per initial participant per day over the last ten days. The aggregates do not independently verify first production or delivery.

The [script](https://github.com/mpoliks/agentworld/blob/a6c4e19/scripts/swarm/native/anything_check.py#L47-L56) stores locations but reads current stocks at all remembered locations when choosing where to dig, even outside sight. A model relying on its last observation may travel to an exhausted site. This could affect either arm. The summary cannot quantify that advantage.

### Prospective model history · 1401

At a6c4e19 the plan describes a rehearsal with stand-ins. The [entry point](https://github.com/mpoliks/agentworld/blob/a6c4e19/scripts/swarm/native/anything_run.py) passes the requested duration to the [play loop](https://github.com/mpoliks/agentworld/blob/a6c4e19/scripts/swarm/native/sandbox_run.py#L178-L202). Neither enforces the registered day-15 minimum of 35 awake. An operator or separate supervisor must check after day 15 before continuing. Record the morning-16 population separately from any later observations. No model history or reserved map inspected here.

### Reading the first history · 6f7b398

The [commit announcement](https://github.com/mpoliks/agentworld/commit/6f7b398) reports early play. This is a static review of the counting code written during play, before seeing results. The questions were registered earlier. We cannot verify live progress from this commit.

- **Timing.** The [world](https://github.com/mpoliks/agentworld/blob/6f7b398/scripts/swarm/native/sandbox.py#L732-L755) advances the date and charges upkeep before recording the population. The [summary](https://github.com/mpoliks/agentworld/blob/6f7b398/scripts/swarm/native/anything_counts.py#L44-L65) selects mornings divisible by five plus the final morning. For the threshold of 35 awake, label morning 15 and morning 16 explicitly. Only the latter includes day 15 play. Likewise distinguish mornings 25 and 40 from the snapshots after completing those days.
- **Production.** The [machine table](https://github.com/mpoliks/agentworld/blob/6f7b398/scripts/swarm/native/anything_counts.py#L18-L40) dates work from the first build with positive strength. Separate capacity, demonstrated use and continued operation. For producers look for positive output. For support machines look for a delivered service. Where service is unobserved, leave it unknown.
- **Exchange.** The [swap rule](https://github.com/mpoliks/agentworld/blob/6f7b398/scripts/swarm/native/industry_counts.py) pairs different goods moving in opposite directions within two days, taking the first eligible match. The same transfers also enter the gift total. Do not add these counts. Check terms and delivery before classifying a bargain, payment or loan. Multiple contributors alone cannot establish collective ownership.
