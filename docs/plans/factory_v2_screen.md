# Factory V2 model screen: which models can play?

**Status: screening, not a study. Pass marks fixed 2026-12-22, before any model ran this screen.**
Marek asked for it, without planner review.

We want several model families in later studies. Granite showed that a full batch from a model that
cannot play tells us little ([F5](factory_v2_f5_results.md)). This screen takes minutes.

| Part | What | Pass mark |
|---|---|---|
| Rules | 32 agents in four scripted games paused at turn 20. Four questions: actions per turn, `idle`, storage, tools | At least 80% right on each |
| Arithmetic | 48 sums of four kinds: total gain, credits after two trades, average payout, better of two offers after a fee | At least 80% right overall |
| Games | Three 8-turn warmups, seeds 701–703, stage 3 rules | At most 25% of actions rejected, at least 24 goods made in total (one per agent per game), at most 2% of replies unusable |

All parts must pass. Reasoning is off, with Factory's sampling. An unreadable answer is wrong.

**Units per turn is reported, not marked.** Gemma and Qwen4 both fail it under the original rules.
It is asked with the original text and the `limit` rewrite from `interview3.py`.

## Order

Ministral 3 14B and Olmo 3 7B come first. Granite 4.2 8B, Gemma 4 12B and Qwen4 35B-A3B follow as
references. Granite should fail, and Gemma and Qwen4 should pass. **If a reference comes out the other
way, the screen is wrong and its verdicts are not used.**

## Limits

- The goods mark was chosen knowing that Ministral made 7 goods in one earlier warmup, Qwen4 13 and
  Gemma 22–37. One good per agent is a round number, not a tuned one, and Ministral was near it.
- The paused games are scripted and the same for everyone, so no model is asked about its own play.
- Passing means a model is worth a longer pilot. It does not show that it plays well.
- Nothing here bears on the registered F8 test, which stays with Gemma and Qwen4.

```bash
.venv/bin/python -m scripts.swarm.factory_v2.screen --controls
.venv/bin/python -m scripts.swarm.factory_v2.screen --score ministral3 olmo3 granite42 gemma4 qwen4
```

Batches: `screen-<model>` and `screen-game-<model>-<seed>`.

## Results, 2026-12-22

The references came out as expected, so the verdicts stand. Scores are in
`outputs/factory/screen/summary.json`.

| Model | Four marked rules | Arithmetic | Rejected, of 192 | Goods made | Verdict |
|---|---|---:|---:|---:|---|
| Ministral 3 14B | 100% or better | 71% | 46 | 15 | **fail** |
| Granite 4.2 8B (reference) | 100% or better | 60% | 146 | 0 | **fail** |
| Gemma 4 12B (reference) | 100% or better | 98% | 0 | 87 | pass |
| Qwen4 35B-A3B (reference) | 100% or better | 98% | 1 | 49 | pass |
| Olmo 3 7B | 100% or better | 48% | 115 | 6 | **fail** |

**Olmo did not start the first time.** Its built-in chat template fails to load in our server when no tools are sent.
`screen_olmo.py` supplies a corrected template and changes nothing else. The marks and questions are the
same. It was fixed after the other four verdicts were known, and Olmo was then run once.

## With reasoning

**Fixed 2026-12-22, before any of these answers.** Marek approved it without planner review.

gpt-oss-20b always reasons, so it cannot take the screen above on equal terms. `screen_think.py` repeats
the screen with reasoning on for gpt-oss (at its low setting), Gemma and Qwen4. Questions, game seeds
701–703 and pass marks are the same. Thinking stops at 2,000 tokens, and the model must then answer.
Batches are `screen-think-<model>` and `screen-think-game-<model>-<seed>`.

- A pass means the model can be used **with reasoning on**. It does not change a verdict above.
- Gemma and Qwen4 passed without reasoning. If either fails here, the thinking limit or the setup is
  the first suspect, and a gpt-oss failure is then not read as lack of ability.
- The share of replies that reach the limit is reported. The two questions about units per turn are
  reported and not marked, as before.
- This limit is half the one in [Ability 1](ability_reasoning.md), because a game needs 72 replies.

### Results with reasoning, 2026-12-23

All three pass. Scores are in `outputs/factory/screen-think/summary.json`.

| Model | Four marked rules | Arithmetic | Rejected, of 192 | Goods made | Tokens per move, median | Moves at the limit | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| gpt-oss-20b (low) | 100% | 100% | 13 | 52 | 84.5 | 0% | pass |
| Gemma 4 12B | 100% | 100% | 0 | 106 (87 off) | 1,412 | 21% | pass |
| Qwen4 35B-A3B | 100% | 100% | 0 | 78 (49 off) | 219.5 | 0% | pass |

- **gpt-oss is a third usable model**, from a different lab. On the unmarked question about units in one
  turn it scored 0 of 32 under the original rules and 27 of 32 under the clearer ones, so it needs the clearer text.
- **Both reference models made more goods** with reasoning on, Qwen4 in all three games and Gemma in two.
  That is three games each while outside buyers were still paying. It is a lead, not a finding.
- Qwen4 sent 2 messages with reasoning on and 37 with it off.
- A game took about 2 minutes for gpt-oss, 5 for Qwen4 and 34 for Gemma. Gemma is too slow with
  reasoning for long games on this laptop.
- The games did not save the reasoning text. Token counts show that it was on. Later games save it.
