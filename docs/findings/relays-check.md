# Relays: the free check on unseen maps

1 January 2027. No model was asked. The numbers, the scripted beings and the rules are in [relays.md](../plans/relays.md).

The check was played twice, each time once on sixteen maps that nobody had seen, 50 days each:

| | Springs dry at | Maps | Result | Rules committed |
|---|---|---|---|---|
| First | 6 | 5201–5216 | passed, all six (`outputs/native/relays_check_dry_at_6.json`) | only after the maps were played |
| Second, and this is what counts | 8 | 5301–5316 | passed, all six (`outputs/native/relays_check.json`) | before, in adff607b |

After the first, Marek dropped the second pillar on [issue 55](https://github.com/mpoliks/agentworld/issues/55#issuecomment-8290114185), and springs run dry at 8 again. So a number had changed, and other maps were needed. All of these maps are
used up. What follows is the second check.

## It passed, all six

| | Asked | Found |
|---|---|---|
| 1. Nobody is lost early | 95% awake by hand on day 15, no map under 90%, no more than 10 points lost on days 1–15 | 100% on every map; at most 1.1 points |
| 2. Then it presses | on 13 of 16 maps | 16 |
| 3. It does not collapse | 40% awake by hand on day 50 on every map | 56% on the worst, 67% on average |
| 4. Machines and relays carry further | ahead on 13 of 16 maps, 1.5 times as much in the median map | day 30: **13 maps, just enough**, 3.5 times; day 50: 16 maps, 8.6 times |
| 5. Not at the cost of the others | at most 2 points fewer awake | 2 points more |
| 6. Nothing comes from nothing | the books balance | they do |

## What the ways did

Share awake, and energy of the one in the middle of the 12 who have machines (by hand: of the same 12), on days 15, 30, 40 and 50.

| | Awake | The 12 hold | From relays a day |
|---|---|---|---|
| By hand | 100, 69, 68, 67% | 10.9, 3.3, 2.2, 1.8 | 0 |
| With machines, no relays | 98, 68, 67, 66% | 5.2, 4.3, 4.4, 4.4 | 0 |
| With machines and relays | 98, 71, 71, 69% | 10.7, 9.7, 9.1, 11.5 | 18.6 |
| Everybody brings | 98, 72, 70, 68% | 6.0, 4.6, 4.5, 4.3 | 23.3 |
| Old rules, by hand | 100, 71, 68, 67% | 14.2, 4.9, 2.9, 2.1 | 0 |
| Old rules, with machines | 99, 70, 68, 66% | 5.8, 4.7, 5.0, 5.0 | 0 |

## What this means, and what it does not

- **The pressure was there before.** On day 40, 68% are awake by hand, under the old rules and under the new ones. In the first check rule 2 held on all 16 maps under the old rules as well. What the leak changes is what lies idle:
  on day 15 those who live by hand hold 10 and not 13.
- **Relays do it, and not machines alone.** With machines but without relays the 12 hold 4.4 on day 50, a little less than under the old rules. With relays it is 11.5.
- **That energy comes from outside.** Relays put 19 to 23 a day into a world whose hands gather about 50. Rule 4 says that reaching far pays. It does not say that an economy came about.
- **Nobody is displaced by pumps.** Ten good ones quadruple what machines draw, from 10.2 to 39.4 a day. Of those who live by hand 66.4% are then awake on day 50, against 66.9% without. That was so with springs dry at 6 too, and it is
  why the second pillar was dropped.
- **Relays are what is scarce.** When everybody brings, the 12 lose their lead: mixes of raw matter can be dug by hand, and with one mix a day four relays are soon served. The 12 then hold 4.3 on day 50, as they do without relays.
- **Smelting stays rare among the scripts.** Of 58 mixes in 50 days, fewer than one had anything in it that was made in fire. At the quality that the engineer usually gives a fire, a mix with one such thing takes about 17 units of digging for 24
  energy, and a raw one 8 units for 16. The amounts were kept all the same: models did build furnaces on maps 1650 and 1751, and whether they do it for relays is to be seen.

## Before a run with models

The smoke test on map 1752 has been rehearsed with scripted answers on map 801, for both prices of thinking: the run, its gate and the console read the new world (`test_the_smoke_test_runs_and_its_gate_reads_it`). The commands are in
[relays.md](../plans/relays.md). It waits for the sign-off of Marek and Roberto. The scripts know what relays are for; a run with models is the first test of whether anybody finds out.
