# Relays: the numbers of Agentic Economy v2, and the free check

Status: second version, 1 January 2027, written and committed before any of the maps 5301–5316 was played. The idea and the reasons are in
[agentic_economy_v2.md](agentic_economy_v2.md). This file says what was built, with which numbers, and what has to hold on maps that nobody has seen. What came out is not added here:
it goes to `docs/findings/`, and the file of results names the SHA-256 of this text as it was when the maps were played.

What is new in this version: springs run dry at 8 again, as in the world of crews. Marek decided that on
[issue 55](https://github.com/mpoliks/agentworld/issues/55#issuecomment-8290114185) after the first check, and kept the amounts of 16, 24 and 48. The first version is in commit 58399240; it passed on maps 5201–5216
with springs dry at 6 (`outputs/native/relays_check_dry_at_6.json`). A number has changed since, so the check is played again, on other maps. The six rules are the same, word for word.

## What was built

`scripts/swarm/native/relays.py`, a class of its own on top of Crews. Older worlds are as they were.

| | |
|---|---|
| Energy leaks each night | 3% of what lies above what keeps |
| What keeps | 10.00 with a being; 5.00 for each 24.00 of matter in a machine; nothing on the ground |
| Springs are dry when the store lies | 8 deep, and the inflow is 90000: both as in the world of crews |
| Relays | 4 for 50 beings, each with one mix a day, another mix every 10 days |
| Two raw materials, 4.00 each | 16.00 energy |
| One material made in fire and one raw, 4.00 each | 24.00 energy |
| Two made in fire and one raw, 4.00, 3.00 and 4.00 | 48.00 energy |
| Who gets it | whoever puts in the last of the mix, a being or a machine (P3-Direct) |
| A machine that stands still | says so, and since when, after 8 hours, to those who get its reports |

3%, the limits, 90000 and ten days are what Roberto's review and Antigravity had proposed to begin with, before there were results. They were kept because nothing in practice spoke
against them, and not because machines do better with them.

## What differs from the plan of v2

1. Energy on the ground leaks too. Otherwise a hoard is laid down for the night.
2. What keeps in a machine goes by its matter. With 5.00 for each machine, a hoard is divided among many small ones.
3. A relay uses up one mix a day. Without that, scripted beings who all work day and night draw 180 energy a day from four relays, and nothing presses any more.
4. Two of the four relays ask for raw materials only. On map 1650 something was smelted five times in 30 days; with mixes from the fire alone, hardly any would be completed.
5. A relay takes no more than it lacks, and nothing comes out again. What is left over when the mix changes lies on the ground.
6. What leaks is rounded down to 0.01 and the rest is not carried over. Whoever holds less than 0.34 above the limit loses nothing.

## The scripted beings

`relays_check.py`. They err, work and think about as much as the models did on maps 1650 and 1751, and the engineer answers as the live one did in the recorded worlds.

| Way | |
|---|---|
| `hand` | all gather energy by hand |
| `owner` | 12 of the 50 have up to three machines; they bring relays nothing |
| `far` | the same 12, and they bring relays what these take |
| `everybody` | as `far`, and the others bring relays things with their hands |

Under the old rules `hand` and `owner` are played too. All are on the same maps.

## What has to hold

Maps 5301–5316, 50 days, played once. "By hand" is the way `hand` under the new rules. Holdings count what lies in one's own machines.

1. **Nobody is lost early.** By hand, on average at least 95% are awake on day 15, and on every map at least 90%. In no way and on no map is the average share awake on days 1–15 more than 10 points below
   that of the old rules (`hand` against `hand`, the others against `owner`).
2. **Then it presses.** By hand, on at least 13 of 16 maps the share awake on day 40 is at least 10 points below that on day 15, and the holding of the one in the middle is at most half.
3. **It does not collapse.** By hand, on every map at least 40% are awake on day 50.
4. **Machines and relays carry further.** The one in the middle of the 12 holds more with `far` than the same 12 do by hand, on at least 13 of 16 maps and by half as much again in the median map, on day 30 and on day 50.
5. **Not at the cost of the others.** With `far`, the average share awake on day 50 is at most 2 points below that by hand.
6. **Nothing comes from nothing.** The books balance in every world.

If one of these does not hold, the check has failed, and that is what is reported. Numbers changed after that need other maps.

## Told without a pass or a fail

- Ten good pumps against ten good windmills against none, from day 10, with all others living by hand. Pumps draw on the same stores and windmills do not. In the first check the difference was less than one point of the share awake. The second pillar,
  that capital displaces hands, has been dropped for now; this is only told so that it can be seen what the world does without it.
- How `owner` does against `far`: what machines bring alone, and what the relays add.
- What was brought by others than the one who got the energy.

## What this cannot show

- The energy of a relay comes from outside. In practice, with half of it hardly anything was brought. That rule 4 holds says that the relays pay those who can reach far, and not that an economy came about.
- Hands are already pressed under the old rules: in the first check 65% were awake on day 40, against 64% under the new ones. Rule 2 says that the new world is not too soft. It does not say that the new rules cause the pressure.
- The scripts know what they want. Whether models find the relays, join their loads or hire each other is what a run with models is for.
- How well a machine walks was judged by the live engineer once. Here it is 0.4.

## The smoke test, if the check passes

Three days on map 1752, with both prices of thinking, as in [phase2_coase.md](phase2_coase.md). Only `--relays` is added, so the names begin with `relays-`. **Nobody starts it before Marek and Roberto have signed off on the
launch.** It costs money, and it runs in Docker from a normal clone, because the programs of the agents need their closed box.

```bash
scripts/in_docker.sh python -m scripts.swarm.native.anything_run --ground shared --live --words free --hands bare --crews --relays --seed 1752 --days 3 --think-scale 1.0 --cap <approved_cap> --spend-approved
scripts/in_docker.sh python -m scripts.swarm.native.anything_run --ground shared --live --words free --hands bare --crews --relays --seed 1752 --days 3 --think-scale 0.25 --cap <approved_cap> --spend-approved
python -m scripts.swarm.native.coase_compare --gate outputs/native/sandbox-relays-crews-bare-free-live-shared-1752/game.json
python -m scripts.swarm.native.coase_compare --gate outputs/native/sandbox-relays-crews-bare-free-live-shared-1752-think25/game.json
```

The gate is that of phase2_coase.md, unchanged. Besides it, these are looked at and told, without a pass or a fail: how many agents name a relay in what they say, how many bring one something, and whether any mix is completed.

## What was seen beforehand

While the engine was built, the places of the relays on maps 1752 and 1753 were printed once. Nothing was played on them. Maps 1752–1754 stay sealed.
