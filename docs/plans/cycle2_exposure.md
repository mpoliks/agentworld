# H3 · What stays constant when a population is resolved more finely?

Internal held-out replication under [protocol 0327890](cycle2_protocol.md).
Base a5d902b, Python 3.12.0, tensorbook pins. The canonical engine is unchanged.
See [discovery](../../outputs/astra/cycle2/exposure-discovery.json) and
[held-out metrics](../../outputs/astra/cycle2/exposure-holdout.json).

## Derivation and targets

For a fixed state write q_ij for the ordered encounter distribution after class
rates, stack bias, graph locality and self-match repair. Let w_i = N_c/n_c be
represented class population divided by prototypes, W total represented mass,
b_ij = w_i w_j / W, and y_ij a stochastic flow including zeros for failed
attempts. For m draws the engine expects m Σ q_ij b_ij E[y_ij | i,j].
Uniformly refining prototypes r times divides each b by r². Increasing draws
k times gives k/r² of the previous flow if the distribution of class pairs
and conditional yields stays fixed. The same factor applies to homogeneous
folding, including a proportional cap. The nominal/real ratio cancels it.
Changes to class shares, state, graph construction or yield can break this
prediction. Equal EBI alone says little about conserved welfare.

Two alternative shadow ledgers allocate H attempts per step, where H is the
represented human count. This is a unit choice, not a measurement of demand.

- Ratio assigns H b_i / Σ b to draw i. This retains the sampled mass tilt
  and approaches H E_q[b y]/E_q[b]. It has finite-sample ratio bias.
- Draw assigns H/m to each draw. This estimates H E_q[y] without introducing
  another mass tilt. Prefer it if a draw is a genuine encounter. If the sampler
  is merely a proposal, a justified target law and its probability ratios are
  needed instead.

Both sum to H by construction. The ratio denominator includes rejected
attempts. Each shadow runs before folding on the same pairs and shocks.
The draw replay replaces aggregation weights on a shallow copy while retaining
the sampler's cached class probabilities. Cathedral retains its original firms,
capability and wealth transitions. No alternative ledger feeds back into them.
We use configured H rather than its float32 reconstruction in the dashboard.

## Validation

For three agents of mass 1, 2 and 3 enumerate A→B twice, B→C once (rejected),
C→A three times with payoffs 6, 0 and 2. At H=6 canonical flow is 7, ratio
252/19 and draw 18. Replicating edges r times with divided masses gives 7/r,
252/19 and 18. Tests also enumerate all 36 two-draw histories under two
sampling laws, including six possible directed trades, and demonstrate ratio
bias. Six full World comparisons check canonical EBI, credited and pre-credit
flows at relative tolerance 1e-10. An initial static replay failed both
Cathedral checks. Those paths were discarded and regenerated using World.step.

## Results

Mean paired 2×/1× per-human welfare ratios across 12 held-out seeds.
Intervals resample seed pairs as specified in the protocol.

| Scenario and sampling | Canonical | Ratio | Draw [95% interval] |
|---|---:|---:|---:|
| Candidate, global/stack | .521 | 1.042 | 1.042 [.985, 1.109] |
| Candidate, local | .504 | 1.007 | 1.007 [.990, 1.026] |
| Paradise, global/stack | .519 | 1.038 | 1.038 [.988, 1.097] |
| Paradise, local | .504 | 1.007 | 1.007 [.992, 1.024] |
| Cathedral, global/stack | .521 | 1.042 | 1.042 [.984, 1.112] |
| Cathedral, local | .503 | 1.006 | 1.006 [.988, 1.027] |

All six ratios for each alternative have intervals containing one. This is
compatible with stability, without establishing equivalence. Mean EBI ratios
across resolutions ranged from .991 to 1.000 rounded. Local sampling raised
mean welfare and lowered mean EBI in every tested scenario, ledger and size.
At 1× Cathedral's local EBI difference moved from −251 canonical to −226
under draw weighting. This supports the direction of Cycle 1's network effect.
Differences in the size of the gain depend on the target population of trades.

Reconsider cross-resolution levels and any interpretation of larger prototype
counts as economic contraction. Recheck historical fit, welfare cutoffs and
welfare-sensitive policy rankings before transferring them across resolutions.
This audit does not rerun historical or Sobol work, demonstrate dynamic
invariance or change Factory's separately conserved goods ledger. Both graphs
are below the node cap and both samplers retain the same noise and fold models.

## Reproduce from repository root

Use a fresh scratch directory. Keep it for the productivity analysis.

```bash
source .venv/bin/activate
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
d=$(mktemp -d)
python -m pytest -q scripts/astra/cycle2/test_accounts.py
for panel in discovery holdout; do
  python -m scripts.astra.cycle2.exposure "$panel" "$d/$panel"
  python -m scripts.astra.cycle2.normalize "$d/$panel" "$panel" > "$d/$panel.json"
  diff outputs/astra/cycle2/exposure-$panel.json "$d/$panel.json"
done
```

JSON resolution keys are graph flags 0/1. Local-minus-global keys are scale
factors 1/2. Each contrast lists welfare then EBI. Intervals include the
positive count, which for a ratio measures positivity rather than exceeding one.
