# Homes exchange | H6

## Model decisions · fixed comprehension questions

Only Inkling met the [frozen gate](../plans/homes_understanding.md) at e88f5b0. Each model saw the same twelve unreserved states from each side. Each case required eight correct fields and normal completion. These are paired questions with stipulated values, with one response per perspective. A pass establishes performance on these questions alone. Willingness to trade, coordination and comprehension of reservation remain open.

| Model | Seller /12 | Buyer /12 |
|---|---:|---:|
| Inkling 2 Mini | 12 | 12 |
| Qwen4 35B | 11 | 9 |
| MiniMax M3.1 Flash | 9 | 10 |

[Case errors and costs](homes_understanding.json). Qwen seller 1 reached the token limit. Its buyer errors involved own benefit once and the seller's blue balance twice. MiniMax failed cases 2 and 3 from both sides and 7 as seller. All-field failures can reflect an unreadable answer. The score cannot identify their reasoning. All 72 routes matched, no retries or unresolved charges. Total USD 0.01300074. Cache-only replay reproduced the summary byte for byte with the protocol command omitting `--spend-approved`. Raw replies remain private.

## Scripted simulations — no LLM decisions

Exploratory accounting sensitivity on 38615cb. Run `python -m scripts.astra.commitment_probe` with assertions enabled. One synthetic map 882991, four swarms of twelve, two co-located traders. Single public offer, compulsory attempt after idle upkeep, zero thinking cost. The 144 fixtures per rule cross seller amber (10,15,20,30), offer (5,8,10), blue price (1,3,5) and nights (1–4). Early fixtures exhausted payment or wake resources. To isolate fulfilment, both sides start with 60 blue and buyer with 15 amber. We assert payment capacity, awake traders, open offer and conservation. These deliberately asymmetric stores favour buyers. Counts are deterministic examples, with no sampling inference.

| Rule | Settled /144 | Delivered original quantity | Both gain, free stock | Both gain, including reserves |
|---|---:|---:|---:|---:|
| Plain |72|72|0|0|
| Smaller plain offer |72|0|0|0|
| Held |144|0|144|1|

Raw amber loses 6% nightly rounded up to a hundredth. Held offers shrink at unchanged blue price. The smaller plain control promises the known eventual held amount from the outset. Matching quantity alone left the settlement count unchanged here. Forced acceptance isolates ability to deliver. It reveals nothing about intent.

[Watched.do_answers](../../scripts/swarm/native/homes_run.py) measures changes in immediately usable stores. The giver has already set aside the goods. For a second benchmark, include the surviving reserve in pre-swap seller stock as if released immediately, keeping the same saturating coverage formula, body size and rounding. With 10 amber offering 5 for 1 blue after one night, 4.70 arrive. Buyer coverage rises 0.1329. Seller coverage rises 0.0013 against free stock and falls 0.2567 against release. Neither measure captures earlier upkeep costs or lifetime welfare.

Keep the [Offers](../plans/native_offers.md) settlement and conditional awake-day tests unchanged. Label the descriptive mutual-gain count by baseline. In a separate analysis retain posted and delivered amounts, buyer attempts, seller availability and both coverage changes. The magnitude in actual games is unknown.
