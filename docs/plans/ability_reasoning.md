# Ability 1: are we handicapping the agents by switching reasoning off?

**Status: fixed 2026-12-22, before any answer to these questions.** Marek approved it without planner
review.

Every study so far ran with reasoning off. Gemma then ignored prices in
[M1](m1_corrected2_results.md), and both Gemma and Qwen4 misread one Factory rule. Before drawing
conclusions about agent markets, we need to know how much of this is our setting.

## Design

Each model answers the same requests twice, with reasoning off and on. Prompt, seed, sampling and
server are the same. With reasoning on, a reply may use 5,000 tokens.

| Part | Questions | Per mode |
|---|---|---:|
| Prices | M1 corrected, primitives, profit instruction: buyer and seller, at 2, 3 and 5, a choice and the payoff of every option. 24 new blocks, 179001–179024 | 288 |
| Rules | Units per turn, and units over three turns, under the **original** rules text. 32 agents in scripted games | 64 |

Each model first answers eight check questions (block 179000). It goes on only if reasoning switches
on and off as asked and every answer can be read.

> **Amendment, 2026-12-22, before any test answer from either model.** Gemma failed the check: three of
> its four reasoning replies were still thinking at 5,000 tokens. The fourth gave all four payoffs
> correctly. Thinking now stops at 4,000 tokens, where the server adds "I have run out of time to think,
> so I will answer now." and the model must answer. This applies to both models, in fresh batches
> (`reasoning2-<model>`). Questions, seeds and pass marks are unchanged. Qwen4 had started loading and had
> answered nothing. The number of replies that reach the limit is reported, because a failure with many
> of them may mean too little time and not too little ability.

## Pass marks, unchanged

- **Prices:** M1's rule. All three simultaneous lower bounds above +0.20.
- **Rules:** at least 90% right on both questions.

A reply that is cut off or cannot be read counts as wrong.

| With reasoning on | Reading |
|---|---|
| Passes where reasoning off fails | Our setting was holding this model back. Use reasoning in later studies, and do not read earlier failures as economic |
| Improves but does not pass | Partly the setting. Try a calculator and a stronger model |
| No better | Reasoning is not the problem. Go to a stronger model |

The number of choices that became right, less those that became wrong, is reported with an exact
sign test. It is descriptive: the 24 blocks repeat three fixed cases.

## Limits

- 24 blocks, against 96 in M1. A model that always chose well would still pass easily, but one that is
  right most of the time might not.
- Two small models on three price cases and two rule questions. It says nothing yet about markets.
