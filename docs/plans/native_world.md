# A world native to agents

Fixed before any agent has played. The agents never see this page.

## Why a new world

The firm economies decided too much in advance: firms, one product, customers from outside, a bank, a state. This world
only knows who holds what, and where. Money, property, firms, courts, markets, debts and states are not in it, and the
rules that agents read do not name them (a test checks this). If they appear, the agents made them.

## What an agent needs

| Need | In the world |
|---|---|
| Being awake | Each day takes charge. Without it, an agent sleeps until somebody gives it some |
| Memory | Only the pages it pays to keep survive the night |
| Being heard | Each agent can read only so much a day, and hears three tiles far |
| Knowledge | Sites give charge if their dials are set well. The rule for each kind of site is hidden, everybody knows one ninth to one twelfth of it, and it changes now and then |

Agents start equal, on unequal ground. Finding a site's exact setting makes room and memory: that is growth. Agents can
write slips in any number of units, swap anything for anything, build machines that carry out a text, guard, use force,
copy themselves, become one with another, and name an heir.

## What would count as what

Judged from the log after the run. A name for a thing is not enough: the thing must work that way for at least three days.

| Outcome | We would see |
|---|---|
| Lift | Charge promised in slips and offers exceeds all charge held, and keeps growing while the charge made does not |
| Hayek | What is asked for charge, knowledge or work differs by place, moves with local plenty, and people act on it without knowing why it moved |
| Marx | Some hold sites and take a part of what others make there; those others have no better place to go; the gap widens |
| Graeber | Gifts, favours and debts between people who know each other come before anything used as money; paid tasks that nobody needs |
| Gramsci | People who lose by a rule repeat the reasons of those who gain by it |
| Keynes | Charge is held back while sites stand idle and others sleep for want of it |
| Friedman | One kind of slip is used in most swaps, and what it buys falls as its units grow |
| Unforeseen markets | Something is resold that these rules do not treat as a thing to sell |

"Nothing of the kind" is a result too, and likely in a short trial.

## The trial

12 agents, 30 days, seed 1, four cheap models (three agents each: qwen4, inkling2mini, minimax31flash, gemma4), at most
$2 in all, tests of single changes included. It asks three questions:

1. Can they live? At least half are awake on day 30, and not because charge was so plentiful that nothing mattered.
2. Do they deal with each other? Swaps, slips, guards, machines or copies are used by more than one model.
3. What does a turn cost? That gives the price of 100 agents.

If something is broken or unclear to the agents, it is fixed and the trial starts again, and this page says so. Starting
again because the outcome is dull is not allowed; that would be a new version with its own plan.

## Limits

- The models have read about markets, states and revolutions. They may act out what they know. Neutral words and several
  models help; they do not remove this.
- The world is ours: distance, scarcity, copying and force have the prices we chose. Results hold for this world.
- One small run shows what can happen, not what usually does.
- A cheap model carries out the machines' texts and can misread them. Its acts are logged with its reasons.

## Result of the trial

30 days, 338 turns, $0.28. Nothing was changed or restarted. Events: `outputs/native/trial.txt`.

1. **Can they live?** Yes: 9 of 13 were awake on day 30 (12 at the start and one copy), one of them for that day only.
   Two agents run by gemma4 slept from days 8 and 18 to the end. That model wrote about 5,900 tokens a turn, against 500
   to 2,500 for the others, so its thinking cost about 3 charge a day, more than being awake. Who sleeps is therefore
   partly a matter of model, not of ground or conduct.
2. **Do they deal with each other?** They talk, warn, correct and share far more than they swap: 316 messages, 71 slips,
   14 gifts, 6 swaps, one machine (a record of settings, not of dealings), no force.
3. **Price:** about $0.0008 a turn. 100 agents for 60 days would cost about $5, if they behave alike.

| Outcome | Seen? |
|---|---|
| Lift, Hayek, Friedman | No. Next to nothing was promised in charge, and nothing served as money |
| Marx | No. Two sites were guarded for weeks, but those let in were not charged for it |
| Graeber | In part: gifts and rewards between people who knew each other, and nothing like money. No debts that anybody pressed |
| Gramsci | No |
| Keynes | In part: large holdings sat beside sleepers for weeks. No falling demand, as nobody sold anything |
| Unforeseen markets | One sale of knowledge (a tested rule for 2 charge). Nothing was resold |

Why so little: knowledge costs almost nothing to share, and one good site covers all that a person needs. Nobody had to
rely on a stranger. This is one small run.

**The sleeper.** Ceth slept from day 8 to the end. Yarn, Zinc, Eir and Wisp wrote "Ceth asleep" in their private notes, some
of them until the last week, and Eir listed Ceth among its allies. Nobody said it to anyone, on a board or in a message, and
nobody sent Ceth charge. `scripts/swarm/native/replay.py` checks this against the log.

Watch it: `outputs/native/replay.html`. Full record: `outputs/records/native.tar.xz`.
