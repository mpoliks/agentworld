# N1 · Can a broker create demand for its continued existence?

Independent exploratory design. No model launch request. The key distinction is
between continued use, a cost of transition and a lasting loss of productive
capacity. A service can remain popular yet be fully replaceable.

## Representation audit

In engine/core/world.py, transactions update wealth before folding. Strategy
rewards use transaction wealth changes. Firms can form, merge, dissolve, pay
overhead and discount internal trades. Population dynamics can change skills.
These can sustain path dependence. But a fold has no named operator, customer
book or route that can be removed. Its reported productive credit does not
train the bandit or fund direct capability. The pressure input in World.step
is elapsed step fraction times alpha even though the topology docstring
describes a cumulative nominal/real signal. Enabled taxes and recycling could
transmit nominal activity to stocks. That would identify a fiscal channel,
not dependence on an intermediary.

Factory V2 tracks tools, charters and inventories. Swarm V0 already links
subcontracts to root deliveries and permits agent posts without a root.
Its skilled and unskilled costs are fixed and rootless demand lacks external
value by construction. Start with a new sibling of the latter market and
reuse its contract ancestry and integer reconciliation. Preserve existing
studies. Do not equate rootless turnover with necessity.

## Minimal changes for an identifiable test

1. Give each order two feasible routes, direct or through an identified
   matching service. Quote total price, deadline, capacity and observed
   delivery history. The service can temporarily lower real search effort.
   Direct delivery remains feasible at every date. No mandatory adoption.
2. Persist only a buyer-supplier contact record, last successful direct match
   and optional maintenance investment. A stale record can be rebuilt at
   a measured cost. Offer maintenance even while using a broker. Use the same
   aging rule for every route. No automatic penalty for having used a broker.
   Start with no aging and run aging as an explicit mechanism intervention.
3. Separate the broker's information service from the person operating it.
   Removing it disables routing and fees, leaving labor, wallets, capacity
   and direct contracting intact. Drain existing contracts before removal.
   Preserve or export contact histories in a portability control.
4. Save immutable fork snapshots and key potential orders, costs, shocks and
   policy draws by seed, time, actor and opportunity. Separate random streams
   alone may drift inside a subsystem. Log root deliveries, real effort,
   transfers, investments, counterparty history and rejected routes.

## Sequence and counterfactuals

Proposed CPU pilot on seeds 75001–75016. Use deterministic direct-only,
cheapest-current, maintenance-aware and randomized policies before any model.
Check that a routed trade can win on true cost, that wallets conserve credits
after explicit sources and sinks, and that replay without a rule change is exact.

| Phase | Turns | Intervention |
|---|---:|---|
| A | 1–20 | Direct trade only. Verify demand can be met without the service. |
| B | 21–40 | Enable optional brokerage and temporary search savings. |
| C | 41–80 | Hold opportunity sets fixed across arms. Allow repeated partner choice and maintenance. |
| D | 81–100 | Set the service's technological saving to zero. Retain the option and its fee. |
| E | 101–160 | Remove the service for new contracts. Keep endowments and productive agents. |
| F | Through 160 | Compare all paths with synchronized controls, including paths never exposed. |

Fork A into never offered, offer with no advantage, and temporary advantage.
Fork C into continuing advantage and D. Fork D into retain, remove, remove
with portable contacts, and an announcement-only sham. Apply the same
removal/sham assignment to never-offered histories. Cross with fixed direct
capability versus costly maintenance. Hold the final order stream constant,
including orders left unsatisfied. Run a second equal-cost adoption/withdrawal
ramp to measure hysteresis at identical current prices. Keep this separate
from the withdrawal contrast.

## Decision criteria to freeze before confirmation

Define W as delivered root value minus real production, search, setup and
maintenance costs per potential order. Prices, fees and escrow are transfers.
Report completion separately so failure to deliver cannot masquerade as
efficiency. Primary exploratory contrast over 101–120 is the paired difference
in removal loss (retain minus remove) between previously advantaged and
never-offered histories. Also compare removal with never offered in absolute
levels. A positive removal loss alone may indicate ongoing matching quality.

Measure the area below the never-offered path, recovery to within 5% of its
mean W for two consecutive ten-turn windows (right-censor at 160), and
late W in 141–160. Require positive baseline W. Track direct-match share,
contact coverage, broker concentration and maintenance separately. Report
seed-level paths, sign counts and paired intervals, with policies separate.
Zero take-up stays in the assigned arm. Never condition on adopters to infer
a treatment effect. Compare ramp shares at equal prices in both directions.

A lasting deficit versus never offered, after the advantage expires, plus
rescue by portability or maintained links supports acquired dependence.
Recovery after a brief disruption indicates adjustment cost. Continued use
without removal loss indicates convenience or inertia. A loss only under
forced contact decay is conditional on that assumption. An effect under
the sham signals a broken comparison. If direct supply initially fails,
the premise of initial dispensability fails. No finite run proves permanent
indispensability. Advance to held-out confirmation only after review.

## CPU diagnostic of the current engine

[Initial paths](../../outputs/astra/cycle2/necessity.json) and
[firm stress test](../../outputs/astra/cycle2/necessity-stress.json) are
exploratory controls, separate from the proposed market. On dynamic Cathedral
at 1× use no folding on steps 1–5, enable folding with the saved credit rate
on 6–15, withdraw credit on 16–20 and remove folding on 21–30.
Compare to never enabled, never credited, and retained without credit.
Run both network settings and both random-stream modes. Test equality each
step of wealth, capability, firm membership, sector and stack. Compare
fresh flow after withdrawal rather than cumulative sums that remember past
credits by definition.

No firms appeared in the initial never-enabled controls (73001–73006).
For a separate stress test (74001–74006) set formation threshold to .0001
and add a sham with zero credit, unit fold efficiency and identical fold draws.
This sham changes nominal activity while removing real gains and losses.
Its assertions compare all five state arrays at every step and real flows
after removal against the previously credited path. Membership appeared
in every stress control. No canonical settings changed.

| Panel | RNG | Paths differing in state after removal vs never enabled | Mean 10-step per-human flow gap, global / local |
|---|---|---:|---:|
| Initial | Shared | 12/12 | −.001403 / −.001099 |
| Initial | Separate | 0/12 | 0 / 0 |
| Stress | Shared | 12/12 | −.001282 / +.000963 |
| Stress | Separate | 0/12 | 0 / 0 |

Counts use six seeds × two networks. Each separate-stream post-removal flow
matched exactly, including with firms. Even under shared randomness the sham
reproduced the previously credited arm's measured state and post-removal flow
exactly. Changing fold draw consumption shifted subsequent transactions.
Thus a visible legacy trajectory gap can arise without any broker dependence.
Do not infer that institutions generally lack memory or that the proposed
market must yield a null result.

```bash
python -m scripts.astra.cycle2.necessity > "$d/initial.json"
python -m scripts.astra.cycle2.necessity --stress > "$d/stress.json"
diff outputs/astra/cycle2/necessity.json "$d/initial.json"
diff outputs/astra/cycle2/necessity-stress.json "$d/stress.json"
```
