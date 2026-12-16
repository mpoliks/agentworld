# E3 · How much credit makes intermediation look productive?

Exploratory internal replication. [Design](cycle2_protocol.md) frozen at
0327890, [discovery panel](../../outputs/astra/cycle2/sweep-discovery.json)
and sweep code at 7434062 before [held-out analysis](../../outputs/astra/cycle2/sweep-holdout.json).
No change to the original search, registered scenario or F3. This is a fixed-point
sensitivity check, not a new adversarial optimization.

## Why the crossing is partly built in

For each step let R be transaction surplus, L the fold loss, V_d added nominal
activity at depth d, s the capability sigmoid, λ productive decay, a absorption.
For the saved candidate the engine computes

    pre-credit net = R − L
    credited flow = R − L + min(0.85 R, a s Σ_d V_d λ^(d−1))
    EBI = cumulative nominal volume / cumulative credited flow

At fixed shocks the benefit is piecewise linear in a, then flat as each step
hits its cap. No counterparty needs to experience less risk. The engine's
loss uses the largest depth-specific loss, not their sum. More layers can
multiply nominal value even after both loss and credit have stopped growing.
Pre-credit net is a simulated surplus proxy. Neither measure observes physical
consumption, risk reduction or the distribution of benefits.

## Held-out result

At 1× resolution with sector-block sampling, the draw estimator gives Paradise
8.063 cumulative units per represented human. Compare the saved candidate
at its pinned absorption .520331 and nominal multiplier 3. Crossing means
the mean of seed-specific lowest absorption values beating Paradise. Per-seed
bisection uses 40 iterations on [0,.6], with no extrapolation.

| Maximum depth | Crossing [95% paired-seed bootstrap] | Pre-credit | Credited | Mean EBI | Steps capped |
|---|---:|---:|---:|---:|---:|
| 0 | unreachable | 6.655 | 6.655 | 1.28 | 0% |
| 1 | .10320 [.09483, .11223] | 4.023 | 9.438 | 10.01 | 90.3% |
| 2 | .03262 [.02807, .03722] | 3.299 | 8.955 | 96.47 | 100% |
| 4 | .001390 [.001219, .001568] | 3.299 | 8.955 | 5,180 | 100% |
| 6 | .000140 [.000129, .000149] | 3.299 | 8.955 | 135,513 | 100% |

At depth six, the credited margin is +.892 [.873, .910]. Without credit
it is −4.764 [−4.799, −4.726]. At absorption .0001 the cap binds on
46.7% of steps. By .001 it binds on every sampled step. Reducing the
nominal multiplier to one raises the mean crossing to .02226 [.02057, .02386],
about 159 times as large, without changing pre-credit net. The multiplier
ablation leaves branching active. Depth zero removes all folding.

All 24 combinations of two sizes, two network settings, three accounting
rules and two multipliers pass all three directional checks on the 12
held-out seeds. Each depth-six margin is positive at the pin and negative
at zero, and each depth-six crossing is lower than depth two. All paired
intervals for those contrasts exclude zero. At multiplier three the mean
depth-six crossing spans .000133–.000153 across settings. At one it spans
.02145–.02334. No depth-zero path crosses. The same seeds and shocks
are reused across cells. This is one conditional replication, not 24 independent
discoveries. Conditional bootstrap intervals omit model uncertainty.

**Interpretation.** Deeper intermediation makes the credited hurdle easier
to clear while delivering no additional pre-credit surplus here. The ledger
can reward additional nominal representation of the same exchange. A credible
productivity test should instead measure avoided loss under a common external
shock, net of operating costs, before assigning any benefit to intermediation.

## Reproduction

Generate paths with [the normalization commands](cycle2_exposure.md). Keep
the same shell and scratch directory. The lower depths reuse the prefix of
each step's full-depth Hawkes draws and discard the remaining shocks to keep
later steps aligned. This intervention deliberately differs from independently
advancing the short-depth RNG. Each ledger replays folded flows on fixed paths.

```bash
python -m pytest -q scripts/astra/cycle2
for panel in discovery holdout; do
  python -m scripts.astra.cycle2.sweep "$d/$panel" "$panel" > "$d/sweep-$panel.json"
  diff outputs/astra/cycle2/sweep-$panel.json "$d/sweep-$panel.json"
done
python -m scripts.astra.cycle2.check
```

JSON keys encode resolution, graph indicator, ledger and nominal multiplier.
Curves follow the absorption grid. Seed arrays retain pairings in seed order.
