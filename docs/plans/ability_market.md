# Ability 2: does the closed market run differently when agents may reason?

**Status: fixed 2026-12-23, before any of these games.** Run without planner review (Marek's decision).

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
