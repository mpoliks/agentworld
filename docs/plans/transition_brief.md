# When agents take over an economy: a brief for a new reviewer

27 December 2026. For somebody who has never seen this project and has only this repository. Part one is what you need to look for yourself. **Please form your own view before you open part two,** which holds what we and earlier reviewers think.

**This brief has been answered, and corrected.** [The answer to the review](transition_review.md) says what held. Three things below were wrong. Offer 1615 did mean 40 hours on each day. At the prices on the page 10 of the 14 offers look like totals, not 11. And most jobs that agents made took one promise for immediate payment, not two promises. The text is left as the reviewer saw it.

**Who wrote this.** The same assistant that built the world, chose its numbers and ran it. Treat it as an interested party. Everything here can be rebuilt from published answers, without a key and without asking a model.

# Part one

## The question

An economy is run by people, in a world like ours: dealing with each other is dear, so much work is done inside firms. Then AI agents take over every household. Two things may happen, together or apart.

1. **Firms.** Do agents dissolve firms and hire by the day, because dealing has become cheap? That would be a Coasean singularity.
2. **Lift.** Do new layers grow on top: credit, insurance, shares, claims on claims? Near the bottom of the productive stack, with land, grain and labour, dealing stays dear. Towards the top it is light.

## The world

Two nations, each with six households: two farms, a worker, an investor, a bank and a dealer. All must eat. Fields are harvested every ten days. A deal is a bundle for a bundle, of coin, grain, hours and contracts. A contract is a formula for what it pays, in coin or in hours, and on which days, and anybody can write one. A job is a promise of hours on two days or more. Governors set interest by rule.

Scripted people play days 1 to 40. On day 41 one language model takes all twelve seats. Each seat has its own notebook, is shown one morning's page twice a day, and answers with a list of things to do. Days 41 to 50 are for settling, since inherited jobs run until then. Days 51 to 75 are to be read. The same first forty days are carried on three times:

| Version | The talking part of a deal | Directing people at work |
|---|---|---|
| Today's costs (`today`) | takes the time it takes people | takes the time it takes people |
| Free words (`free`) | takes no time | 0.7 of it |
| Free words, cheap orders (`led`) | takes no time | 0.25 of it |

Four histories are needed before anything is read. This is one, by two models, and all six runs are paused between day 53 and day 55.

## What came out so far

Hours a day, and worth in grain. *Days 51 on* are three or four days for INTELLECT-4, and two or three for GPT-6 Luna.

| | Steady jobs | Hired by the day | Promises of coin | Layers |
|---|---|---|---|---|
| **People, days 31 to 40** | 91 | 35 | 341 | 1.14 |
| INTELLECT-4, days 51 on: today's costs | 4 | 27 | 108 | 1.15 |
| free words | 4 | 76 | 102 | 1.08 |
| free words, cheap orders | 6 | 48 | 146 | 1.09 |
| GPT-6 Luna, days 51 on: today's costs | 0 | 0 | 102 | 1.16 |
| free words | 0 | 20 | 93 | 1.01 |
| free words, cheap orders | 0 | 17 | 86 | 1.11 |

*Layers: 1 means that every claim rests on somebody's own means, and 2 that it rests on another claim.*

## Look for yourself

```bash
git clone https://github.com/mpoliks/agentworld && cd agentworld
python3 -m venv .venv && . .venv/bin/activate && pip install numpy scipy pandas pytest
export PYTHONPATH=.
R="python -m scripts.swarm.transition"

# play the six runs again from the published answers (a minute each; no key; stops if anything comes out differently)
$R.replay today=i4-2-today free=i4-2-free led=i4-2-free-led --records --table --to /tmp/i4
$R.replay luna-today=luna-2-today luna-free=luna-2-free luna-led=luna-2-free-led --records --table --to /tmp/luna

# /tmp/i4/today.json holds each day, with every turn and what came of it.
# /tmp/i4/minds/today/51.json holds, for each seat and turn, [the page it was shown, all that it thought].
python -m http.server -d /tmp/i4      # to watch it as a game

python -m pytest -q engine/tests/test_transition*.py
```

| File, in `scripts/swarm/transition/` | What it is |
|---|---|
| `world.py` | the world and its bookkeeping |
| `seats.py` | everything an agent is shown, and how its answer is read |
| `players.py` | the scripted people, and scripted agents that serve as controls |
| `pair.py` | the small world, the measures, and how four histories would be read |
| `live.py`, `replay.py` | playing with models, and playing again from their answers |
| `quiz.py` | the errands a model must pass before it plays |

## What we ask

1. **Is this the right experiment for the question?** If you had the question and this budget (a few thousand short answers of a model), would you build this? Say what you would do instead, if it is better. "Stop" is an answer.
2. **Read at least twenty whole turns,** from different seats, days, versions and both models: the page, the thought, what was done and what came of it. **Where does what the agent meant differ from what the world did?** Count such cases, and sort them by cause.
3. **Why do steady jobs vanish, even at today's costs?** Weigh at least these: agents judge that jobs do not pay; they never think of it; they want to and our world gets in the way; the measure misses what they do instead. Say what in the records would tell these apart.
4. **Is lift possible here at all?** What would an agent have to do for our measure to see it, and could an agent that is shown this page come to do it?
5. **Is the comparison fair?** Scripted people renew jobs because a script says so. What can then be learned from agents that do not?
6. **What does the page push agents towards?** A leading hint is as much a fault as a missing fact.

*End of part one. Please write down your answers before you go on.*

# Part two

## The faults that made us pause

### Hours a day, or in all

An agent writes "promise 40 hours from day 52 to 58". The world reads 40 hours on each of those seven days. We think that agents mostly mean 40 in all. The page never says which; it only gives "promise 8 hours from day 42 to 81" as an example.

The price tells. INTELLECT-4 made 14 offers of several days' work after day 41. **In 11, the pay is nearer the going wage if the hours are a total,** and in several it then matches almost exactly. Read as the world reads it, those 11 pay between 0.15 and 0.58 of the going wage. Whoever took such an offer from a worker got several times the hours that were priced. GPT-6 Luna made four offers of several days' work, and none looks like a total.

```bash
$R.meant today=i4-2-today free=i4-2-free led=i4-2-free-led --records
```

After an offer the world does answer "50 hours on each of 6 days: 300 in all", and many then ask themselves which it is ("each unit is 8 hours per day? Or total?"). Some take the offer back a day later.

### Offers that nobody was shown

An offer is left out of every page while its maker could not keep it. That is new since the last review. Taking on a worker costs the farm time of its own, and more of it the more hours come. **At today's costs, farms offered jobs three times after day 41 (Cleo once, Cyrus twice), and none of the three was ever shown to anybody.** Read as 40 hours a day, each needed 12 to 14 hours of the farm, which had 8 to 10 left. Read as 40 in all, it would have needed 5 to 7, and all three would have been shown. The farm was told only "What you have now is enough for none", not why, and not that nobody sees the offer. The one other farm that offered several days' work in INTELLECT-4's runs, Dean with cheap orders, was shown and had no taker, at 50 hours a day.

So where steady jobs vanish at today's costs, at least part of it is ours. How much, we cannot say.

**What we would change, and have not yet:** hours over several days are written "8 hours a day from day 42 to 81" or "40 hours in all from day 52 to 58", both are taken, the page shows both in the same words, and an answer that says neither is refused with the reason. An offer that is not shown says so, and why. Then all six runs start again from day 41.

## What worries us

- **This keeps happening.** Loans were written the wrong way round by able models until the form changed. Work sold for the same day was paid for and never done. Now hours are misread, and a rule that we added to mend an earlier fault hides job offers. Each time we found one fault and mended it. We may be blind to the next one, and that is the main reason to ask somebody new.
- A job takes two promises, one of hours and one of wages. A day's work takes one exchange. That may favour day work for no reason but the form.
- The quiz asks for a ten-day job in so many words, and every model passes it. It does not test whether an agent that thinks of hiring somebody by itself says what it means.
- `led`, the part of directing that stays when words are free, is a number of ours, and it decides what pays.
- Fourteen offers in some fourteen days from twelve seats are few. Agents may not want jobs even when the form is right.

## What was reviewed before

Three reviewers' notes are worked into [the plan](transition.md): [the first and second](transition.md#after-the-review-the-same-agents-twice) on the design, one on [the quiz](transition.md#the-quiz-is-rebuilt), and one on [the first run](transition.md#after-the-first-run-was-audited), whose [report](transition_run1_audit.md) carries its corrections on top. Where you disagree with any of them, say so.
