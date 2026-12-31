# Digging by hand is a living and no fortune, and nothing counts heads

Begun on 31 December 2026, after [map 1600](free_words.md#map-1600-to-day-30). No model has lived there yet. Marek asked for digging to pay less, and for no rule that ties what something is worth to how many take part.

## Why

On map 1600 three beings dug energy at their springs for thirty days, bought and sold nothing for energy, and ended among the richest. The five who dug most laid by 4.4 energy a day each. All fifty together got 2,887 energy by hand and 616 out of machines. While that is so, an absence of firms says more about the ground than about those who live on it.

## What changes

1. **A piece of digging energy by hand brings at most 1.80, in any hands.** It was 3.00 in practised hands and 1.80 in unused ones. So nobody gets less than a beginner always did, and practice adds nothing. Digging matter stays as it was.
2. **No amount depends on how many are there.** One rule did: a machine that helps those near it (to go further, to stay awake, to build) split its help by the number of beings around it, and by three if there were fewer. One being alone got a third of what the machine could do. Now a machine has help for three pieces of work a day for each 24 of matter in it, and whoever comes first gets it whole.
3. What a machine made for the purpose gathers from a spring, up to 9.00 for a piece of work, was true before but stood nowhere. Now the rules say it.

It is a world of its own (`scripts/swarm/native/bare_hands.py`, `--words free --hands bare`). Worlds that are running or finished are not touched.

What still grows with the number of beings is the land at the very start: a world for 200 has four times the ground of one for 50. After that no rule looks at it.

## Two ways that were tried and left

With scripts, on practice maps between 801 and 812:

- **Springs that give less.** With half the flow, those awake on day 100 fell from 84% to 70%. That is hunger, and not a reason to do something else.
- **Hands at half or a third for everybody.** Those who have least live from what unused hands get, and would have run out first.

## What it would have done on map 1600

Every piece of digging replayed with the new amount, all else alike. The five who dug most would have laid by between 1.9 and 2.9 a day and not 4.4: the first if places had been as empty as they were, the second if always full. The twenty who dug least would have got 174 and not 196. By hand all would have got 64 a day, machines brought 42 at the end, and all need about 83.

## The free check, and its rules

Written down before it is run on its maps. Scripted beings only, 50 on each of 16 maps that nobody has looked at (4001 to 4016), 100 days, `scripts/swarm/native/bare_check.py`. Every being is on its own: it knows the ground around it, tells nobody and shares nothing. **No rule asks how many do something together.**

1. **By hand less is laid by.** The best tenth of those who only dig lay by less than under the old rule, after 30 days and after 100, on at least 12 of 16 maps.
2. **But it is still a living.** Those awake on day 100 are at most 3 points of a hundred fewer than under the old rule, and at least half on every map.
3. **A machine of one's own stands up better against hands.** One being that builds a pump at its spring, compared with the same being that only digs: the difference is better than under the old rule on at least 12 of 16 maps.

And the tests must show that a piece of work, a machine's help and a machine's night bring the same whether nobody else is there, or 1, 7 or 40.

Rule 3 does not ask that a machine beats hands. On the practice maps it does not: a small pump of one's own was 43 energy worse than hands after 100 days, and is now 6 worse. Why is below.

### What came out

Run once, on 31 December 2026, after the rules above were published in `9361772`. All three rules hold (`outputs/native/bare_check.json`).

| Scripted beings, 16 maps | Old rule | New rule |
|---|---|---|
| Laid by after 30 days, the best tenth | 85 | 70 |
| after 100 days, the best tenth | 180 | 163 |
| after 100 days, the one in the middle | 66 | 42 |
| Awake on day 100 | 85% | 90% |
| A pump of one's own against one's own hands, after 100 days | 47 worse | 4 better |
| Maps on which the pump is better | 0 of 16 | 9 of 16 |

- **For one being alone, a small machine is now about as good as hands.** It was clearly worse.
- **The fortunes shrink less than hoped.** In the long run the best tenth lose 9% and the one in the middle 37%. Who has a good spring to itself leaves more in it with each piece of digging and digs it the next time. Over a hundred days what counts is how much flows, and who gets to it. The replay of map 1600 shows a stronger effect, because it covers the first thirty days, when there is still much to be had, and beings who dug nearly all day.

## What is left open: the depth

**The earlier check of this ground did ask for numbers.** [Its rule 2](shared_ground.md#the-free-check-and-its-rules) let no model in unless crews of eight got more than eight on their own. No rule of the world counts heads for that. But the depth at which the energy lies was set so that "what one being can carry together is soon too little": a machine reaches one deep for each 24 of matter, and the energy soon lies three deep. On the practice maps a being that builds a well alone ends with next to nothing, because it runs out of energy before the well reaches anything.

If 24 of matter reached three deep, a lone builder would about break even with hands; at two deep it would still be some 20 energy worse after 100 days, against 67 to 88 now. But those wells take from the springs that their neighbours live on: with six of them on a map, those awake on day 100 fell from 84% to about 70%, in the worst case to 58%. This is a choice and not a repair, so it is not made here.
