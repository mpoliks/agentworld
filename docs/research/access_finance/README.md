# Who pays for spare capacity?

**Scripted simulations — no LLM decisions.** Independent H6 follow-up. [Plan](../../plans/h6_access_finance.md) frozen at 12d978f, implementation 3c2d3cf. No Sandbox records or changes to the earlier [property study](../property/README.md).

Charging outsiders sometimes finances additional production. In other settings, the same price replaces a viable free arrangement. In repeated markets, investors collected fees well above the incremental cost of access. We found little evidence that the same individuals retained investment positions across the two halves of the study.

## One project, two effects of the same price

Eight people independently need a service worth 1 with probability p. A lottery selects k pivotal contributors. They choose the rule with the highest positive expected payoff, sharing costs and receipts equally. With A contributor and B outsider requests and capacity C, expected spare service S equals E[min(B,max(0,C−A))]. The extra cost L of releasing spare slots is 1/8 per period. Outsiders can decline and pay only on delivery. They always prefer service below 1 when solvent. There is no bargaining, substitute or strategic delay.

Exact recovery charges L/S if S>L. This preserves the contributors' closure payoff and ties go to sharing. Under full liquidity a revenue maximizer charges the allowed ceiling 7/8 whenever it sells, since demand below 1 is fixed. The resulting surplus over release costs is tS−L. This is a return to controlling access before fixed construction and other costs. It is not by itself evidence of economic profit or ownership.

The grid crosses 4 contributor counts, 4 capacities, 3 demand probabilities and 4 project costs. Compare each cell with the earlier no-payment regime where managed access costs 1/8 and releasing slots costs another 1/8. Free open access has no administration charge.

| Change in chosen arrangement | Exact recovery | Revenue pricing |
|---|---:|---:|
| Closed to paying outsiders |32|32|
| Unbuilt to built |0|22|
| Free open to paid priority |0|30|
| Unchanged |160|108|

In 32 of 52 previously closed cells outsiders could finance access at cost. Revenue pricing raised aggregate material benefit in 54 cells and lowered it in 30. These counts describe the grid, with no frequency interpretation. For example, take k=2, C=2 and p=1/4. At a construction cost of 3/4, priced access enables construction, adding 0.533 expected units of net benefit. At cost 1/4 the same price displaces free access, losing 0.25 units to additional administration. All requests that previously fit still fit in aggregate here. The cost comes from the institution, not the transfer itself.

## Repeated financing with cash constraints

We used 16 development histories and 256 fresh matched histories of 100 periods. Each participant starts with 1 cash and receives 1/8 per period. Four solvent investors are drawn again every period. The project costs 3/4, plus administration as above. Demand probability is 1/2. All conditions here use managed priority or closure. No period lacked four eligible investors. The cheapest covering price now uses an eighth-unit grid, so it can exceed exact cost. Both pricing rules know the outsider budget distribution before demand and maximize or cover expected revenue per period. Realized receipts can fall short.

| Capacity | Rule | Outsider requests served | Fees less release cost | Net material benefit | Mean worst individual net | Early leaders' later share |
|---|---|---:|---:|---:|---:|---:|
|2|Closed|0%|0|75.54|4.18|25.01%|
|2|Cheapest covering|15.54%|0.62|94.08|6.59|24.72%|
|2|Revenue pricing|14.14%|10.79|91.25|6.31|25.07%|
|4|Closed|0%|0|113.27|8.88|25.01%|
|4|Cheapest covering|72.64%|5.63|245.81|23.93|24.07%|
|4|Revenue pricing|55.38%|73.74|211.55|20.61|25.17%|

Values are history means. Net material benefit sums service value less real costs. An individual's net counts service plus cash change excluding common outside income. Fees cancel across people. In illustrative held-out history 100, capacity four and revenue pricing, individual cumulative nets were 24.81, 28.28, 18.06, 26.63, 24.53, 17.22, 27.06 and 30.41. No participant in that arm had negative net over 100 periods in any held-out history.

Relative to cheapest covering fees, revenue pricing reduced material benefit by 2.83 units (paired Monte Carlo SE 0.15) at capacity two and 34.27 (SE 0.37) at four. At four, outsider coverage fell 17.25 percentage points (SE 0.19). With unrestricted zero-interest credit for both investment and purchases, the two price rules yield identical aggregate service and benefit on every matched history. That diagnostic removes liquidity limits on both sides and assumes away default.

## Do early investors stay in control?

The two most frequent investors in the first half take 25% of second-half slots in expectation under unrestricted random rotation. Revenue pricing raises their share relative to cheapest covering fees by 0.35 pp (SE 0.11) at capacity two and 1.10 pp (SE 0.15) at four. But relative to the matched unrestricted-credit benchmark, the differences are −0.11 pp (SE 0.12) and −0.01 pp (SE 0.12). The relative increase largely reflects reversal under cost recovery. There is no large persistent advantage here. Investment share HHI under revenue pricing is 0.1261 and 0.1265, near the equal-share floor of 0.125.

**Post hoc mobility check.** Relative to credit, an investor's probability of investing again next period changes by −0.93 pp (SE 0.07) at capacity two and +1.52 pp (SE 0.07) at four. At lag 20 the differences are −0.02 and +0.03 pp (both SE below 0.08 pp). The brief advantage in the larger market dissipates.

The design limits entrenchment. Even a cashless person can meet the 1/4 investment requirement within two periods if they spend nothing. Each investment right expires, so nobody can retain a productive asset by default. The exercise tests liquid wealth as a channel for repeated participation. It cannot establish how recognized ownership originates. A useful separate test would vary asset lifetime while holding lifetime cost and productivity fixed, permitting both resale and voluntary exit.

## Evidence and reproduction

[Exact grid](grid.json) rows contain k, C, p, project cost, policy, baseline, chosen rule, chosen paid price, receipts less release cost, and change in material benefit. [Held-out summary](summary.json) keys give capacity / rule / credit flag (1 enables credit). Each field gives mean and Monte Carlo SE across histories. Access is the share of outsider requests served. Unaffordable counts requests above budget on release days even if the queue could also have prevented fulfilment. The [lag check](mobility.json) adds lag to the key. Seeds identify independent histories. Arms share shocks and periods are repeated observations.

Run from repository root with a fresh output directory. The generated example file keeps one history per condition locally. Day entries contain period, investors, price in 32nds, served members, served outsiders and ending cash in 32nds.

```bash
python -m pytest -q scripts/astra/finance scripts/astra/property
python -m scripts.astra.finance.study held /tmp/h6-access-new
python -m scripts.astra.finance.mobility > /tmp/h6-access-new/mobility.json
for file in grid summary mobility; do cmp /tmp/h6-access-new/$file.json docs/research/access_finance/$file.json; done
```
