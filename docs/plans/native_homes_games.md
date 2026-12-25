# Will they come to trade by themselves?

Fixed before any of these games was played. The world and the scripts that show trade can pay in it: `native_homes.md`.

## Why now

Shown single mornings of that world, without a word that trade helps, Qwen4 offered a swap on 12 of 16, MiniMax on 1 of 17, Inkling on 0 of 18. When a neighbour's fair offer
stood open, they took it on 9 of 16, 13 of 17 and 7 of 17. (7 of 108 replies are missing, 7 of them refused for lack of credit; `outputs/native/homes_probe.json`.) Those were mornings
prepared by a script. Here they live the whole time.

## Design

- **Four worlds on each of six maps** (seeds 301 to 306), 24 games: members bound to within 3 tiles of **home**, or **free** to go anywhere (10 tiles); and the same 16 shifts a day of
  each quarter on **2 sites** or on **8**.
- 4 swarms of 12, 20 days, 16.00 of each raw thing to start. In every swarm, members 1, 4, 7, 10 are Qwen4 35B, 2, 5, 8, 11 MiniMax M3.1 Flash, 3, 6, 9, 12 Inkling 2 Mini. So each swarm has some who
  tend to offer and some who tend to accept.
- Thinking is charged by tokens, set against what is usual for each model.
- The rules state the facts, homes included. They do not say that trade helps, and name no money, market, price or role.
- Scripts in this smaller world, on 16 practice maps, share of member-days awake: with homes, alone 0.58 (2 sites) and 0.74 (8), trading 0.83 and 0.87; free, alone 0.92 and 1.00, trading
  0.88 and 0.87. So trade pays with homes and does not when free.

## Tests

The unit is the map. Exact two-sided sign-flip tests over six maps; the smallest possible p is 0.031, so only a difference in the same direction on all six can pass.

1. **Main:** settled swaps in a game, homes minus free, averaged over 2 and 8 sites. If p is below 0.05 and the mean above 0, we say that they trade more where trade pays.
2. **Second:** settled swaps with homes, 2 sites minus 8. Reported with its p, and called a lead even if below 0.05.
3. **Described only:** member-days awake of the first members; offers; swaps that leave both sides better covered by the scripts' reckoning; gifts, slips, talk, marks, guards, force, leaving, births; and who
   offers and who takes, by model.

Then the logs are read for prices, standing deals, credit, anything used as money, and agreements. What is found there is a lead, with its place in the log.

## Faults and money

A game that is cut off goes on from its last saved morning. An unreadable reply is a day on which that member does nothing, and is counted. No map is dropped or replaced for how it came
out; if money ends the study early, it is scored only when the rest has been played. Expected $11 to $15; the runner stops before $18.

## Changed after a false start, before any other game

The games were started on 25 December with 16.00 of each raw thing, about four days of living, and stopped after a few minutes and $0.53: in all nine games begun, swarms were falling asleep by day 3 or 4, before
trade could matter. On day 1 most members of Qwen4 and MiniMax had the same idea without knowing of each other, joined raw things, and together used up nearly all the amber or blue of
their swarm, which they needed to wake and think. No swap was seen where we looked. **A swarm of members who think alike and act at once can starve itself in a morning**; that is a lead worth a study of its own.

So that the question about trade can be asked at all:

- **30.00 of each raw thing** to start. Nothing else in the world or the rules is changed; the members are not warned. By script on 16 practice maps, with homes, alone 0.92 (2 sites) and 0.96 (8), trading 0.99 and 1.00, better on 15 and 14 maps;
  free, alone and trading all 1.00, trading better on 3 and 0. The gain from trade is smaller, so days awake will say less than swaps do.
- **New maps, 311 to 316.** Maps 301 to 303 are spent and count for nothing.
- **A pilot first**: map 202, near-2 and free-2, 8 days. The 24 games start only if at least half of the first members are awake on day 8 in each. The pilot's swaps are not used to decide.
- The tests stay as they were.
