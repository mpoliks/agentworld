# H3 · Scale, sampling and the Baroque Cathedral

Exploratory paired audit of a5d902b. No threshold or engine changes.
[Terminal seed summaries and contrasts](../../outputs/astra/h3/scale.json).

## Interpretation

The original two seeds put small EBI 405.9 points above medium (2353.18 vs
1947.31). With six legacy seeds, the mean gap reverses to −362.1, with a
wide interval. The legacy generator is shared. Changing the number of pair
draws changes the shocks that subsequently drive Hawkes folding. Matching a
seed does not hold those shocks fixed. The original two-point bootstrap cannot
characterize this variation. The test reproduces under both NumPy versions.

With separate component streams, small EBI falls below medium on all 12 seeds.
Most of that gap is present when only local partner sampling changes at small
scale. At 660,000 prototypes, the 200,000-node graph cap forces well-mixed
sampling. No medium graph was simulated. A graph with zero local draws gives
exactly the same four terminal metrics as no graph in the six legacy controls.

| Paired EBI difference | Legacy, seeds 0–5 | Component streams, seeds 0–11 |
|---|---:|---:|
| Small SBM − medium fallback | −362 [−792, 141] | −251 [−288, −211] |
| Small SBM − small mixed | −261 [−753, 80] | −244 [−281, −209] |
| Small mixed − medium fallback | −101 [−605, 370] | −7 [−43, 32] |
| Two chunks − one, small mixed | −15 [−353, 308] | +4 [−22, 31] |

Paired means with 95% percentile bootstrap intervals, 20,000 seed resamples,
RNG 20261216. The second panel was added after inspecting legacy variation.
Its fold generator end state matched within every seed. Switching modes also
changes other streams. These small exploratory samples share seeds and exclude
parameter uncertainty. An interval spanning zero cannot prove equivalence.

## A ratio can hide an accounting problem

With separate streams, the small graph raises per-human welfare by 65.6%
[61.7%, 69.6%] relative to small mixed, while lowering EBI. Locality changes
the simulated composition of exchanges. The direction is conditional on
this partner sampler. No autonomous preference or learning is required.

Even with both scales mixed, mean per-human welfare falls from 0.0158585 to
0.0015813. In transactions.py, each pair contributes mass w_a × w_b / total mass.
At fixed represented population, ten times as many prototypes divide each
weight by ten. Ten times as many draws compensate for only one factor of ten.
The denominator in metrics.py still counts real humans. Nominal and real
totals can therefore both shrink while their ratio stays nearly constant.

Legacy mixed controls support this explanation. Increasing prototypes alone
reduced welfare by 98.99% [98.93%, 99.05%]. Increasing pair count alone raised
it by 910% [883%, 938%]. Reducing both represented class masses tenfold at
fixed prototypes and draws preserved EBI within relative tolerance 1e-8.
That checks common weight scaling, not class-specific reweighting.

Treat the regression as a mixed-design test with a real simulated network
response and a separate normalization issue. There is no evidence here of a
population-driven economic transition. Before comparing absolute welfare,
decide whether one step represents fixed real interaction exposure or a fixed
draw budget. Next test an exposure-normalized estimator in a separate module
and vary resolution below the cap with networks at both sizes.

## Reproduce

Python 3.12.0, tensorbook pins, Apple arm64. Each run has 30 steps. Small uses
6,000 human and 60,000 agent prototypes, 200,000 pairs per step. Medium scales
both by ten. World seed s and population seed 1,000,000 + s follow the test.
The script checks realized adjacency, fold states and the nominal/real identity.

```bash
source .venv/bin/activate
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
d=$(mktemp -d)
python -m scripts.astra.scale "$d/legacy"
python -m scripts.astra.scale "$d/split" --split
python -m scripts.astra.summary "$d/legacy" "$d/split" > "$d/summary.json"
diff outputs/astra/h3/scale.json "$d/summary.json"
```
