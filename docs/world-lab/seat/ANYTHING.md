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
