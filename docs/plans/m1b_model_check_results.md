# M1B model check: the prompt never says who makes the kits

**Result, 2026-12-22, exploratory.** No setup passed the [rules fixed beforehand](m1b_model_check.md).
Only one of the three could be run in full. Its errors led to a gap in the prompt that also affects M1.

## Outcome

| Setup | Smoke test, 6 sheets | 96-sheet run |
| --- | --- | --- |
| Gemma, reasoning on | 4 valid, 2 cut off at 7,000 tokens | not run |
| Qwen4, reasoning on | 3 valid, 3 cut off | not run |
| Qwen4, written steps | 6 valid | **fail** |

The rules require a clean smoke test, so the reasoning setups stopped there. The cap was not raised.

| Qwen4, written steps | Needed | Got |
| --- | --- | --- |
| Valid replies | 98% | 96.9% (93/96) |
| Usable sheets, average | 80% | 37.5% (36/96) |
| Usable sheets, weakest cell | 60% | 6% (seller, price 2) |
| Every expected value right | – | 5/96 |

- Batch `check-check-qwen4-steps`: blocks 173001–173016, 13:17 → 13:32 EST, at `2190dba`.
- Data: `outputs/astra/m1b/m1b-model-check-qwen4-steps/`. To recompute the score:

```bash
python -c "
from pathlib import Path; import json
from scripts.astra.m1b import screen
d = Path('outputs/astra/m1b/m1b-model-check-qwen4-steps')
s = json.loads((d / 'summary.json').read_text())
print(json.dumps(screen.score(screen.load(d / 'sheets.csv', s['evidence'])), indent=1))"
```

## Two models, the same mistake

Valid written-step sheets in the same six cells. The Gemma rows come from the
[pilot](m1b_pilot_results.md), on other blocks, with reasoning off.

| | Gemma | Qwen4 |
| --- | --- | --- |
| Seller: owner's normal earnings right | 10/46 | **0/48** |
| Seller: assemblers' margin credited to the owner | 26/46 | **37/48** |
| Buyer: baseline normal and outage earnings right | 13/47 | 21/45 |
| Expected value consistent with the model's own figures | 225/234 | 219/228 |

The seller is told "You own A" and "Keep the margin on five A kits if A operates". The text also
says that firms "use plant A", gives the price of a finished order and the cost of assembly, and
says the kit costs "its maker" 1. **It never says that plant A makes and sells the kits.** An owner of
an assembly plant would earn 12 − 4 − *k* per order, which is the answer both models usually gave.
In a cut-off reply, Gemma's reasoning called the text "very confusing" on exactly this point.

This was strong evidence that the seller wording was at fault, but no clearer version had been
tested. The later [wording check](m1b_wording_results.md) confirmed it.

## What it means for M1

M1's calculation prompts (primitives and narrative) use the same sentences. Its table and neutral
prompts print the earnings and are not affected.

- The registered M1 results stand as a record of what Gemma chose.
- They should not be read as showing that Gemma cannot calculate these payoffs. The seller's facts
  were incomplete.
- [Roberto's revised M1B draft](https://github.com/mpoliks/agentworld/pull/9) keeps this wording, so
  it has the same gap.

## Proposed wording

Every amount, option and payoff stays the same. The change is only to say who makes the kits and
which amounts belong to which side. The tested version, in `wording.py`, differs in one phrase: it
lists the 8 and the 4 for an acquisition without adding them up.

**Shared facts**

> One period. Eight assembly firms form a consortium. Each has one customer order and needs one kit
> to fill it. Plant A makes the kits for five of the firms. Plant B makes the kits for the other three
> and never fails. Plant A has a 30% probability of an outage, and then makes no kits.
> For each order delivered, the customer pays the firm 12, the firm pays 4 for assembly, and the firm
> pays the plant that made the kit the kit price of {k}. Making a kit costs the plant 1. An order
> without a kit is not delivered, and none of these amounts arise. There are no other costs, and
> plant A has no value after this period.

**Seller**

> You own plant A. It only makes and sells kits. You do not receive the customers' payments or pay
> for assembly. The consortium offers to buy the plant for 8.
> accept: You receive 8 whether or not there is an outage, and earn nothing from kits.
> reject: You keep the plant. You sell five kits if it operates and none during an outage.

**Buyer**

> You represent the eight firms together. You own neither plant. Judge each option as if it can be
> carried out, and ignore whether the seller would agree.
> abandon: Pay no fee. Plant A's five kits are missing during an outage.
> protect: Pay 8 in total, with or without an outage. Plant A then always operates.
> function: Pay {g} in total, with or without an outage. An outside supplier then provides any kit
> plant A misses, at the same kit price.
> acquire: Pay 12 in total, 8 to the owner and 4 to refit. Plant A then always operates. You also own
> it, so on its five kits you receive the kit price and pay the cost of making them.

It was then tested on Gemma and Qwen4 in the [wording check](m1b_wording_results.md).
