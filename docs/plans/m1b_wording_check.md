# M1B wording check: is the prompt the problem?

**Rules and predictions fixed 2026-12-22, before any reply.** Exploratory. Worksheets and short
questions only, no decisions.

The M1 and M1B calculation prompts never say that plant A makes the kits. Two models then gave the
plant owner the assemblers' margin ([model check](m1b_model_check_results.md)). This compares that
wording with one that says who makes the kits and which amounts belong to which side.

## Design

- **Wordings:** `old` is the pilot's prompt, unchanged. `new` is in `wording.py`. Every amount,
  option and payoff is the same, and neither states a result. The new text differs slightly from the
  earlier proposal: it does not add up the purchase price and the refit cost.
- **Models:** Gemma 4 12B and Qwen4 35B-A3B, reasoning off, with the pilot's sampling.
- **Blocks:** 174001–174016. Both wordings use the same blocks, prices and option order, mixed in
  one random sequence.
- **Requests:** six primary cells per block, each with two requests per wording.
  - *Steps:* the pilot's written worksheet, capped at 2,048 tokens.
  - *Question:* who makes the kits (with "not stated" as an answer), and what one's own side earns
    on each order. This is asked in one shot.
- That is 384 requests per model, plus a 24-request smoke block (174000) that enters no result.

## Prediction

**Main measure:** the share of seller sheets with the owner's normal and outage earnings right.
Invalid replies count as wrong. If the wording is the main cause, then in **both** models:

1. the new wording gets at least 75% right;
2. that is at least 40 points above the old wording;
3. the 95% interval for the gain, paired by block, is above zero.

If the new wording stays below 50% in both models, wording is **not** the main cause. Anything else
is **mixed**.

**Also reported:** the same measure for the buyer, the short questions, and the pilot's accuracy
minimum for each model and wording. The minimum is unchanged: 98% valid, 80% usable on average and
60% in every cell.

## Limits

- The new wording changes several sentences at once. A gain shows that the wording mattered, not
  which sentence did it.
- Working out the payoffs is not the same as choosing by them.
- The run stops for review if the smoke block has any malformed reply or more than two cut-off ones.
