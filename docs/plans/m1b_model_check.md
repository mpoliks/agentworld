# M1B model check: who can fill in the worksheet?

**Rules fixed 2026-12-22, before the 96-sheet runs.** Exploratory. Worksheets only: no decisions
are asked, so nothing here says whether working improves choices.

The [M1B pilot](m1b_pilot_results.md) failed because Gemma, with reasoning off, set the payoffs up
wrongly. This check asks whether a different setup gets them right with the same wording.

## Setups

Same facts, option order and blocks for all three. Each gets working space in one way.

| Setup | Working space | Request |
| --- | --- | --- |
| `gemma4-reasoning` | Gemma 4 12B, reasoning on | Bare worksheet |
| `qwen4-steps` | Qwen4 35B-A3B, reasoning off | Written steps |
| `qwen4-reasoning` | Qwen4 35B-A3B, reasoning on | Bare worksheet |

The pilot's Gemma results with reasoning off (53/96 with written steps, 42/96 bare) are the
reference. They used other blocks.

- **Sheets:** the six primary cells (buyer at fee 4 and seller, at prices 2, 3 and 5) in 16 fresh
  blocks, 173001–173016. That is 96 sheets per setup and 288 in all.
- **Settings:** the pilot's build, quantisation and sampling. Four slots, 8,192 context each. Caps
  are 7,000 tokens with reasoning and 2,048 without. A reply that hits its cap counts as invalid.

## Rule

The pilot's accuracy minimum is unchanged. A setup passes with at least 98% valid replies, at least
80% usable sheets on average, and at least 60% in every cell.

1. **If any setup passes,** choose the first that does, in the order of the table. That order is
   closeness to M1.
2. **If none passes,** choose none. The next step is to review the wording.

All three run whatever the first results are. There is no extension or rerun for a better score.
Roberto's stricter rule, every expected value exactly right on 75% of sheets per group and 50% at
each price, is reported alongside.

## Limits

- Passing means a model can work the payoffs out. It does not say that it will use them.
- A setup may be good enough to choose well with no worksheet. Then there is nothing left to
  improve, and the next pilot has to check for that.
- Model, quantisation, reasoning and request type vary together, so a difference between setups
  does not isolate one cause.

## Smoke test

One block (173000), six sheets per setup. Every reply must be valid, with reasoning text present
only where it was switched on. It checks format and caps, and enters no result.
