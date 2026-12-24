# Does a staff of four run a firm better than one agent?

**Status: first run complete; the plan was fixed 2026-12-24, after two trials and before any study game. The repeat is still to run.**
Earlier games hinted that a staff does no better or worse, but [none of those comparisons was clean](firm_findings.md): staff either thought far more in total, or bought much less thinking than was on offer.

## Question

With the **same model, the same start and the same supply of thinking**, does a firm run by four agents with separate jobs gain more or less than a firm run by one agent that does everything?

## Design

- **Rivals in one economy.** Six firms: two parts plants, two workshops, two storefronts. The two firms of a kind start identical and run on the same model. One is run by a staff of four (boss, buyer, seller, floor manager), the other by one agent.
- **Mirror games.** Each market history is played twice, with the staff and the single agent swapped. A pair of games therefore cancels the luck of the seat, the model and the history. Replies are random, so luck in play remains.
- **18 pairs, 36 games, 15 days each.** Histories 101 to 118. Three models rotate over the three kinds of firm: Qwen4 35B, Inkling 2 Mini and gpt-oss-120b, at low reasoning. They are the cheapest of our models that rarely lose a turn.
- **Same thinking.** Each firm is handed a fixed number of tokens a day: 3,200 for Qwen4, 1,200 for Inkling and 950 for gpt-oss. That is about what one agent uses in a day of four turns, so each person
  on a staff gets roughly one turn a day. What is not used keeps, in each person's own balance. A staff divides the new tokens by the average of its members' proposals. Nobody can buy or sell thinking, and nobody can be sent home.
- **Same money.** Every firm starts with 240 in cash. Wages, starting cash and personal money are the same in total for a firm of either kind.
- **Stronger parts plants.** In the bidding games one plant closed in 13 of 15 games. Both original plants now make up to 20 parts a day at 1.50 each; a plant opened later makes 10 at 3.00.

Otherwise the rules are those of the [paid-thinking games](firm_thinking.md): shops share one pool of customers, firms can open and close lines, and all prices between firms are negotiated.

## Measure and mark

**Gain** is what a firm is worth after day 15 (cash, parts at 2.50, goods at 4.00) plus dividends it paid, minus what it was worth at the start. A closed firm is worth nothing. Money spent on opening lines counts as gone.

**Main measure:** for each pair of games, the average gain of the staffed firms minus the average gain of the single-agent firms. **Main test:** exact two-sided sign-flip test over the pairs, at 0.05.

- p below 0.05 and a positive mean: a staff does better here. Negative: one agent does better here.
- Otherwise: no clear difference. That is not evidence that they are equal; the 95% interval shows what is left open.

**Check on equal thinking:** staffed firms' tokens used, divided by those of single-agent firms. Outside 0.80 to 1.25, the result is reported as a comparison of equal supply and not of equal thinking.

**Described only:** results by kind of firm and by model, closures, deals, messages, refused orders, lines opened, dividends.

## Rules for running

- Spending stop: $4.20, trials included. Games run in waves of six pairs. A wave starts only if the last one's cost, plus 15%, still fits. Nobody looks at gains before all waves are done.
- A game that stops for a server fault is resumed. A pair with an unfinished game is left out and reported.
- Unreadable replies count as turns that did nothing.

## Trial

Two trials on history 199, outside the study. Only thinking use, survival, turns, errors and cost were examined, not which side gained more.

- **First trial, one pair of games.** Four things were changed. All four original parts plants went broke by day 5, whichever way they were run, after gpt-oss spent half its cash on day one opening a second line: starting cash went from
  120 to 240. When thinking ran short a rule gave it all to the boss, so some staff hardly acted: each person now has their own balance. Staff used more thinking than single agents, who left some unused: the daily supply was cut,
  and firms start with one day's supply instead of two.
- **Second trial, one game.** No firm closed. Staffed firms used 76,834 tokens and single agents 76,298, a ratio of 1.01. Everyone on every staff took turns. 1 of 254 turns could not be read. It cost $0.09. Nothing was changed after it except the number of pairs, from a drafted 12 to 18, because games cost less than expected.

## Result of the first run, 24 December 2026

**The staff did worse.** Over 18 pairs, staffed firms ended 80 credits behind single agents (95% interval 39 to 121 behind, exact p = 0.001). The staff came out ahead in 4 of the 18 pairs. All 36 games finished.
By the rule below this is not yet a finding: the independent repeat has to agree.

| Average per firm | Staff of four | One agent |
|---|---|---|
| Change in worth, credits | -19 | +61 |
| Tokens used | 25,671 | 24,478 |
| Turns taken | 36 | 51 |
| Deals settled | 3.8 | 5.6 |
| Messages sent to colleagues | 37 | 0 |
| Messages sent to other firms | 9 | 29 |
| Units made | 83 | 108 |
| Units sold in a shop | 31 | 44 |
| Firms closed, of 108 | 16 | 5 |

The main test ends here. What follows describes the games and was not tested.

- **By model.** Staff minus single agent: Qwen4 -145 (staff behind in 15 of 18 pairs), Inkling -108 (15 of 18), gpt-oss +13 (8 of 18). With gpt-oss both sides lost money.
- **By kind.** Staff were behind in all three: makers by 136, suppliers by 60, shops by 44.
- **A likely reason, not shown.** The staff used 5% more tokens but took about 30% fewer turns, sent four of five messages to each other, and settled a third fewer deals. The games cannot separate the cost of talking from the cost of splitting the jobs.
- **Cost:** $3.90, trials included. Scores for every firm: [`outputs/firms/teams/first.json`](../../outputs/firms/teams/first.json). Every message: [transcripts](../../outputs/firms/teams/transcripts/README.md).

## Independent repeat, run by Roberto

The same design and code on **42 new pairs, histories 203 to 244**, with its own spending stop of $20. It has the same measure, test and mark and is judged on its own. For more than 20 pairs the test uses 200,000 random sign flips from a
fixed seed. It is fixed here together with the first run, before either has results, and it runs in full whatever the first run shows.

- **Both agree:** both below 0.05 with the same sign. That is the only case we call a finding.
- **One or neither:** we report both, with their intervals, and an average over all 60 pairs as a description.

### Amendment before the repeat's first game, 24 December 2026

Roberto audited the design without seeing any scores, and the first run was already complete. Design, measure, test and mark stay as they were.

- **Backup host.** If DeepInfra cannot serve gpt-oss-120b to Roberto's account, the whole repeat uses Crusoe instead (`--gptoss-host crusoe`): same model, same bf16 precision. It is chosen before the first game and cannot change afterwards.
- **Shared random numbers (found by Roberto).** Turn order and customer demand draw from one random stream, so two mirrored games can get different demand once agents skip a turn. Pairs share a history's seed, not every demand shock.
  This adds noise and gives neither side an edge by design. Both blocks keep it; later studies should use separate streams.
- **Equal grants, not exactly equal thinking (found by Roberto).** Someone's last turn can overdraw their balance, and a staff can overdraw four balances where a single agent overdraws one. Each side also makes one unmetered call per person to choose a name.
  We therefore say "the same daily grant", and report the measured ratio of tokens used in games next to the result. Later studies should settle debts at the end.

## Limits

- **Power.** Firms' gains varied by 120 to 280 credits (standard deviation) in earlier games. If pairs vary by about 100, eighteen pairs can reliably detect (80% power) only a difference of about 70 credits, on a start of about 280. The repeat below can detect about 45.
- It tests one split of jobs, enforced by the ledger, with staff who all run on one model. A mixed staff, a staff of two or free choice of roles could differ.
- Staff share a market with single agents, so this says who wins when they compete, not which kind of economy does better.
- A staff's total is split into private memories and messages; that is part of what is tested, not a fault in the comparison.
- Three small models at low reasoning.

```bash
.venv/bin/python -m scripts.swarm.firms.teams_run --run --spend-approved
.venv/bin/python -m scripts.swarm.firms.teams_run --score      # only after the log says ALL DONE
.venv/bin/python -m scripts.swarm.firms.teams_run --publish    # writes outputs/firms/teams/first.json

.venv/bin/python -m scripts.swarm.firms.teams_run --block repeat --run --spend-approved
```
