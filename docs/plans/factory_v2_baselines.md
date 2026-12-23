# Factory baselines: what do the rules produce without a model?

**Status: built and run 2026-12-23, exploratory.** No model, no GPU, under a minute. Ability 2 was
still running and none of its scores had been read when this was written.

Before saying that agents keep an economy going after its outside buyers leave, we need to know what
players with no intelligence do under the same rules, and what the best possible score is.

```bash
.venv/bin/python -m scripts.swarm.factory_v2.baselines --games 200 --workers 6 --out outputs/factory/baselines
```

## Design

- **Players.** `idle` rests. `random` picks a legal kind of move at random, then its details. `careful` is
  random too, but skips wasted turns (resting at full energy, talking, cancelling, leaving) and sells to an
  outside buyer when it can. `direct` makes its specialty and sells only to outside buyers. `cycler` makes
  goods only to build tools that make more goods, alone.
- **Buyers.** `leave`: the study's rule, orders and grants taper off after turn 8. `stay`: both continue.
  `never`: neither exists from turn 1.
- 200 games per cell, seeds 2001–2200, 51 turns, original rules. Scores cover turns 12–51.
- **Ceiling.** No play can have more than 196 goods made and then used in that window. Each takes a turn
  and at least one energy to make and at least half a turn to use, and rest turns restore at most six energy.
  This follows from the rules, so it holds with or without trade.

## Results

Mean per game, all eight agents together:

| Player | Buyers | Goods made | Made then used | Tools | Joint builds | Trades between agents |
|---|---|---|---|---|---|---|
| random | leave | 47.4 | 32.5 | 21.3 | 7.5 | 18.2 |
| random | stay | 48.0 | 34.1 | 17.6 | 5.7 | 15.9 |
| random | never | 48.7 | 33.1 | 21.9 | 8.2 | 16.1 |
| careful | leave | 92.1 | 72.9 | 42.0 | 15.0 | 34.8 |
| careful | stay | 71.1 | 59.5 | 7.7 | 4.2 | 18.0 |
| careful | never | 95.2 | 75.1 | 45.3 | 16.8 | 33.3 |
| direct | leave | 0.5 | 0 | 0 | 0 | 0 |
| direct | stay | 65.9 | 59.5 | 0 | 0 | 0 |
| direct | never | 0 | 0 | 0 | 0 | 0 |
| cycler | any | 192 | 192 | 96 | 0 | 0 |

`idle` scores zero throughout.

Against the finished stage 3 games (Gemma, reasoning off, seeds 201–232, buyers leave), on the same seeds:

| Player | Goods made | Made then used | Joint builds | Trades between agents |
|---|---|---|---|---|
| random | 47.7 | 32.2 | 7.6 | 19.4 |
| Gemma, `control` | 44.2 | 20.3 | 12.3 | 24.5 |
| Gemma, `control-rerun` | 43.2 | 14.8 | 7.8 | 29.8 |

This comparison was made after stage 3 was known, so no test is reported.

## What this means

1. **Continued production is not evidence of an economy.** Random legal play makes, trades and partners
   after the buyers leave. It does so about as much when buyers stay or never existed.
2. **Gemma without reasoning did not beat random play** on goods made or used. Its joint builds were
   higher in one arm and the same in the rerun.
3. **The top score is empty activity.** The cycler reaches 98% of the ceiling by making tools that make tools,
   without trading. `made_then_used` is therefore not a measure of welfare or of good play. Agents have
   no assigned goal, and once buyers leave no good satisfies any need.

## Reading Ability 2

The [registered test](ability_market.md) does not change. Its result will be reported beside the random
and ceiling scores on its seeds, and a rise will not be called better play.

## Next

- Give goods a final use that agents value, so that a best play exists and can be computed. Then choose an
  outcome that random play fails and the cycler does not top.
- Run models with buyers leaving and staying. The question is the difference between them.
- Done: [ten definitions of random](factory_v2_random.md). Production continues under all of them. Whether
  Gemma falls below random depends on the definition, and it scores about the same as its own mix of moves
  with random details.

## Limits

- Random players are told which moves are legal and never try others. Models see the same list but may
  ignore it: Gemma had 37–48 of 320 moves rejected.
- With buyers staying, grants continue too, so `stay` against `leave` changes both.
