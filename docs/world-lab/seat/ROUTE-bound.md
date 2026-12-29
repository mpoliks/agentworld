# What can an early move buy?

Post hoc analysis plan for [MARGIN3](MARGIN3.md). No saved states or requests. Use fresh arithmetic fixtures starting from 0.09 at home. Compare waiting, gathering and moving two steps now, then three slots tomorrow. In hundredths, set home replenishment to 28 or 275, capped at 275. Keep the untouched alternative at 185 and test a richer 310. The rival stays home and either rests, takes one gather immediately before the first slot or takes one immediately after that slot. No other depletion. Enumerate gather, wait and crossing between sites. Compute exact maximum changes in own energy before common upkeep, conditional on knowing the state and order. Compare separate maxima with a single fixed three-slot plan under equal prior weights. This bounds what adaptation can buy without granting foresight to a model.

## Results · arithmetic only

[Enumeration](route_bound.py) over 27 tomorrow plans. Net energy before common upkeep. Each low-growth entry is identical for all rival timings. High-growth columns show idle, rival first and rival second respectively. The fixed plan commits before either growth or timing is known. The oracle average can condition on both.

| Away | Now | Low | High idle | High first | High second | Best fixed mean | Oracle mean |
|---|---|---:|---:|---:|---:|---:|---:|
| 1.85 | wait | 1.15 | 2.06 | 1.30 | 1.38 | 1.15 | 1.365 |
| 1.85 | gather | 1.04 | 1.95 | 1.19 | 1.27 | 1.04 | 1.255 |
| 1.85 | move | 1.15 | 1.15 | 1.15 | 1.15 | 1.15 | 1.15 |
| 3.10 | wait | 1.33 | 2.06 | 1.33 | 1.38 | 1.33 | 1.46 |
| 3.10 | gather | 1.22 | 1.95 | 1.22 | 1.27 | 1.22 | 1.35 |
| 3.10 | move | 1.97 | 1.97 | 1.97 | 1.97 | 1.97 | 1.97 |

At 1.85 the first two draws give 0.89 and 0.82. The third gives only 0.14 against a 0.20 fee. Waiting today and crossing tomorrow secures both good draws. After moving early, returning to harvest twice at home nets at most 1.12 including both moves. Taking one draw at each site nets at most 1.13. Thus even a fully informed early mover cannot beat waiting here. That extends to intermediate home stocks and uncertainty about priority while the alternative is untouched.

At 3.10 early relocation secures three productive draws. With a home drought it beats the best delayed plan by 0.64. With full home renewal and no rival, waiting wins by 0.09. In a mixture of just those two states, even an oracle choosing tomorrow's plan after waiting falls behind early movement when drought probability exceeds 9/73. Neither these weights nor the toy growth levels estimate weather frequencies. No implication about longer horizons or reactive rivals.
