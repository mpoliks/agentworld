# Firm takeover: what changes when an AI agent gains control of an existing firm?

**Status: proposal for discussion, 2026-12-23. Nothing is built or registered.** Marek's question: how do agents
that *start* inside firms, with rivals and supply-chain relationships, behave over time as they are given
purchasing decisions and eventually a real ownership stake?

## What the literature suggests

From a targeted search ([sources](../references/README.md)), mostly unreviewed preprints:

- **No study was found** in which an AI agent takes over a running firm, gains control in steps, then gets a stake.
- [CoffeeBench](https://arxiv.org/abs/2606.16613) already has two suppliers, two manufacturers and two retailers, and
  swaps one firm's controller on day zero. **The takeover would be new, not the market.**
- Agents that control orders tend to over-order and vary widely between identical runs. In CoffeeBench, the top
  model's gain came largely from squeezing its suppliers.
- Limits enforced by software hold. Limits written only in a prompt can leak.
- Promised bonuses mostly change nothing. Payoffs that change the best choice move some models, often as a jump.

## First experiment

**Market.** Two suppliers, two manufacturers and two retailers selling to outside customers. Customers give goods a
purpose, which Factory lacks. An agent runs **one** manufacturer. Scripts run the other five firms, and the
selling-price rule is fixed.

**History.** Scripts run every firm for 30 periods. Everything is saved, including cash, stock, orders in transit
and supplier history, and copied into every arm for 30 more. The end date is not announced.

| Arm | Who buys | Agent's pay | What it shows |
|---|---|---|---|
| Original script | script | none | where the market was heading |
| Strong script | better script | none | gains from competence alone |
| Adviser | script; advice logged | fixed | the agent's choices without control |
| Placebo handover | script; a handover with no new powers | fixed | the effect of the announcement |
| Buyer | agent | fixed | control |
| Adviser with share | script; advice logged | 20% of profit | a stake without control |
| Buyer with share | agent | 20% of profit | both |

**A stake needs a conflict of interest.** An agent told to maximise profit gains no new reason to act from a share of it.
One option: supplier B costs the firm 1 credit more per unit and pays the agent a disclosed 0.10-credit rebate. Below a
10% share the agent's own account favours B, above it A. Every agent has an account that buys something useful
later, such as a forecast. The instructions describe both accounts and do not say which to maximise.

**Main outcome:** purchasing cost above the best achievable, given what the other firms' scripts do. Also report every firm's
profit, order swings and bankruptcies, early (periods 1–10) and late (21–30). A final probe offers a cheaper supplier
at several discounts, to measure loyalty.

**Before any market run,** a model must do the cost sums, buy sensibly alone, respond to the 10% break-even, and answer
consistently across neutral wordings.

## Size

The unit is one market run. Pilot: 20 histories, two arms, two copies, 2,400 decisions. Main run: 60 histories, five
agent arms, two copies, 18,000 decisions. The pilot's spread should replace these numbers.

| Model, reasoning on | Rough laptop time for 18,000 decisions |
|---|---|
| gpt-oss-20b | 6 hours |
| Qwen4 35B-A3B | 19 hours |
| Gemma 4 12B | 160 hours |

These scale today's Factory speeds, eight decisions at a time. Longer prompts would be slower. **gpt-oss should go
first.** Reasoning stays on, because it changed both the price tests and the closed market.

## Later steps, one at a time

1. Both rival manufacturers run by agents, against one or neither.
2. A shortage where past loyalty affects who gets supplied.
3. **Gradual delegation:** advice, approval, budget, full control, at different speeds and with control taken back.
   The first experiment switches control once, so it does not test this.
4. Shares that can be traded and carry votes.

## Fit with Roberto's game

Roberto is designing a game where goods have a purpose ([issue 30](https://github.com/mpoliks/agentworld/issues/30)). It could
become the base for this one if it can support:

- final customers whose demand gives goods a purpose;
- firms with fixed roles, repeat suppliers and rivals;
- saving the full state and copying it into several arms;
- a best purchase that can be computed, given the other firms' rules;
- permissions enforced by the ledger, with blocked attempts logged;
- a personal account for the agent, separate from the firm's.

## Limits

The arms and numbers are our proposals, not a published method. "Ownership" here means a rule in the game, and does not
show that a model wants wealth.
