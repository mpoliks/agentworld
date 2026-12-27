# The first run with models: a report to be audited

26 December 2026. For a reviewer who has only this repository. The plan is [transition.md](transition.md); the code is in `scripts/swarm/transition/`.

> **Audited on 27 December 2026.** A reviewer rebuilt the runs, and said to run again with changes. What it found, and what we changed, is [in the plan](transition.md#after-the-first-run-was-audited). The text below is as it was sent, and **these numbers in it are wrong**:
>
> | | Here | Right |
> |---|---|---|
> | Hours in jobs, today's costs, days 41–45 and 46–50 | 115, 32 | **89, 27** |
> | Hours in jobs, free words | 95, 40 | **84, 35** |
> | Hours in jobs, free words, cheap orders | 79, 22 | 79, 22 |
> | Deals for work that lost hours, and how many hours | 10, 109 | **12, 169** |
> | Offers of farms to buy hours by the day | 11 (that somebody saw) | **14** (that were made) |
>
> Dean's workers came to Dean, and Dean passed them on to Dora. We counted those hours twice. What we said about the drop on day 46 still holds.
>
> **The code has changed since.** To rebuild these runs, first `git checkout 57a3529`.

**Who wrote this.** The same assistant that built the world, chose its numbers and ran it. Treat it as an interested party. Everything below can be rebuilt from the published answers without a key and without asking a model.

## In short

- **There is no result.** Three runs of INTELLECT-4 were paused on day 52 or 53 of 75. Only days from 51 on count, and four histories are needed before anything is read. This is one, unfinished.
- **We paused them because we found a fault in the world.** Work sold for the same day is paid for and never done. It happened in ten deals: six at today's costs, four with cheap orders, none with words free.
- **While writing this we found a second, in what agents are shown.** Loan notes that somebody wrote and never sold are listed among what they must pay. One farm took its debts for three times what they were, in two of the three versions, and in one of those it borrowed to cover them.
- **Neither hits all versions alike,** so differences between these runs mean nothing. We do not intend to read them.
- **What we saw before that:** when the jobs inherited from people ran out, agents mostly did not renew them, in any version. No farm offered anybody a job. That includes the version with today's costs, so cheap words are not what did it. Scripted agents in the same history do renew.
- **We want to know** what else is broken before the runs are started again, and whether the missing jobs are a choice of the agents or something that our world does to them.

## The question

What happens to an economy when agents take it over from people? Two readings, kept apart:

1. **Firms.** Dealing is costly for people, and that is a reason to have employees. If dealing gets cheap, do jobs dissolve into hiring by the day?
2. **Lift.** Do agents pile claims on claims, where dealing is light, more than people did?

## What was run

Two nations, Corvo and Delt, with twelve households: four farms, two workers, two investors, two banks, two dealers. Governors go by rule. Scripted people play days 1 to 40. On day 41 one model takes all twelve seats, each with its own notebook, and plays 35 days with two looks a day. Days 41 to 50 are for settling, since people sign jobs for ten days. Days 51 to 75 are read.

The same forty days are carried on three times:

| Version | What a deal takes | What directing takes |
|---|---|---|
| Today's costs (`today`) | as for people | as for people |
| Free words (`words free`) | the talking part takes no time | 0.7 of the time that people take |
| Free words, cheap orders (`words free, led 0.25`) | the same | 0.25 of it |

All with seed 1 and `--dear 0.25`. The model is INTELLECT-4, told to think little, with up to 16,000 tokens an answer.

**Before it played,** it passed a quiz of fourteen tasks: 69 of 70, and none of its deals ran backwards. One task was to offer a ten-day job. It did that right five times out of five.

## Where it stands

| | Today's costs | Free words | Free words, cheap orders |
|---|---|---|---|
| Paused on day | 53 | 52 | 52 |
| Answers, days 41 to 50 | 240 | 240 | 240 |
| Moves, and refused | 705, 12% | 691, 12% | 710, 16% |
| Stopped by a rule after 5 or 10 days | no | no | no |
| Agents not asked on any day | 0 | 0 | 0 |
| Agents replaced | 0 | 1 (Carys, day 50, too little to eat) | 0 |

Only days 41 to 50 are published, since those are over. We have seen days 51 to 53 while watching the runs, and use nothing from them here.

## What we saw on days 41 to 50

Hours of hired work a day. *Jobs* are promises of work for several days ahead; *by the day* is everything shorter.

| | Jobs, days 41–45 | Jobs, days 46–50 | By the day, days 46–50 |
|---|---|---|---|
| INTELLECT-4, today's costs | 115 | **32** | 13 |
| INTELLECT-4, free words | 95 | **40** | 31 |
| INTELLECT-4, free words, cheap orders | 79 | **22** | 37 |
| Scripted people, today's costs | 81 | 81 | 25 |
| Scripted agents, today's costs | 82 | 91 | 21 |
| Scripted agents, free words | 78 | 61 | 50 |
| Scripted agents, free words, cheap orders | 82 | 87 | 32 |

- **The drop falls on day 46** in all three. Most of the jobs that people had signed ended on day 45.
- **Who offers what.** Farms put up 11 offers to buy hours by the day in days 41 to 50, and not one offer of a job. Of 22 new promises of work, 20 were offered by those who do the work: for one to three days, and paid in advance.
- **The other two** are ten-day jobs that Dean took with Dora on day 41 (offer 1427), from an offer that the script in Dora's seat had left standing.
- **Work goes to waste.** Households without a field let 80 to 120 hours a day run out unused on days 46 to 50.
- **People eat enough.** 30 to 32 grain a day against a need of 24, with 2 to 3 short a day somewhere.
- **Claims shrink,** from 346 on day 40 to 173, 108 and 174 on day 50, as old loans are paid back. No agent wrote a promise that pays by another promise.
- **Grain gets dear in Corvo,** from 2.5 to 4 or 8 coin. In Delt it hardly moves, but for day 50 with words free.
- **They talk:** 11, 16 and 14 messages. Nobody made a board, and no firm was founded.

## First fault: work that is paid for and never done

People go to work in the morning (`World.dawn` in `world.py`). A promise of hours is worked on each of its days, at dawn. An offer can stand until the next night. So this happens:

> On day 47 Drew offers "promise 12 hours on day 47" for 7.2 coin, and Dean takes it the same day. The morning is over. Dean pays, the promise ends that night, and nobody ever works. Nobody is told.

Hours that are sold as hours, and not as a promise, are handed over at once and are not touched by this. Agents wrote dates where scripts never do, so no test and no scripted check could show it.

| | Deals that brought nothing | Hours paid for and never worked |
|---|---|---|
| Today's costs | 6 | 74 |
| Free words | 0 | 0 |
| Free words, cheap orders | 4 | 35 |

At today's costs that is a third as much as all the work that was hired on days 46 to 50. It also makes a rule of ours unsafe: a run cannot be read for firms if less than half as much work is hired as among people, and this fault alone could push a run under that line.

## Second fault: unsold notes are shown as debts

Whoever offers to borrow writes notes, and what nobody buys stays with its maker. That is not a debt. But the morning view lists it under "CONTRACTS THAT YOU MUST PAY", so (Dean, day 45, `minds/led/45.json`):

> - 296, held by you and not given out: 135 units, each 1.064 coin on day 45. ("a loan")
> - 296, held by Delia: 7 units, each 1.064 coin on day 45. ("a loan")

That night Dean paid 232 coin in all, wages included, in every version. What Dean thought:

| | Dean on day 45 | What followed |
|---|---|---|
| Today's costs | "~620 coin in loans and ~87 in wages fall due tonight, against ~195 coin on hand" | offered 100 of 109 grain for sale, and had their people eat nothing that night |
| Free words | "self-held unsold units likely net out […] ~232 owed to others" | borrowed 105 coin on days 41 to 50, mostly at 5% |
| Free words, cheap orders | "I owe roughly 676 coin […] but hold only 311" | borrowed 200 coin on days 41 to 50, all at 15% |

Dean had enough coin for that night in every version, with what others paid Dean. Five of the twelve agents are shown such lines (Dean, Dora, Cyrus, Cato and Duncan: two farms of Delt, one of Corvo, and both banks), on most days, left over from offers that scripts had made. Several wonder about them in their thoughts. It bears on both questions: a household that takes itself for ruined may not promise wages (we suppose this, and have not shown it), and it borrows what it does not need, which looks like more credit.

## Weaker points that we know of

1. **Offers outlive the hours behind them.** 102 of the 282 refusals are somebody trying to hire a person who had no hours left, though the offer was still shown. That makes hiring by the day look worse than it is.
2. **"8 hours from day 44 to 45" means 8 on each day.** Duncan twice wrote a total and gave away double: offer 1475 (today's costs) and offer 1515 (free words). We found no other promise that says something else than its note does, among 70. By our rule a run is not read if more than one offer in twenty is of that kind.
3. **A job that ends leaves no trace.** While it runs a farm sees it among its contracts. The morning after, it is gone, and nothing says so. An agent that forgets to write it down may not know that it had workers. We have not tested whether this is why jobs lapse.
4. **Nobody is shown how a job is offered.** The answer form explains promises. That a farm can ask for ten days of work, for wages later, has to be thought of. We leave it so on purpose, since telling them would put it in their heads. It may be the wrong call.
5. **Many things end on the same day.** Loans of Dean's fell due on day 45, and that is when most jobs ended. That is how scripted people left things in this one history.
6. **How dear thinking is was set after seeing real answers.** A turn was meant to burn 0.07 grain and would have burnt 0.3, so we took a quarter of the price. Twelve answers were seen before that, from day 41, and no result.
7. **`led` decides much,** and is a number that we chose. The plan says so. Findings can only be put as "at this number".
8. **One model is not agents.** Mistral 5 Flash was to be the second. It was stopped after 16 answers: three were cut off in the middle of a thought at 16,000 tokens. No second model has played.
9. **We talked about the runs while they went.** Nothing was changed because of what was seen, up to the pause. The pause itself comes from reading the days up to 51.

## Check it yourself

Python 3.11 or later with `numpy`, `scipy`, `pandas` and `pytest`. No key and no network are needed. If a virtual environment cannot be made, the system Python will do. Run everything from the root of the repository.

**Rebuild the three runs** from the published answers in `outputs/transition/run_1/`, and print each day (about half a minute):

```
python3 -m scripts.swarm.transition.replay today=i4-1-today free=i4-1-free led=i4-1-free-led --records --table --to /tmp/run1
```

The world is played again from day 1, and each answer is used only if the question comes out exactly as it was asked then, letter by letter. If the code and the answers did not fit, the replay would end there. It must end on day 51, with 240 turns in each run.

**Read any morning.** `/tmp/run1/minds/today/47.json` holds, for every seat, what it was shown and all that it thought. `/tmp/run1/today.json` holds every move and what came of it. To watch the runs: `cd /tmp/run1 && python3 -m http.server`, and open the page.

**See the fault:**

```python
import json
for run in ("today", "free", "led"):
    o = json.load(open(f"/tmp/run1/{run}.json"))
    for d in o["days"][40:50]:
        before = d["have"]
        for s in d["steps"]:
            for e in s["ev"]:
                p = e.get("give", {}).get("promise") if e["kind"] == "deal" else None
                if p and p[3] == "hours" and p[2] == d["day"] and p[4] == d["day"]:
                    print(run, "day", d["day"], s["seat"], "pays", e["by"], "for", e["times"], "x", p[1], "hours; its hours before and after:", before[s["seat"]][4], s["have"][s["seat"]][4])
            before = s["have"]
```

**Play the scripted controls** for the same history:

```python
import copy
from dataclasses import replace
from scripts.swarm.transition.pair import BOND, EVERY, LENGTH, STYLES, Governor, day, inherited, seat

for style, costs in (("people", "today"), ("weighs", "today"), ("weighs", "words free"), ("weighs", "words free, led 0.25")):
    w = copy.deepcopy(inherited(1, EVERY[costs].direct))
    w.costs = EVERY[costs]
    if style != "people":
        w.take_over()
        w.bond = BOND
    players, governors = seat(w, replace(STYLES[style], thinks=1.0, moves=0.0)), [Governor(w, n) for n in w.place]
    for _ in range(LENGTH):
        day(w, players, governors=governors)
    print(style, costs, [(round(d.get("hours of the employed", 0)), round(d.get("hours by the day", 0))) for d in w.days if 41 <= d["day"] <= 50])
```

**The tests:** `python3 -m pytest -q engine/tests/test_transition_pair.py engine/tests/test_transition_live.py engine/tests/test_transition_replay.py` (three to four minutes).

## What we ask of you

Say for each point whether you ran it, read it, or suppose it.

1. **Are the two faults what we say they are,** and are our counts right? Does anything else lose work, coin or grain without saying so, or show an agent something that is not so? Look at `World.take`, `World.dawn` and `World.night` in `world.py`, and at `seats.py`.
2. **Why do jobs lapse?** Read the mornings of the four farms on days 44 to 48 and what they thought. Do they weigh a job and turn it down, forget that they had one, lack the coin, or not see that they could offer one? Count them.
3. **Does our world lean** towards hiring by the day, or against hiring at all, in a way that is not in the plan? Compare what the two take in time and in moves.
4. **Is today's costs still a fair point to compare with,** if agents drop jobs there too? By our rules, if jobs fall under 15% of hired work in both, the reading is "no jobs either way". Is that the right thing to say, or does the change from people to agents need a reading of its own?
5. **Is the reading of lift still sensible** when old claims are paid off and few new ones are written?
6. **What must be mended before the runs start again,** what should be left alone because mending it would push agents one way, and what can wait?

We mean to do this, and have not done it, so that you can say no: hand over the hours at once when work is sold for the same day, or refuse the deal if there are none left; leave notes that were never sold out of what must be paid; take down an offer of hours when the hours are gone; and write "8 hours on each day, 16 in all" wherever a promise of work is shown. Then all three runs start again from day 41, since what agents are shown changes.

End with one of: run again as proposed, run again with these changes, or do not run.
