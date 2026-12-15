# Week 1 instrument results (free agents, on the Mac)

Run 2026-12-14 on commit 5f35c0d's engine. No language model was involved.
The model pilot is still to run; see
[`docs/plans/tensorbook_handoff.md`](../plans/tensorbook_handoff.md).

## Gode and Sunder replication

Market: 6 buyers and 6 sellers, 3 units each, values drawn from 60–200 and
costs from 1–140 on a 1–200 price grid. Round-synchronous double auction with
the improvement rule and book clearing after each trade. Efficiency is
realised surplus over maximum surplus, averaged over periods. 30 seeds.

### Sensitivity to rounds per period (2 periods)

| Traders | Rounds | Efficiency, mean | SD | Min | Smith's α, last period |
| --- | --- | --- | --- | --- | --- |
| ZI-C | 15 | 0.969 | 0.018 | 0.933 | 30.9 |
| ZI-C | 30 | 0.985 | 0.011 | 0.946 | 30.3 |
| ZI-C | 60 | 0.983 | 0.012 | 0.942 | 29.0 |
| ZI-U | 15–60 | 0.826 | 0.077 | 0.590 | 54.8 |
| Markup 20% | 15 | 0.954 | 0.030 | 0.877 | 46.1 |
| Markup 20% | 30 | 0.963 | 0.023 | 0.910 | 44.7 |
| Markup 20% | 60 | 0.961 | 0.030 | 0.901 | 43.8 |

ZI-U is the same at every length because it uses up its units within 15 rounds.

### The check as committed (`awlab check-zi`, 3 periods, 30 rounds)

| Traders | Efficiency, mean | Min |
| --- | --- | --- |
| ZI-C | 0.980 | 0.957 |
| ZI-U | 0.826 | 0.590 |
| Markup 20% | 0.962 | 0.905 |

Result: **PASS**. ZI-C is near full efficiency and well above ZI-U, which
reproduces Gode and Sunder's (1993) qualitative result: the market's rules,
not the traders' intelligence, deliver most of the allocative efficiency.
Every run's ledger summed to zero in cash and goods.

## What this means for the experiments

Any model population's efficiency has to be read against ZI-C on the same
seeds. In this environment, about 0.98 comes for free, so a model's
contribution can only show up in:
- the last two points of efficiency;
- price convergence (Smith's α, about 30 for ZI-C);
- the split of surplus between traders.
