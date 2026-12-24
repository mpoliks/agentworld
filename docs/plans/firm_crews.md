# Why does a staff do worse than one agent?

**Status: on hold since 24 December 2026, in favour of [an economy that lasts](firm_lasting.md). One trial game was played, no study game. Its trial showed that staff also lose turns to thinking debts, which this design does not separate.**

## Where this comes from

In the [staff test](firm_teams.md), firms run by a staff of four ended 80 credits behind firms run by one agent. The staff had fixed jobs and talked a great deal, so that test cannot say which of the two hurt.
Its games give one clue, found by looking after the fact: leaving out offers that the sender took back, **staff never answered 34% of the offers they received (169 of 493), single agents 10% (67 of 648)**.

## Question

Is it the fixed jobs, or the talking? Four ways to run a firm, all on the same daily grant of thinking:

| Name | Who runs the firm |
|---|---|
| one | One agent does everything |
| fixed | Four agents, each with a job that the ledger enforces, as in the staff test |
| free | Four agents without jobs: each may do all that a single agent may |
| quiet | As fixed, but each may send colleagues only one message a day, of at most 200 characters |

## Design

- **One market with twelve firms:** four parts plants, four workshops, four shops. In each kind, one firm is run in each of the four ways, all on the same model and with the same start.
- **Sets of four games.** Within a set the history and the models stay the same, and the ways rotate, so each firm is run in each way once.
- **9 sets, 36 games, 15 days of four turns.** Histories 301 to 309. Qwen4, Inkling 2 Mini and gpt-oss-120b, each on every kind of firm equally often, with the hosts and daily grants of the staff test (3,200, 1,200 and 950 tokens).
- Engine `crews.py`, runner `crews_run.py`. Rules are otherwise those of the staff test.
- **Two of Roberto's audit points are built in.** Customers now have random numbers of their own, so what agents do cannot change who comes. And the main comparisons are between staffs of four, who can overdraw equally many balances at the end;
  final overdrafts are reported for all four.

## Measure and marks

For each set, the average gain of each kind of firm: final worth plus dividends, minus worth at the start.

- **Main, two comparisons:** free minus fixed, and quiet minus fixed. Exact two-sided sign-flip test over sets, Holm-adjusted, mark 0.05.
  - *free ahead:* the fixed jobs cost the staff money. *quiet ahead:* the talking did.
  - *neither:* no sign that either one alone explains it. We report the intervals and do not say that they had no effect.
- **Other, reported with intervals and without a verdict:** each staff minus one agent. Fixed minus one is a fresh look at the staff test on a different market. It does not replace Roberto's repeat.
- **Described, not tested:** share of offers never answered, turns, deals, messages inside and outside, closures, each by model and kind.

**What it can detect.** If the difference varies by about 60 between sets, nine sets can reliably detect about 65 credits. A smaller effect could go unseen.

## Rules for running

- Spending stop $8.50, trial included. Three waves of three sets; a wave starts only if the last one's cost plus 15% still fits. Nobody looks at gains before all waves are done.
- A game that stops is resumed from saved replies, at most three times. A set with an unfinished game is left out and reported.
- Nothing here changes after the first study game.

## Trial

One game on history 399, outside the study. Only prompts, thinking use, turns, survival, errors and cost are examined, not gains.

## Limits

- "Free" and "fixed" also differ in names ("Cedar 1" against "Birch boss") and in who holds the first 30 shares.
- A quiet staff can still write long private notes.
- Three small models at low reasoning, 15 days, one size of staff.

```bash
.venv/bin/python -m scripts.swarm.firms.crews_run --trial --spend-approved
.venv/bin/python -m scripts.swarm.firms.crews_run --run --spend-approved
.venv/bin/python -m scripts.swarm.firms.crews_run --score      # only after the log says ALL DONE
.venv/bin/python -m scripts.swarm.firms.crews_run --publish
```
