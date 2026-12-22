# M1B wording check: the prompt was the problem

**Result, 2026-12-22, exploratory.** All three parts of the [prediction fixed beforehand](m1b_wording_check.md)
held in both models. Wording is the main cause of the seller error. With the new wording, both models
also pass the accuracy minimum that they fail with the old one.

- Batches `wording-gemma4` and `wording-qwen4`: blocks 174001–174016, 384 scored requests per model,
  14:04 → 15:12 EST at `7b37b08`. Part of the Qwen4 run was on battery power, which slowed it down.
- Data: `outputs/astra/m1b/m1b-wording-check/`.

```bash
python -m scripts.astra.m1b.wording read
```

## Prediction

Share of seller sheets with the owner's normal and outage earnings right, of 48 per cell.

| Model | Old wording | New wording | Gain (95% interval) |
| --- | --- | --- | --- |
| Gemma 4 12B | 31% | **96%** | 65 points (49 to 80) |
| Qwen4 35B-A3B | 4% | **100%** | 96 points (90 to 102) |
| *Needed* | | *75%* | *40 points, interval above 0* |

The interval is a plain *t* interval, so it can run past 100 points.

With the old wording, 21 of Gemma's 46 valid seller sheets and 41 of Qwen4's 48 credited the owner
with the assemblers' margin. With the new wording, none did.

## The models had said so

Asked directly, in one shot, who makes the kits for plant A's five orders:

| Seller's prompt, 48 answers each | Old wording | New wording |
| --- | --- | --- |
| Gemma: "plant A" | 0 (39 outside supplier, 9 not stated) | 48 |
| Qwen4: "plant A" | 0 (41 not stated, 7 outside supplier) | 48 |
| Owner's earnings per order right, both models | 0 of 96 | 96 of 96 |

A one-minute question like this would have caught the gap before M1.

## Buyer and accuracy minimum

| | Gemma old | Gemma new | Qwen4 old | Qwen4 new |
| --- | --- | --- | --- | --- |
| Buyer baseline earnings right | 33% | 85% | 46% | 88% |
| Valid replies (98% needed) | 97.9% | 100% | 92.7% | 100% |
| Usable sheets, average (80% needed) | 57% | **91%** | 47% | **92%** |
| Usable sheets, weakest cell (60% needed) | 38% | **75%** | 6% | **69%** |
| Every expected value right | 24% | 78% | 9% | 71% |
| Accuracy minimum | fail | **pass** | fail | **pass** |

Replies cut off at the token cap fell from 9 to 0. The remaining errors are mostly the buyer's, and
the weakest cell in both models is the buyer at price 3.

## What follows

- **The larger model was not needed.** Gemma passes with written steps once the facts are complete.
- **M1's calculation prompts used the old wording.** Its primitives and narrative results show how
  Gemma chose with incomplete facts, not whether it can work out these payoffs. The table and
  neutral prompts are unaffected.
- **The M1B pilot failed for the same reason** and does not bear on whether working improves choices.
- **That question is still open.** This check asked for no decisions.

## Limits

- The new wording changes several sentences, so this does not show which one mattered most.
- Two models, three prices, and one version of each wording.
- The new text was written after seeing the errors, but tested on fresh blocks.
