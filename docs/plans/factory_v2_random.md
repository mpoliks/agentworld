# Factory baselines: how much does "random" matter?

**Status: design fixed 2026-12-23, before any of these games ran; results below. Exploratory.** This is task 2 in
[issue 30](https://github.com/mpoliks/agentworld/issues/30), which Roberto left open.

The [baselines](factory_v2_baselines.md) say random play keeps production going after the outside buyers
leave, and that Gemma without reasoning does not beat it. Both rest on one definition of random. Here are ten.

| Kind | What changes |
|---|---|
| `even` | Nothing: every legal kind of move is equally likely (the same rule with new random draws) |
| `moves` | Every legal move is equally likely, so kinds with more options come up more |
| `cheap`, `dear` | Prices drawn from 1–12 or 37–48, not 1–48 |
| `slips` | One move in eight is rejected and wasted, about Gemma's rate |
| `restful` | Half of all turns are rest |
| `quiet` | Never talks, cancels or leaves a partnership |
| `solo` | Never trades or partners |
| `no-tools` | Never builds, alone or with others |
| `gemma-mix` | Kinds of move weighted by how often Gemma chose them in stage 3 `control`, details random |

Same games as before: buyers leave, stay or never arrive, 200 games per cell, seeds 2001–2200, turns 12–51.

**Two questions, per kind:**
1. Does production continue? Compare goods made then used with buyers leaving against staying and never.
2. Does it score at least what Gemma did (20.3 in `control`, 14.8 in the rerun)? That comparison uses
   seeds 201–232, the seeds Gemma played.

Every kind is reported. No kind was tuned, and no test is claimed.

```bash
.venv/bin/python -m scripts.swarm.factory_v2.random_kinds --games 200 --workers 6 --out outputs/factory/random-kinds
.venv/bin/python -m scripts.swarm.factory_v2.random_kinds --first 201 --games 32 --workers 6 --out outputs/factory/random-kinds
```

## Results, 2026-12-23

Goods made, and made then used, mean per game. The first six columns are 200 games per cell.
The last is the 32 seeds Gemma played, with buyers leaving, where **Gemma scored 20.3 and 14.8**.

| Kind | Made: leave | stay | never | Used: leave | stay | never | Used on Gemma's seeds |
|---|---:|---:|---:|---:|---:|---:|---:|
| `even` | 48.0 | 47.5 | 48.9 | 32.8 | 34.2 | 34.0 | 32.5 |
| `moves` | 72.5 | 70.2 | 73.0 | 56.5 | 55.4 | 57.3 | 55.7 |
| `cheap` | 48.5 | 48.1 | 48.0 | 32.9 | 34.6 | 32.5 | 32.6 |
| `dear` | 48.5 | 47.8 | 50.2 | 33.2 | 34.4 | 35.1 | 32.7 |
| `slips` | 41.5 | 41.7 | 42.1 | 26.9 | 28.6 | 27.4 | 27.4 |
| `restful` | 27.1 | 27.9 | 27.5 | 13.3 | 14.2 | 13.5 | 13.3 |
| `quiet` | 76.3 | 76.6 | 78.7 | 58.0 | 60.0 | 60.4 | 58.3 |
| `solo` | 84.1 | 84.1 | 84.1 | 65.1 | 65.1 | 65.1 | 63.8 |
| `no-tools` | 32.0 | 41.0 | 30.5 | 0 | 9.9 | 0 | 0 |
| `gemma-mix` | 49.3 | 55.9 | 50.0 | 16.3 | 34.9 | 17.0 | 16.7 |

1. **Production always continues.** All ten kinds keep making goods after the buyers leave.
   Continued production is not evidence of an economy under any definition tried here.
2. **"Gemma does not beat random" depends on the definition.** Seven kinds score above both Gemma runs.
   `restful` and `no-tools` score below both, and `gemma-mix` falls between them.
3. **Gemma scores about what its own mix of moves scores with random details** (16.7, against 20.3 and 14.8).
   On this measure, which goods, offers and prices it picked made no clear difference.
4. **Tools carry the whole score.** Without tools nothing is used once buyers leave, by the way use is counted.
   Agents that never trade score highest of the ten, so the measure does not reward trade.
5. **Buyers leaving halves the `gemma-mix` score** (34.9 to 16.3), since that mix sells often. Most other kinds
   barely change. Whether the shock matters depends on how much a population sells to outsiders.

**For the baselines note:** its second conclusion should read "Gemma without reasoning scores below evenly
random play, and about the same as its own mix of moves with random details."

**Limits.** `gemma-mix` takes its weights from the games it is compared with, and drops kinds that are not legal
that turn, so its realised mix differs a little from Gemma's. With `stay`, grants continue as well as orders.
