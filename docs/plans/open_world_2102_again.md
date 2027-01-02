# Map 2102 once more from day 13, with a memory for places

Written on 2 January 2027, before any model answered. The first run is in [open_world_2102.md](open_world_2102.md). There, beings found what they needed, wrote it down, and lost it again when the entry dropped off the page. Plum's salt left the page between day 12 and day 13. So the world is taken up again on the morning of day 13 and played to the end of day 30.

This is **one history branched once**. Played twice from the same morning with the same rules, two histories would also differ. So no difference below proves what caused it. What can be seen plainly is whether the beings *use* what the page now brings back.

## What is the same

The morning itself: the same 49 founders still living and 39 of them awake, in the same places, with the same things, books, notes and models. The same plan of relays and weather.

## What is different

Everything that came to `main` after the first run, all at once. That is another reason why no single rule can be credited.

1. **The page lists what a being has itself seen**: places it measured, places it saw and how they looked, machines, landmarks, relays and mixtures, each with the day. At most 14 of a kind, the nearest first. It names no use for any of it.
2. What others carry can be seen within 2 tiles.
3. Rumours say how far away their source is. Messages about weather and tremors no longer name matter that is not there.
4. Walking costs about half as much. That saves about 0.25 of the 2.2 energy that a day awake takes.
5. Looking through a book is free, and "early" shows its beginning.
6. Newcomers of days 20 and 30 have other names and other things than before.

**How the memory was filled for days 1 to 12.** The saved morning was made before this memory existed. `seen_before.py` played those twelve days again from the saved answers, with no model asked. On every day all events and the next morning came out the same as before, and the present code noted what each being came within sight of. So on day 13 Plum's page names the salt at 40,64, and Usk's the "abundant pungent yellow crust" at 35,120, which Usk never measured.

## What we look at

All counts are for days 13 to 30, with the first run beside them. Founders are counted apart from newcomers.

| | first run |
|---|---|
| founders living on the mornings of day 13, 22 and 31 | 49, 35, 13 |
| founders awake on those mornings | 39, 25, 8 |
| energy brought in by machines | 285 |
| energy dug by hand | 328 |
| matter other than energy dug | 207 |
| times a being dug matter at a place where it had last dug or measured five or more days before | 10 |
| things handed from one being to another, and how many of them were energy | 149, 114 |
| relays filled | 0 |

1. **Is the memory used?** Does Plum fetch the salt again, and does the pump run past day 26, when Plum took it apart? Does Usk or Bask bring sulfur to relay 1, which asks for 4 sulfur and 4 obsidian from day 21? Do others go back to places they had left? We read what they say and write about it, too.
2. **Do plans get further?** The shared pump of Gale, Usk and Nask, whose terms were agreed on day 7, and Veda's offer to burn coal for others. Is anything built by several and paid out to several?
3. **If they know where things lie, what stops a deal then?** In the first run it was matter that nobody could find, claims that nobody could check, and places that nobody remembered. Does visible carrying change what is believed, as with Drue's "ingot"?
4. **Do more live?** Only as a description. The world still takes more energy than hands bring in.

If Plum and Usk have the places before their eyes and still do not go, then forgetting was not what held them back, and we say so.

## When it stops

- It has a hard stop on spending. If that is reached before day 30, it is kept as it is.
- On the morning of day 16 it is checked. It stops if the sums do not hold, if fewer than nine in ten answers can be read, or if the list of what was seen is missing from a page.
- No rule is changed while it runs.
