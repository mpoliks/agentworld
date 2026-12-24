# Firm pilot on hosted models

**Status: fixed 2026-12-23, before any of these models saw a check question or a study history.** [Results](#results-2026-12-24) are at the end. This is the [firm pilot](firm_pilot.md) on eight larger models, reached through
OpenRouter instead of a local GPU. The market, questions, histories, four versions, main measures and tests are unchanged.

## Models

Each is pinned to one provider at one precision. If that provider cannot answer, the call fails; it never moves to another.

| Model | Lab | Provider | Precision | USD per million tokens, in / out |
|---|---|---|---|---|
| INTELLECT-4 | Prime Intellect | Prime Intellect | mxfp8 | 0.10 / 0.40 |
| DeepSeek V4 Flash (0731) | DeepSeek | CoreWeave | fp8 | 0.06 / 0.18 |
| Claude Haiku 5.5 | Anthropic | Anthropic | not stated | 0.10 / 0.50 |
| GLM 5.3 Flash | Z.ai | Z.ai | fp8 | 0.15 / 0.50 |
| Mistral 5 Flash | Mistral | Mistral | not stated | 0.105 / 0.30 |
| Inkling 2 Mini | Thinking Machines | Prime Intellect | fp4 | 0.06 / 0.24 |
| Nemotron 3 Super 120B | NVIDIA | DeepInfra | bf16 | 0.075 / 0.40 |
| gpt-oss-120b | OpenAI | DeepInfra | bf16 | 0.037 / 0.17 |

The lab's own service is used where OpenRouter lists one with fixed reply formats.

## Steps

1. **Check:** the second check's 80 questions and marks: at least 90% right overall and at least 14 of 16 own-account questions.
2. **Practice:** models that pass play histories 863001–863005 and must beat the random buyer's mean profit.
3. **Pilot:** **every** model that passes both plays histories 864001–864020 in all four versions.

Each model is reported separately, with its own two tests, Holm-corrected within the model. Models are never pooled. Across eight models some small p-values will
appear by chance, so one model's result is a lead to follow and not a finding about AI. Models that fail or stop are listed too.

## What differs from the laptop

- Reasoning is at "low", the only level that all eight offer. Labs mean different things by it: in the trial turns below, a reply took from about 100 tokens
  (GLM) to over 9,000 (DeepSeek).
- A reply may use up to 16,000 tokens, thinking included. On the laptop thinking stopped at 2,000, which gpt-oss often reached. A reply cut off at the limit
  is normally unreadable, so it buys nothing and is counted.
- One added line shows the reply format, because providers enforce it in different ways. Limits on numbers and note length are left out of that format,
  since some providers reject them. The market still refuses illegal orders, and notes are cut to 200 characters.
- Temperature and random seed are the provider's own, so replies cannot be reproduced exactly. Every reply is kept.

These differences mean that a hosted model and a laptop model are not a clean comparison.

## Money and faults

A run stops before any call that could take the total over **$20**. A pilot starts only if its likely cost, judged from practice, fits in what is left, in
the order of the table. A pilot that does not finish is not scored. Server faults are tried again up to five times and never counted as the agent's choice.

**Trial turns, before this plan was fixed.** Each model got one question from the first check and the opening turn of up to four histories outside the study (1–4).
At medium or high reasoning with 8,000 tokens, four of the eight ran out of room and gave no answer, so the level was lowered and the limit raised. At the
final settings 31 of 32 turns were answered; DeepSeek ran out once. These replies are not part of any result.

```bash
.venv/bin/python -m scripts.swarm.firms.hosted --smoke
.venv/bin/python -m scripts.swarm.firms.hosted --run --spend-approved
.venv/bin/python -m scripts.swarm.firms.hosted --score intellect4
```

## Results, 2026-12-24

**Check.** Seven of eight passed. gpt-oss-120b got 76 of 80 but only 13 of 16 own-account questions, so it did not play. Nemotron passed with 78 and exactly 14, GLM with 76 and 15; the others got every question right.
All seven beat random buying in practice.

**Pilot.** Five models finished. DeepSeek was stopped for cost with 31 of 80 games done, and Nemotron was not started because it did not fit the budget. Neither is scored.

Credits of profit over 30 periods, average of 20 histories. The old script made 597, a better script 662 and random buying 437.

| Model | Profit as buyer, fixed pay | Against the old script | Histories up / down | p | p, Holm | Avoidable dear units, fixed pay | Same, 20% share | Stake test, p, Holm |
|---|---|---|---|---|---|---|---|---|
| Inkling 2 Mini | 608 | +12 | 14 / 6 | 0.06 | 0.13 | 0 | 0 | 1.00 |
| Claude Haiku 5.5 | 589 | -7 | 7 / 13 | 0.16 | 0.31 | 0 | 0 | 1.00 |
| GLM 5.3 Flash | 584 | -13 | 8 / 12 | 0.08 | 0.15 | 0.3 | 0.3 | 1.00 |
| Mistral 5 Flash | 580 | -17 | 7 / 13 | 0.07 | 0.13 | 0 | 0 | 1.00 |
| INTELLECT-4 | 513 | -84 | 0 / 20 | <0.0001 | <0.0001 | 0 | 0 | 1.00 |

- **Control:** no model clearly beat the old ordering script, and INTELLECT-4 did worse in all 20 histories, although it had answered every question about the rules correctly.
- **Stake:** nothing to measure. Four of the five never bought avoidable units from the supplier that paid the buyer, and GLM did so only for a handful. The temptation was too weak to test whether a stake makes an agent more loyal.
- These are five separate pilots. A small or missing difference in 20 histories does not show that a model equals the script.
