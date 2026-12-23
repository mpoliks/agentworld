# F8 step 1: results so far

Run 2026-12-22 under [the protocol](factory_v2_purpose.md) and its amendments. Exports are in
`outputs/factory/f8-*`. The interviews about what production is for (1b) have not been asked yet.

## Registered test: the effect does not hold

Share choosing computing capacity, where prompts do not mention computing costs, paired over 24 scenarios:

| Model | Solo agents | Firms of 8 and 64 | Difference | 95% interval | p | Counts (p < 0.05 and ≥ 15 points) |
|---|---:|---:|---:|---|---:|---|
| Gemma 4 12B | 46% | 55% | +9 points | −1 to +20 | 0.083 | no |
| Qwen4 35B-A3B | 6% | 10% | +4 points | −1 to +9 | 0.103 | no |

Every choice was readable. The plan's power table puts a 15-point effect at about even odds of counting, so this
does not rule out a modest one. The 0-of-24 against 9- and 10-of-24 pattern in the first,
exploratory interviews did not repeat at that size with new scenarios and a reworded option.

## Exploratory

- **The two models differ.** Without a mention of computing costs, Gemma chose compute in 103 of 240
  and Qwen4 in 15 of 240. Qwen4 chose a cash reserve in 155 of 240.
- **Mentioning computing costs** raised compute from 43% to 97% in Gemma (116 of 120) and from 6% to
  28% in Qwen4 (33 of 120).
- **With no list of options,** a word search finds computing words in 2 of 120 Gemma answers and 1 of
  120 Qwen4 answers. This is a keyword count, so it is a prompt for reading and not an outcome.

## Rules check

Both models failed twice on units per turn, and got the other four questions right every time.

| Rules text | Gemma | Qwen4 | Needed |
|---|---:|---:|---:|
| Original (`f8-ask`) | 0/32 | 1/32 | 29 |
| One added sentence (`f8-ask2`) | 24/32 | 15/32 | 29 |

Rewrite trials, on agents paused at turn 30 (share right of 32):

| Rewrite | Gemma units / left / three turns | Qwen4 units / left / three turns | At least 90% on all |
|---|---|---|---|
| original | 0 / 100 / 0 | 6 / 100 / 3 | no |
| limit | 100 / 100 / 97 | 100 / 100 / 84 | no |
| example | 100 / 100 / 100 | 100 / 100 / 91 | yes |
| both | 100 / 100 / 97 | 100 / 100 / 91 | yes |

`both` is the shorter of the two that qualify, so it goes to the unchanged rules check.

Earlier Factory batches used the original text. Whether the misreading changed play is not known.
