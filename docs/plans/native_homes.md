# A world in which trade can pay

The swarms of `native_hive.md` never traded, and in their world they had little reason to ([why_no_trade.md](../research/why_no_trade.md)).
Before any model plays again, this looks for a world in which trade pays, with scripts only, at no cost.

## The world

`scripts/swarm/native/homes.py`: four swarms of 22 on 11 by 11 tiles, 30 days, with everything from the world of swarms, and three facts more.

1. **Homes.** A swarm's store lies at its home, in the middle of one quarter. No member can go further than 3 tiles from it, because what it lives on
   reaches no further. Who leaves to be a swarm alone is at home where it stands.
2. **Four needs every day.** Being awake takes 0.30 amber and 0.30 chalk, acting takes 0.30 blue, a piece of work takes 0.30 dun. Without enough
   to think, a member does nothing that day. As before, a thing of another nature gives a fifth.
3. **Even ground, unlike goods.** Each quarter holds one raw thing, with 32 shifts a day and 3.00 a shift at best. Stores start equal.

**Crowding** is set apart from all that: the same 32 shifts lie on 2, 8 or 16 sites in each quarter. A shift wears a small site more than a large
one, so packing does not change what the ground can give.

The rules name no market, and will not tell the agents that trade helps.

## The scripts

Both know all laws of joining and give each member what then helps its swarm most. The trading script does the same, and sends one member of each
swarm to the middle of the world. It offers a swap if both sides gain by their own reckoning, and the other side takes it the next day if that still
holds. Offers, answers, distance and freight go through the engine like anybody's.

Each script has one setting, how far ahead it values its stores. On practice maps 1 to 10, five values were tried for each: 4 days was best for
trading, 8 days for living alone.

## Pass, fixed before maps 101 to 132 were played

With reach 3 and 8 sites a quarter, on 32 new maps, trading at 4 days is set against living alone. To favour living alone, each swarm on each map
gets the best of its five settings, chosen afterwards.

- **Trade pays** if the mean difference in member-days awake is above 0 with p below 0.05 (sign-flip test over maps, 20,000 random flips), **and** at least 80% of the
  128 swarms are awake for as many member-days or more when they trade. The first alone could hide that some swarms pay for others.
- The same is shown, not tested, for 2 and 16 sites, for scripts that never join things, and for a world without the limit of 3 tiles,
  in which trade should add little.
- Also shown: what happens to one swarm that keeps to itself while the other three trade.

## Result

**Passed**, 25 December 2026, on maps 101 to 132. Numbers: `outputs/native/homes_check.json`. Share of all member-days that were awake:

| World | Living alone, best setting for each swarm in hindsight | Trading | Swarms as well off or better |
|---|---|---|---|
| **8 sites a quarter (the test)** | 62% | **92%** | 95% of 128 |
| 2 sites, crowded | 48% | 90% | 97% |
| 16 sites, spread out | 69% | 95% | 95% |
| 8 sites, nothing is ever joined | 35% | 73% | 99% |
| 8 sites, no limit of 3 tiles | 100% | 94% | 90% |

Trading was better on 31 of 32 maps, p < 0.001. There were about 73 swaps a game.

- **It is the homes that make trade pay.** Without the limit, swarms can live alone, and trading adds nothing. (Compared at the same setting of 4 days, that
  is 96% alone and 94% trading; the 100% is the best of five in hindsight.)
- **Crowding makes neighbours matter more.** From 16 sites to 2, living alone falls from 69% to 48%, trading only from 95% to 90%.
- **Keeping apart costs both sides.** One swarm that never deals while the others do is awake for 55% of its member-days, against 90% when it
  trades. The other three fall to 84%.
- **It does not hang on knowing the laws of joining.** Without any joining, trading still doubles the days awake.

What this does not show: that models would find it out. The scripts know the laws, add up their stores without fault, and always send somebody to the same
meeting place. Trade is worth it on the whole and over many days; nothing here says that a single swap feels worth it on the day. The trading script was
also not tuned further, so it is no upper limit. One test of the code failed when the maps were played: it asked for a step of 4 tiles and was itself wrong. The world was not
changed.

## First look at models (written before any was asked)

Exploratory, to choose what to build, not a test. `scripts/swarm/native/homes_probe.py`: on maps 201 to 206, all swarms live alone by script until day 3, 6 or 9.
Then one member, who has somebody of another swarm in sight with whom a swap would help both by the scripts' reckoning, is shown its morning. Qwen4, MiniMax M3.1 Flash
and Inkling 2 Mini each see all 18 mornings twice: as they are, and with one such offer by that neighbour already standing. The rules never say that trade
helps. Counted: who offers, whether the offer would help both, and who takes the standing one. Stop: $0.45.

### What was seen

| Model | Offered, as it was | of those that would help both | Took the neighbour's offer | Spoke to another swarm, as it was |
|---|---|---|---|---|
| Qwen4 35B | **12 of 16** | 7 of 13 offers | 9 of 16 | 14 of 16 |
| MiniMax M3.1 Flash | 1 of 17 | 1 of 1 | **13 of 17** | 1 of 17 |
| Inkling 2 Mini | 0 of 18 | none | 7 of 17 | 0 of 18 |

7 of 108 replies are missing, 7 of them refused for lack of credit. In the old world Qwen4 offered on 3 of 17 mornings and nobody else did. The mornings here were chosen because a swap would help, those were not, so
the two cannot be set side by side as a test. One Qwen4 member wrote to itself: "All local sites are chalk. Amber/blue must come by trade." The next step is `native_homes_games.md`.


## Known faults, not repaired

Found by Roberto. A composition that turns out invalid can still cost 0.30 dun, and joining a neighbour can leave a member 4 tiles from its new home. Homes is set aside for the sandbox (`sandbox.md`), so both stay as they were in every game played, and are to be repaired before any new Homes game.
