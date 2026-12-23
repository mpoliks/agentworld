# G1 · Can the score distinguish production from use?

**Scripted simulations — no LLM decisions.** [Design](g1_final_use.md)
eae03fc, [summary](../../outputs/astra/g1/scripted.json). Exploratory.
Each row uses 200 matched histories in each condition. The replicates
vary role assignments, recipients and policy draws. They are not 200
distinct economic structures. Several aggregate scores are constant by
construction. Agent-turns are denominators only.

## Final bundles used per person per turn, turns 12–51

| Script | Leave | Stay | Never | Leave − stay | Leave − never |
|---|---:|---:|---:|---:|---:|
| Home | 1 | 1 | 1 | 0 | 0 |
| Export if eligible, else Home | 1 | 2 | 1 | −1 | 0 |
| Uniform legal | .2815 | .5186 | .2814 | −.2371 | +.00006 |
| Random Home or Offer | .7493 | .7493 | .7493 | 0 | 0 |
| Cycle equipment | 0 | 0 | 0 | 0 | 0 |
| Coordinate | 1.5 | 2 | 1.5 | −.5 | 0 |
| One partner always Home | .5 | 1.5008 | .5 | −1.0008 | 0 |
| Coordinate without equipment gain | .75 | 2 | .75 | −1.25 | 0 |

Monte Carlo SE across paired leave − stay histories is .00314 for uniform
legal and .00292 for one-sided Home, zero for the others. For uniform legal,
leave − never SE is .00022. The choice of random policy matters. Even a
narrow random policy beats one-sided coordination. With one partner always
at home, the other repeatedly builds without securing consent and gets
zero late use. This failure is scripted. No learning or adaptation is tested.

## Why the scores differ

* Without buyers a four-turn cycle of Build and three mutual Offers yields
  six bundles per agent against four at Home. With flat technology this
  falls to three. The cooperative gain depends on the specified technology.
* The cycling script produces 1,280 local units in the late window after
  exit. The coordinated script produces 960. The former uses no bundles
  and the latter uses 480. Counting intermediate goods rewards cycling.
* Whole-game maxima are 640, 816 and 608 for leave, stay and never.
  The coordinated script attains each. Without bilateral exchange the
  maxima are 472, 816 and 408. Buyers staying eliminate the aggregate
  advantage of trade in these parameters. Exit does not create lasting
  superiority over never having buyers.
* A pair can always get two bundles by staying home. A productive mutual
  offer adds two but requires a prior build by each partner within three
  turns. In a closed interval of n turns starting unequipped, at most
  floor(n/4) full cycles add four net bundles each. At most one residual
  cycle can add two more when n mod 4 is three. An open turn earns at
  most four. Spending an open turn jointly building sacrifices four,
  so it cannot improve on paying two for the build after exit. Splitting
  builds across open turns costs at least one per partner and shortens
  the common lifetime. The dynamic program also considers staggered builds.
  Independent exhaustive tests enumerate short horizons.

## Measurement decision for review

Preserve the original welfare contrast. Even optimal play loses .5 after
exit as late imported use falls from 1.5 to zero and domestic use rises
from .5 to 1.5. This contrast alone cannot diagnose ability. The post hoc
paired change in whole-game shortfall also misleads in isolation. It is
zero for optimal play, yet improves by .4314 per agent-turn for pure
cycling because the feasible ceiling shrinks while actual use stays zero.

For a **future** test of coordination, propose whole-game use above the
best independent outcome in the leave arm, scaled by the available gain,
(U − 472) / 168. Zero matches the independent optimum, one captures the
entire feasible gain, negative values retain failures. Use (U − 408) / 200
for never. The stay denominator is zero so report absolute levels and
shortfall there. Compare matched reasoning modes within leave. Keep raw
welfare, imports, late use, paired buyer contrasts, individual minima and
failures visible. Do not select successful games. Review and register before
any pilot. No result here demonstrates spontaneous organization. A fixed
pair, automatic settlement, rich external offers and short-lived tools
make this a simple coordination test. It cannot establish endogenous final
demand or directly replicate a Factory market.

## Reproduction

```bash
scratch=$(mktemp -d)
.venv/bin/python -m pytest -q scripts/astra/final_use
.venv/bin/python -m scripts.astra.final_use.game --out "$scratch/results.json" --trace "$scratch/trace.jsonl"
cmp "$scratch/results.json" outputs/astra/g1/scripted.json
.venv/bin/python -m scripts.astra.final_use.secondary
```

The optional trace gives each pair's actions and physical flows for seed
820001 across the seven primary policies and all three histories. Keep
these histories local. Only the aggregate summary belongs in Git.
