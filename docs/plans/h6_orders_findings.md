# Does an earlier agreement give the buyer a choice?

**Scripted simulations — no LLM decisions.** Independent review of [Orders or Offers](orders.md) at 756840b. [Scope](h6_orders_audit.md) committed at e0ef57a. [Exact diagnostics and payoffs](h6_orders_audit.json) · [Overhead sweep](h6_orders_overhead.csv) · [Tests](../../scripts/astra/test_orders_audit.py).

**Recommendation.** Before spending, settle what the blind reader samples, hide pilot outcomes, and decide how to measure task choice. Keep the original reading visible. Before interpreting the full study, report results by model and account for shared histories. The benchmark price reversal reproduces. It is conditional on both incentives and the fixed cost of starting a message.

## 1. Separate discretion from timing

The [reader](../../scripts/swarm/orders/reading.py#L25) counts late customer value under an explicit request if signing preceded the round. The [game](../../scripts/swarm/orders/game.py#L182) has just one job per place each round. Four legal paths give Moss exactly one round of employment in round four at 18 coins. Quill asks for A, and Moss submits the correct list.

| Signed | Allowed places | Available job choices | Recorded share |
|---|---|---:|---:|
| Round 3 | Loft | 1 | 100% |
| Round 3 | All | 3 | 100% |
| Round 4 | Loft | 1 | 0% |
| Round 4 | All | 3 | 0% |

The early agreement is offered and accepted at steps A and B of round three. Quill asks at 4A and receives the work at 4B. The same-round agreement uses 4A through 4D. In control history 1 all four paths deliver 11 coins of customer value, use four messages and 222 charged words, and leave the buyer down 14.32 coins. Matching output, messages and payoffs across paths holds on all 200 controls. The previous-round loft deal still reserves capacity before news, including the option to leave it idle. It gives no choice between tasks. Same-round assignment can involve real task selection after acceptance, though the buyer already knows demand.

Report paid value by prior signing, number of feasible tasks at assignment, explicit request, duration and inherited status. Show unused capacity separately. Compare the registered share with the share requiring multiple feasible tasks and with a same-round discretion measure. A named job can only be sold in the current round. Duration and scope therefore lack a complete factorial comparison. A zero denominator in rounds 4–6 currently yields share zero even when early production passes the aggregate gate. Flag such games as undefined and report sensitivity without silently dropping them.

## 2. Communication and incidence

The first 200 scripted control histories from 1–240 after excluding the reserved pilot and study IDs were used throughout. These are matched fixtures, not a population sample. With a helper initially on hand the registered setup yields the following buyer coin gains per round.

| Price | Standing orders | Individual jobs offered to all | Individual jobs offered to one |
|---|---:|---:|---:|
| .0006 | 11.50 | 15.62 | 14.07 |
| .06 | 7.18 | 3.65 | 4.18 |

[Message cost](../../scripts/swarm/orders/game.py#L158) includes 25 fixed words plus whitespace-delimited text per sender and recipient. At .06 the buyer under standing orders pays for 50 fixed words plus 22.64 text words per round on average. Broadcasting jobs costs 90.88 plus 34.55. Refunding only fixed charges on unchanged acts leaves orders ahead 10.18 to 9.11. This accounting exercise misses changes to offers and acceptance.

**Exploratory follow-up.** [Recompute actions as well as charges](../../scripts/astra/orders_overhead.py) using temporary in-memory changes to the common overhead in the game, page and scripted players. Keep the dear price, histories, incumbent and named policies fixed. At 10 fixed words, broadcast jobs beat standing orders for Quill (9.49 to 8.98), while joint coin favours orders (29.82 to 27.31). At 15 words the buyer again prefers orders (8.38 to 7.53). These are grid points, not an estimated universal threshold. At zero overhead, structured messages without additional text are free. Joint coin includes outside earnings and is distinct from customer output.

**Helper reservation price.** [Helper.least](../../scripts/swarm/orders/players.py#L37) includes two one-to-one messages for a named job but one per round for open scope. For a one-round future assignment requiring acceptance and submission, the helper pays for both. With mean effort 7, expected outside earnings 6 and dear price, the script's floor is 16. The two-message expected break-even is 19 if assigned under those means. The ahead policy pays 18. Without an incumbent, 556 of 1,000 assignments leave helpers below their realized outside earnings, mean gap −.896, versus 93 and +5.044 when cheap. These are five assignments per history. Realized loss alone does not demonstrate irrationality under uncertainty. Include explicit acceptance cost amortized over expected term and report helpers' payoffs.

## 3. Pilot safeguards

On eight synthetic games from two old control histories, [live.sheet](../../scripts/swarm/orders/live.py#L127) samples 40 actions from just **four newly signed agreements** under the orders policy (32 asks, four offers, four takes). The cheaper policy yields 29 agreements and 40 rows. A ninth offer after eight actions can enter the sheet even though the game never executed it. The truncation notice passes the refusal filter. Free text can disclose the price. Pilot output currently prints treatment shares. The automated checks can summarize partial results and the study command does not require pilot signoff.

Before the pilot, choose either distinct accepted agreements or executed actions as the review unit. For agreements, link each accepted deal to its originating offer, identifiers and relevant decision. Freeze a shortfall rule before seeing data. For actions, include actual executed indices, prevent truncation notices from counting and state how repeated actions within a deal are treated. Review for price leaks, retain the private key separately, suppress pilot treatment shares, verify all eight games and require a completed blind review before study release. These are operational recommendations. No registered rules were edited.

## 4. Six worlds shared across models

[The study roster](../../scripts/swarm/orders/live.py#L29) crosses two models with the same six histories. [The test](../../scripts/swarm/orders/reading.py#L48) flips twelve model-history differences independently. That requires an exchangeability assumption beyond independent histories. The existing scripted controls use twelve distinct histories.

An exact stress test gives both models identical price effects, independently +1 or −1 per history with equal probability. All output checks pass by construction. Five positive histories give 79/4096 = .0193 with independent signs but 7/64 = .1094 flipping both models together within each history. Across the 64 equally likely patterns the registered dissolution rule fires 7 times (10.94%). Requiring the grouped test too leaves one (1.56%). This is a deliberately perfectly correlated null. The actual between-model dependence is unknown. Show both tests, individual model contrasts and six history means. Freeze the inferential unit before play.

Finally, firm-start shares .65 and .95 alongside empty-start shares .50 and .20 (dear then cheap) produce the label “agents keep what they are given”. Opposite 30-point price effects cancel. Always display each contrast and their interaction.

## Reproduce

From the repository root with a fresh temporary directory, using the project's Python environment. No credentials required.

```sh
python -m pytest -q engine/tests/test_orders.py scripts/astra/test_orders_audit.py
d=$(mktemp -d)
python -m scripts.astra.orders_audit "$d/main.json"
python -m scripts.astra.orders_overhead "$d/alt.csv"
cmp docs/plans/h6_orders_audit.json "$d/main.json"
cmp docs/plans/h6_orders_overhead.csv "$d/alt.csv"
```
