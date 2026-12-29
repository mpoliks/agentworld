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
