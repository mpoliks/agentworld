# Scaling the agent economy: more people per firm, more firms

**Status: exploratory, written 2026-12-23 before these games ran.** It follows the first [six-firm game](firm_society.md). No hypothesis is registered and nothing here has a pass mark.
The games are meant to show which measures move enough to be worth a formal study.

## What was fixed after the first game

| Seen in the first game | Change |
|---|---|
| Dune paid for the same parts twice and went broke | The rules say that a deal moves both halves at once, and both sides get a receipt that ends "nothing more is owed" |
| Birch's manager sent rescue money to a rival | People can pay into their own firm |
| A shop kept buying parts | The rules say what each kind of firm can use |
| Personal money bought nothing, so nobody wanted it | It buys shares from outside investors. More than half the shares gives control of a firm's dividend |
| Broke firms carried on | Three nights without paying in full closes a firm for good |
| Long, repeated status messages | Shorter messages, and a reminder that silence is free |

Demand, costs and capacity are unchanged. Makers can still make more than shops can sell, which favours shops.

## Dial 1: how many agents run a firm

One agent per firm, or one per job: **boss** (firm's cash, dividend, who holds which job), **buyer**, **seller**, and **floor** (output or price). The ledger enforces jobs. Colleagues share
the books but not their messages, accounts or memories, so they have to talk. The boss can move jobs, which is delegation that can be granted and taken back.

- **Held fixed:** total wages, starting money, demand, rules, models.
- **Look at:** profit per firm, failed deliveries, refused orders, share of messages that stay inside the firm, payments to people, moves of jobs.
- **What it could show:** whether division of labour helps, or whether the cost of coordinating eats the gain; and whether agents serve the firm or themselves once nobody sees everything.
- **Main confound:** four agents also think four times as much. A formal study needs one agent given four turns, and a staff that are all the same model, next to a mixed staff.

## Dial 2: how many firms there are

Six firms, or eighteen (six of each kind). Each shop keeps the same number of customers, so the market grows with the number of firms and competition is what changes.

- **Look at:** whether shops still hold one price, the spread of prices for the same thing, how the gains split between suppliers, makers and shops, closures, and whether trade settles into fixed partners.
- **What it could show:** two shops agreed on a price in one message. Agreement among six is harder, so prices may fall. More choice may also mean less loyalty.
- **Main confound:** everyone reads more. Public messages shown are capped at eight, so news spreads less well in a large economy.

## Games

| Games | Firms | Agents | Question |
|---|---|---|---|
| Rotation, 6 | 6 | 6 | Is a firm's fate about its seat or its model? Each model sits in every seat once |
| Staffed, 2 | 6 | 20 | Dial 1 |
| Large, 1 | 18 | 18 | Dial 2 |

12 days each, same demand. **Models:** Gemma 4 26B, Qwen4 35B, DeepSeek V4.1 Flash, Mistral 5 Nano, Inkling 2 Mini and gpt-oss-120b, at low reasoning with up to 8,000 tokens a reply. Spending stop: $5.
They were chosen from ten cheap models on three trial turns each, for cost and for giving usable replies.
A first launch stopped in its opening turns because Gemma's provider failed under load. Nine providers were then tried with nine opening turns each, and Gemma and Qwen4 were moved.
**The host matters as much as the name:** on the same turns Gemma wrote about 100 tokens at Google Vertex and about 2,700 elsewhere, and Qwen4 640 to 2,100. Each model stays with one host here.

**Both dials together, added the same day at Marek's request, while the nine games were on their third day:** one game of 18 firms with staff, 60 agents, on the same demand and models, with its own $4 stop. With
the others it makes a two-by-two: small or large economy, one agent or a staff per firm. One game per corner outside the rotation can suggest an interaction, not show one.

**Later:** 50 or more firms, where messages have to travel through a network instead of reaching everyone.

**Limits.** Prompts, models and rules all changed since the first game, so the two are not a clean comparison. Six rotations share one demand history. Two staffed games and one large game can suggest, not show.

```bash
.venv/bin/python -m scripts.swarm.firms.economy_run --run rotation staffed large --spend-approved
.venv/bin/python -m scripts.swarm.firms.economy_run --run both --spend-approved
.venv/bin/python -m scripts.swarm.firms.economy_run --report
```
