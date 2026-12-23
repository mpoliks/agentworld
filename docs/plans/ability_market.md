# Ability 2: does the closed market run differently when agents may reason?

**Status: fixed 2026-12-23, before any of these games. Done 2026-12-23; [results](#results-2026-12-23) below.** Run without planner review (Marek's decision).

[Ability 1](ability_reasoning.md) showed that reasoning off was holding both models back on single
questions, and [the screen](factory_v2_screen.md) that they can play with it on. The Factory results so
far all come from agents that could not reason. This asks whether one of them, the closed market of
stage 3, looks different when they can.

## Design

- **Game:** the stage 3 control, unchanged: eight agents, eight warmup turns, outside orders tapering from
  turn 9, and turns to 51. The original rules text is kept, so the games compare with stage 3.
- **Two modes per seed:** reasoning off and on. Prompts, request seeds, sampling and server are the same.
  With it on, thinking stops at 2,000 tokens. The games separate from turn 1, because the agents do.
- **Main model:** Qwen4, seeds 901–908, 16 games. Pairs run together, off then on.
- **Also:** gpt-oss-20b on the same seeds, reasoning on (it has no off). It is described, not tested.
- Batches: `ability-market-<model>-<mode>-<seed>`. Every reply's reasoning is saved.

## Outcomes

- **Primary:** goods made after the orders stop and then used, per game (`made_then_used`, post window).
  Exact two-sided paired sign-flip test over the eight seeds, at 0.05.
- **Described only:** goods made, by window as well; tools built and used; trades between agents; joint
  builds; idle turns, and idle turns where making was possible; rejected moves; messages.

| Result | Reading |
|---|---|
| Difference, p < 0.05 | Whether agents can reason changes this market. Stage 3-type results hold only for agents that cannot |
| No difference | Either reasoning matters little here or eight pairs are too few. The spread between seeds is large: 0 to 73 for Gemma in stage 3 |

> **Fix, 2026-12-23, before any turn was saved.** The first launch sent Qwen4 an effort setting with
> reasoning off, which its template refuses. The setting is now sent only with reasoning on.

If a game fails it is resumed. The test is reported only with all eight pairs.

## Limits

- **More production is not better play.** With outside buyers gone, goods only become tools or are traded,
  so stopping can be sensible. The computed best play is still to be built.
- One model, one set of rules, eight pairs: enough for a large effect only.
- The original rules text is misread more often with reasoning off. Part of any difference may be that.

## Results, 2026-12-23

All 24 games finished and every reply was usable. Scores are in `outputs/factory/ability-market/summary.json`.

**Registered test: Qwen4 made fewer goods that were then used with reasoning on, 1.4 against 9.4 per game**
(lower in 7 of 8 pairs, p = 0.016). By the rule above, whether agents can reason changes this market.

Mean per game, turns 12–51. Only the first row is tested, and only for Qwen4.

| | Qwen4, off | Qwen4, on | gpt-oss, on |
|---|---:|---:|---:|
| **Made, then used** | **9.4** | **1.4** | 28.8 |
| Goods made | 26.9 | 27.0 | 41.6 |
| Tools built | 8.6 | 4.0 | 19.3 |
| Trades between agents | 20.9 | 2.9 | 43.1 |
| Joint builds | 3.9 | 0.4 | 1.4 |
| Rejected moves | 2.9 | 0.1 | 25.9 |
| Messages | 106.9 | 153.4 | 2.9 |
| Offers to buy, all eight games | 141 | 3 | 309 |

On the same seeds, [scripted players](factory_v2_baselines.md) average 32.6 (random), 68.0 (careful) and
192 (cycler). The most the rules allow is 196.

### What seems to have happened (looked at afterwards, not tested)

- **Qwen4 with reasoning: everyone sells and nobody buys.** Storage was full on 36% of agent turns in turns 12–21
  and more than 90% after that. Goods made fell from 20.9 per game in turns 12–21 to 1.5 in turns 42–51. Agents kept posting offers to sell,
  undercutting each other and advertising. In a small sample of saved reasoning, they noticed that storage was full
  and lowered prices, but rarely considered buying.
- **gpt-oss with reasoning did not lock up.** It bought, built tools and kept storage clear (full on at most 3% of
  turns) to the end, with almost no messages.
- So reasoning does not have one effect on this market. The two models also differ in many other ways, and gpt-oss
  has no reasoning-off games to compare with.

### What it does not show

- **Not that reasoning makes agents worse.** Once buyers leave, goods have no final use here, so stopping can be
  sensible. Qwen4's rejected moves nearly vanished with reasoning on.
- **Not that gpt-oss runs a good economy.** It scores slightly below evenly random play on this measure.
- One set of rules and eight seeds. This measure also [rewards empty activity](factory_v2_baselines.md).

**Next:** no more large runs of this market. Use a game where goods have a purpose, and report models separately.

```bash
.venv/bin/python -m scripts.swarm.factory_v2.ability_market --score qwen4 gptoss
.venv/bin/python -m scripts.swarm.factory_v2.ability_market_moves
```
