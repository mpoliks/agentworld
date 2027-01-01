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

## Study protocol & pre-registered v2 scorecard (locked 31 December 2026)

*The scorecard was corrected on the same day, before any world of 1701 to 1703 had been played. What was wrong and what changed stands under [Correction of the scorecard](#correction-of-the-scorecard-31-december-2026-before-any-world-of-1701-to-1703-has-been-played) at the end.*

Compute pivots from `1601–1603` (`free_words`, closed as diagnostic pilots) to `bare_hands` for the confirmatory study targeted at a defensible empirical report / methods preprint.

### 1. Pre-run gate (before any model spends a dollar)

1. **Freeze the depth rule once.** Decide jointly with Roberto (`ws/H6-world-lab`) whether to keep the current `1 deep per 24 matter` (preserving the scale advantage of shared deep wells) or change it to `2` or `3 deep per 24 matter`. If changed, re-run `bare_check.py` on held-out maps and commit before launching models. **No rule or wording changes mid-study.**
2. **Freeze the panel & seeds.** Run maps `1701`, `1702`, `1703` (`--ground shared --live --words free --hands bare --people 200`, 100 days) on the committed SHA:

```bash
scripts/in_docker.sh python -m scripts.swarm.native.anything_run \
  --ground shared --live --words free --hands bare --people 200 \
  --seed 1701 --days 100 --cap NUMBER --spend-approved
```

3. **3-day sanity check.** After day 3 of `1701`, verify unread rate `< 5%`, zero book-audit failures, and `cost_ledger.json` populating cleanly. Only technical failures stop a run.
4. **Matched comparison arm.** Once `1701–1703` finish, decide whether to run the matched `--ground apart` (or `free_words`) control on the same seeds before making any causal claim about rivalry vs. bare hands.

### 2. Primary outcomes: institutional scorecard (`institutions_v2.py`, revision 2)

Every world is scored with `python -m scripts.swarm.native.institutions_v2 <record>`. Two kinds of numbers stand in it and are never added up. **Things that changed hands** are facts of the world. **Mentions** are texts in which somebody used certain words. A mention is a place to look, not proof of an institution.

How many beings take part is described and never valued. Nothing needs two or more of them to count, except in Roberto's strict rule, which is theirs and carries their name.

1. **Continuity.** (a) Every new machine that worked and lost its maker or anybody who put matter in, with one contributor or with many: did it go on, who drew from it, did somebody new take it over (matter added, a lock opened, the program or its description rewritten). (b) Roberto's strict rule from `GROUND.md`, clause by clause, with its whole funnel. Where no well could be tested the result is undefined and not zero.
2. **Firms.** New machines, productive ones, and what they brought up, by number of contributors. Who took the energy out of them: the maker, others who put matter in, or beings who put nothing in. Locks opened by others. Swaps of matter for energy, with those that woke a sleeper counted apart. Prices of plain deals. Pairs that dealt on more than one day. Makers of productive machines who bought matter, by number of suppliers. Goods that one being got from another and handed on to a third.
3. **Credit.** Pairs of beings between whom a debt is spoken of. Plain claims of the form "A owes B so much", and how much went from A to B afterwards: all of it, a part, only something else, nothing. Handovers that the giver called the payment of a debt. Mentions of set-off and deposits.
4. **Lift.** Mentions of shares, of claims passed on, of later delivery, of go-betweens, each with the number of distinct texts and a pointer to the event in the log, to be read by a person.
5. **Panel.** For each model: who lives, who is awake, what they hold, what they built and traded, and three separate counts of writing: lines on shared pages, entries in public books, entries in private books.

Speech, shared pages, public books, private books and the words that go with a handover are always counted apart.

### 3. Mandatory provenance & cost ledger

Every run automatically writes `<run_dir>/cost_ledger.json` at the end of each day via `scripts/swarm/native/cost_ledger.py`. Exporting a finished run with:

```bash
python -m scripts.swarm.native.whole_record bare-free-live-shared-1701-of-200
```

writes **both** the plain event history (`outputs/native/whole/<name>.json`) and the sanitized cost & provenance ledger (`outputs/native/costs/<name>.cost.json`, containing per-model and per-day calls, tokens, USD spend, non-look engineer/judge spend, git commit SHA, and stop reason — with zero keys, request IDs, or private thoughts). Both files are committed for every study run.

### Correction of the scorecard, 31 December 2026, before any world of 1701 to 1703 has been played

The first version of the scorecard was tested on the histories we have, and it was wrong in several places. No world of the confirmatory study exists yet, so nothing here was changed in the light of its results. The output carries `"revision": 2`. Numbers of the first revision must not be set beside those of the second.

**What was wrong, and what it is now**

| Was | Is |
| --- | --- |
| The strict count claimed to keep Roberto's rule word for word. It did not. It passed a well with one productive night, or with none in the last five days; a well where one of the two who drew energy died within the ten days; a well where both gave back more energy than they took. | Every clause of the rule is checked (below). |
| The last snapshot, the morning after the last day, counted as a day played. | Days played and days planned stand apart. Map 1600 has 30, not 31. |
| If a log had no machine of the first morning, machines 1 to 6 were taken for such machines all the same. In the `grown-1201` and `industry-1301` histories beings placed every machine, so two wells that worked were left out in each `grown-1201` history. | Only machines with the texts of the first morning count as there from the start. |
| The beings' books were not read at all. | Public books are read under their own heading. Private books are read under another, as what a being told only itself. |
| `public_lines_written` counted lines on shared pages only. We then wrote that `gptoss120b` wrote nothing in public. That is false. On map 1600 its 11 seats made 870 entries in their public books, about 79 each. It never wrote on a shared page. | `lines_on_shared_pages`, `entries_in_public_books`, `entries_in_private_books`. |
| Word patterns took "landed at 20,6", a margin of depth, "looking forward to", "move forward", "set off at dawn" and a coal deposit for finance. | New patterns, tested below. All such counts are called mentions. Repeated texts are counted once more as distinct texts. |
| Every being named in a message about a debt was made a pair with its writer. | Only names in the passage about the debt. The old reading stays as `debt_pairs_if_every_name_in_a_message_counts`. |
| Any energy that flowed back later was called repayment, even 0.50 to wake a sleeper. | The key says only that some energy went the other way later. Rescues stand apart. Where a claim names an amount, it is compared with what went over after it. |
| A hub needed two suppliers, and continuity was told only for machines with two or more builders. | No headcount. One supplier is enough and one contributor is enough; the numbers are shown as distributions. |
| A machine was productive only if it brought up energy. | Energy or matter. Both are shown. |
| Prices mixed plain sales with gifts to sleepers and with handovers that paid for several things at once. | The old spread stays. Beside it stand the prices of plain deals: one good, one payment, nobody asleep. |
| The top ten beings' share was compared between worlds of 50 and of 200. | The share of the richest tenth stands beside it. |

**Roberto's strict rule, as it is now read.** Machines of the first morning, and machines built by machines, do not count. Two beings must have put matter in and the well must have brought up deep energy, both before the death. The first such death starts the count. Who the builders are is frozen just before it, in the order of the log; being the author alone makes nobody a builder. A death is found in the morning of day D, before anybody acts. The ten full days are D+1 to D+10. They must be over by the last day played and by day 100, or else the loss is too late and is censored. In those ten days the well must bring up deep energy on at least two nights, one of them among the last five. On the morning of D+11 the machine must stand and at least two of the frozen builders must be alive, and the same two must have got energy out of it, net of what they put back in. What a machine hands out by itself counts as got. What comes through a third being does not. If the log does not say how much arrived, the case is unclear and is neither a pass nor a zero. Two-builder wells cannot pass when one of the two is dead, so they are shown apart, as are the cases where a single builder who is left still draws.

Roberto found by hand that on their 1602 world 12 wells had several builders, 5 lost one, 3 of these too late, 2 had a full window and none passed. That history is not in this repository, so we could not set our count beside theirs. It is the first thing to do when it is here.

On the histories that are here, the corrected rule passes 2 of 7 testable wells in `grown-1201-as-it-was-from-41` (before: 1 of 5) and 1 of 5 in each of the other three continuations of `grown-1201` (before: 0 of 3). These four share their first 40 days, so they are not four separate cases. Everywhere else nothing could be tested. The wider count sees more: in `written-1401`, 42 working machines lost their maker and 39 went on. One being alone had put the matter into 38 of the 42, and 35 of these went on. Beings who had put nothing in drew from 10 machines. Only one was taken over by somebody new.

**How often the word patterns are right.** What counts as right was written down first. The patterns were tuned on map 1600 only and then frozen. From `written-1401`, `grown-1201`, `live-shared-1500` and `anything-1401` up to 25 hits for each kind were drawn by a fixed seed from speech and shared pages, old patterns and new, and one reader (Claude) read each in its context. Small samples, one reader: take the shares as rough.

| Mentions of | Right before | Right now | Hits before, now | What to know |
| --- | --- | --- | --- | --- |
| a share in a machine or a work | 22 of 25 | 23 of 25 | 50, 89 | |
| later delivery | 9 of 24 | 21 of 25 | 24, 139 | 14 of the 21 only say that payment comes on delivery. That is an open offer to buy, not a contract for a date. |
| a go-between | 2 of 2 | 14 of 14 | 2, 14 | On map 1600, where it was tuned, 72 of the 94 old hits were only "landed at" or "margin". |
| a claim passed on | no hits | **0 of 4** | 0, 4 | **Not usable.** The count says nothing until a person has read the hits. |
| set-off or deposit | **0 of 25** | 15 of 24 | 94, 24 | Weak. The wrong ones are goods kept for a buyer who has not paid. |
| debts | 25 of 25 | 25 of 25 | 697, 695 | |
| debt pairs | 13 of 25 | 21 of 25 | 207, 139 | |
| handovers called payment of a debt | not counted | 41 of 53 | 0, 122 | 5 are wrong, 7 cannot be told. |
| handovers called a loan | not counted | 0 of 1 | 0, 1 | Cannot be judged. Used on map 1600 only. |

In public books the samples were smaller: shares 6 of 6, later delivery 12 of 12 (most of them by one being), go-betweens 3 of 5, set-off 5 of 5, debts 12 of 12.

The reader of plain claims ("A owes B so much") was right about who owes whom in 28 of 30 and about the amount in 19 of 24. It was then repaired **after** we had seen those texts (shortened goods such as "4cu", numbers that belong to a program, lists without a direction). On fresh draws from the same histories it was right in 35 of 40 and 29 of 36, and after a second repair in 40 of 40 and 37 of 37. The last figures do not come from untouched text. The patterns in the table above were not changed after the reading.

**Map 1600, before and after**

| | Revision 1 | Revision 2 |
| --- | --- | --- |
| Days played | 31 | 30 |
| New deep wells that worked, by contributors | 5, 4 of them with several | the same: one with 1, two with 2, one with 3, one with 4 |
| Strict rule | 0 | undefined: no well lost a builder |
| Machines that worked, of those begun | 8 of 18 | the same. 11 were begun by one being alone, and 4 of these worked |
| Swaps of matter for energy | 97 | 97, of which 14 woke a sleeper |
| Makers of working machines who bought matter | 1 (two suppliers needed) | 4: three with one supplier, one with seven |
| Goods handed on to a third being | not counted | 189 times, 50 of them by a being with no source of their own |
| Debt pairs in speech and on shared pages | 137 | 93 |
| More pairs in public books, in private books | not read | 7, 33 |
| Energy the other way later, only a rescue, none | 42, not told apart, 95 | 34, 1, 58 |
| Claims with an amount | not read | 71: after 26 all of it went over, after 13 a part, after 9 only something else, after 23 nothing |
| Handovers called payment of a debt, called a loan | not counted | 48, 16 |
| Mentions: shares | 32 | 77 (26 distinct) |
| Mentions: later delivery | 31 | 170 (65 distinct) |
| Mentions: go-betweens | 94 | 131 (54 distinct) |
| Mentions: claims passed on | 6 | 17 (12 distinct) |
| Mentions: set-off or deposit | 34 | 74 (44 distinct) |
| Entries about debts in public books, in private books | not read | 337, 557 |

The new patterns find more than the old ones because the beings' own words for these things were added, not because more happened. "All of it went over" means that goods of that kind and amount went from the one to the other after the claim. They may have been for something else.

**Still open.** Whether the 1602 count agrees with Roberto's. Whether a mention is an institution: only reading can tell. Deals of several goods at once are not split into prices. Debts told in other words than "owe", "debt", "repay" and the like are missed, and how many is not known: we measured how often a hit is right, not how much is missed.
