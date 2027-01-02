# Open World 2101 · 30 days

**Exploratory audit of one published model history.** The log establishes movements of goods. It cannot establish intent, enforceability or what would have happened under another rule.

9 machines received direct inputs from multiple people. 7 delivered energy to at least one person. The public log contains 310 person-to-person gift rows.

## Production and distribution

Each contributor built the machine or stocked it directly, including via executed orders. The JSON separates gross construction and stock by material in hundredths and gives exact fractional shares. Pooling a unit of energy with a unit of ore would impose a price. Stock can also be withdrawn or built in later. Do not add those channels to infer net investment.

Energy concentration includes direct withdrawals and machine gifts. The Gini includes unpaid contributors and other recipients. HHI sums squared payout fractions. Both are undefined without a payout. The table shows survival and stasis (asleep among survivors) at the final dawn. The JSON also counts sleeping as a fraction of living contributor dawns after first input.

|Machine|Builders|Contributors|Alive|Asleep|Energy delivered|Largest recipient|Gini|HHI|
|---|---:|---:|---:|---:|---:|---|---:|---:|
|program 9|1|2|2|1|0.00|—|—|—|
|program 10|2|3|0|0|0.00|—|—|—|
|program 11|2|6|2|1|13.30|Sabe 4.20|0.495301|0.226977|
|program 12|1|2|0|0|1.74|Eir 1.74|0.5|1.0|
|program 15|7|8|2|0|119.04|Isko 118.04|0.87185|0.983305|
|program 18|5|8|1|1|7.50|Yule 5.50|0.785185|0.564444|
|program 20|2|7|2|2|5.62|Lumo 5.40|0.845958|0.924773|
|program 24|2|4|4|2|28.00|Toll 22.00|0.685714|0.642857|
|program 26|5|8|1|1|18.71|Juna 7.50|0.635863|0.265363|

### Why the definition of a helper matters

On [the original reading](https://github.com/mpoliks/agentworld/issues/56#issuecomment-8297568240) eight helped Isko and six helped Brim. Only Brim built or stocked program 19 directly. People can help through a builder, but the ledger cannot earmark a gift to that builder. We count both direct contributors and anyone giving to the founder, excluding the founder. The early screen stops immediately before the first energy payout in log order.

|Pump|Founder receipts / paid out|Helper survival early|Helper survival all dates|
|---|---:|---:|---:|
|program 15 (Isko)|118.04 / 119.04|1/8|2/9|
|program 19 (Brim)|92.00 / 93.60|3/5|4/6|

Both pumps paid one person almost everything. Neither uniform time rule recovers both reported survival denominators. A purpose-by-purpose reading is needed. Gross payouts can include deposited energy, and subsequent gifts by operators may come from any source.

## What people said and what moved

A first-person verb screen on speech, signals, written lines and signatures includes offers, rates and conditional terms. Parse an immediately specified amount, material and named beneficiary or sole listener. Match the first unused exact transfer with the same direction later in the log and strictly later on the clock. Only executed give/take records count. An order tally must start later and match in aggregate. Split amounts, ties, multiple clauses, implied names and anonymous audiences limit recall. A match alone cannot show acceptance. Unmatched terms may be declined, conditional or censored.

Of 179 verb hits, 112 lacked parsed terms and 22 were ambiguous. 41 had no exact match and 4 yielded candidate legs. Event indices start at zero. Reverse event IDs are contextual leads within one calendar day either side of the transfer, after the language.

|Words → transfer|Participants|Goods|Days later|Reverse IDs|
|---|---|---|---:|---|
|10704 → 11047|Crue → Ulmo|1.00 sulfur|1|[]|
|12042 → 13475|Lorn → Toll|0.60 sulfur|3|[12941, 13448]|
|12352 → 12529|Toll → Kern|1.00 energy|0|[12543]|
|15522 → 15565|Kern → Xani|1.00 sulfur|0|[]|

For example, Toll gave Kern 1 energy at 12529 and Kern gave Toll 0.60 sulfur at 12543. In contrast, 11047 captures only sulfur in a bundled offer. The energy followed at 11048. Each match concerns a single leg. Contract performance requires checking every term.

## Geography and information

Connect participants at the first closing dawn by maximum coordinate distance and keep components of at least three. Labels are proxies for origin. Participants outside these groups and later arrivals are excluded. A meeting is a dawn observation within two tiles, so intervening encounters can be missed. 822 broadcasts have no named listeners. There were 0 signal chains and 0 writings with people from multiple components at radius eight, including readers. This is shared contact with a text, which can happen at a fixed stele without transfer.

|Radius|Groups|First named message day|First meeting dawn|Named cross-group edges|
|---:|---:|---:|---:|---:|
|4|4|6|8|18|
|8|4|5|8|20|
|12|4|5|8|20|

A relay can be discovered between dawns. Exact first knowledge is absent. We report proximity and ground surveys within eight tiles separately from completing a relay.

|Relay|First nearby dawn|First nearby survey day|Deposits|Completions|
|---|---:|---:|---:|---:|
|1|9|10|0|0|
|2|16|16|0|0|

## Chemistry and institutions

55 successful reactions and 45 failed reactions, with 109 additional refusals. 0 matched the six fixed recipes. 55 were custom. 6 used a previously observed output name. Depth follows first observed recipes. 2 product names have multiple recipes. In 2101 the older chemistry allowed name collisions. Recursive candidates do not prove physical lineage.

|Trait|Successful blends bearing trait|Explicit use effect|
|---|---:|---:|
|medicinal|12|1|
|volatility|37|0|
|optics|19|0|
|resonance|18|0|
|edge|20|0|
|mark|11|0|
|durability|6|0|
|insulation|11|0|

Effects count only explicit use events. Passive benefits such as insulation lack an activation log. Repair remains a separate effect because more than one trait can enable it.

0 anomaly events, 0 ruptures, 0 force actions and 0 resolved blows. 0 joint lock events including 0 transfers. 0 sealed designs transferred among at least three people. 0 machine custody transitions. 0 directed energy links with positive transfer losses.

The 2101 freeze predates the new custody, seal and wire extensions. Structural zeros cannot test uptake. A released writing can be returned without redemption. A network edge cannot prove clearing of obligations.

## Discourse

Public speech, signals, writing and signing only. The repository tokeniser keeps alphabetic runs of at least three characters. Average type-token ratio and Shannon entropy over full 400-token blocks. The non-logistical share uses whole messages with at most one logistics regex hit. Dropping tails and changing speaker composition can change these descriptors.

|Days|Blocks|TTR|Entropy in bits|Non-logistical share|
|---|---:|---:|---:|---:|
|1–10|64|0.523|7.186|0.682|
|11–20|34|0.512|7.144|0.668|
|21–30|17|0.54|7.252|0.59|

## Reproduction

Run `python -m scripts.swarm.native.open_world_audit` from the repository root. The daily JSON contains exact shares, day-end populations before subsequent arrivals, and source event references. Source SHA-256 `f773f413ca7b8ad51f426204efc4956552d63c133c9752dfbc23689fc39b0a83`.
