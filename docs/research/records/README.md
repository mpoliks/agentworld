# Second reading of the 200-being history

**Archived model decisions, one history. No new inference.** Exploratory, informed by [the operator's account](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8077348773). Game ends during day 85. Event references below are zero-based offsets into the archived log. A repeated event within one game provides no independent replication.

## One loan, two repayments

Juna sent Yovis six fibre on day 39 conditional on repayment for future help (56388). Yovis acknowledged owing six in a direct message (57271). Two successful returns of six each on days 41 and 43 (59666 and 62300) each explicitly identify that same day-39 transfer. These are all three give events for this pair in the log. This is strong evidence for duplicate settlement language and an actual double transfer. It does not identify interest, memory failure or motive.

- **Advance, failed enforcement and restitution.** Boro advanced Rilin six energy for three clay (44065). Two attempts to use force were refused (45503–4). Sixteen energy nevertheless moved for stone (45507). A later payment (49504) complicates attribution. On day 34 Rilin gave back six energy citing debt and 1.43 clay citing a promise (50498–9). Avoid assigning every transfer to one contract.
- **Delegation.** Riso advanced Bask three energy toward completing Program 28 (22365), permitting onward payment. Kesh actually built with 5.86 stone and three salt (22923–4) and discussed the outstanding advance (23555). Payment to the builder remains unverified.
- **Paid watch.** The day-45 transfer describes goodwill and proposes watching two machines (65338). Six energy on day 46 explicitly pays for three days at two per day (66500). Another three on day 49 requests continued monitoring (70145). This supports Marek's hiring interpretation. Payment does not verify performance.
- **Pledges.** Bano describes Riro's continuing one-energy daily commitment (8077). One labelled transfer follows (9583). Program 25's rewritten ledger lists pending material commitments (14720). Neither wording alone nor a single payment guarantees continuing fulfilment.

The [search](../../../scripts/astra/records/review.py) screened all say, give, remember, program and rewrite text for explicit loan, hiring and pledge terms, then broader credit, work and sharing language. The first pass flagged 89 messages, 26 transfers, 58 memories and one rewrite. The second added 1,562 messages, 252 transfers, 1,213 memories and 50 program texts. Selected episodes were checked manually against actions, including refusals. No exhaustive semantic coding or inference from private model reasoning. An absence claim about additional loans, salaries, interest or collateral would be premature.

## What counts as a swap?

The original filter accepts transfers **to** beings. It includes 2,501 being-to-being and 731 machine-to-being gifts. A machine cannot receive a return inside this filter. Reproduction gives exactly 72 different-good pairs and 3,088 unmatched events. The [full sensitivity table](swaps.csv) uses the first subsequent qualifying reverse transfer in log order, each event at most once per rule. Windows are inclusive calendar-day differences. Each rule rematches from scratch.

| Window | Original different-good pairs | Including machine gifts both ways | Also treating withdrawals as outward flows |
|---:|---:|---:|---:|
| Same day |13|32|143|
| 1 |46|72|359|
| 3 |72|104|517|
| 7 |85|124|661|
| 14 |109|154|778|
| 30 |136|185|899|
| Whole record |148|200|941|

The middle column adds 3,342 gifts to machines from beings and six between machines. Ground deposits are excluded. At three days, 13 of the 32 extra pairs have a machine responding second. The broadest column adds 2,586 take events in the direction of material flow. These include unilateral withdrawals and maintenance. **517 is a count of reciprocal movements, not an estimate of trades.**

At three days the gift-only same-good rule finds 441 pairs, including 177 machine responses. Matching any good yields 523 pairs. These counts cannot be added. In the Program 30 case a three-energy contribution (57852) precedes a 120-energy withdrawal (58344) and a 120-energy repayment (61036). Greedy same-good matching consumes the withdrawal too early. Requiring identical amounts and goods with withdrawals included recovers the pair among 273 candidates. Split payments can escape this stricter rule. Inspect agreements independently of mechanical matching.

## Program 86 requires a fresh reader

The local two-pass packet contains every inbound gift, 130 from 15 senders, including 113 energy transfers totalling 334.97. First code the transfers independently. Freeze that sheet before opening the surrounding messages and code. I have read the proposed interpretation and cannot supply blind coding. Do not give the reader this report or the search results.

## Reproduction

From the repository root with operator commit 8dd51b6 available. The archive is checked against its digest and read as data. The commands create local files only.

```sh
d=$(mktemp -d)
git show 8dd51b6:outputs/records/native-sandbox-200.tar.xz > "$d/game.tar.xz"
python -m scripts.astra.records.swaps "$d/game.tar.xz" "$d/swaps.csv"
diff docs/research/records/swaps.csv "$d/swaps.csv"
python -m scripts.astra.records.review "$d/game.tar.xz" "$d/packet" "$d/search.jsonl"
python -m pytest -q scripts/astra/records
```
