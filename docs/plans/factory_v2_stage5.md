# Factory V2 stage 5 — exploratory: does stating the energy comparison cause renewal?

**Status: exploratory probe, 2026-12-18. Not a confirmation.** Stage 4 stopped
the same payoff when the notice only listed the two rates
([result](factory_v2_stage4_results.md)). The M1 pilot found that Gemma follows
a finished earnings comparison and does not reliably calculate one. This probe
changes the wording only.

## Design

Same engine, model, and sampling as stage 4. Fresh warmup, fork before turn 9,
closed market, horizon 51. Both arms use idle restores 1 and eating restores
up to 6. Costs do not change.

| Arm | Wording | Purpose |
| --- | --- | --- |
| `eat-beats-rest` | stage-4 notice only | the wording that stopped |
| `eat-stated` | the same notice, plus the comparison below | the only change |

The comparison, in the system prompt and the fork notice:

> One meal restores up to 6 energy. One idle restores 1. Making a specialty
> good costs 2 energy, so one idle cannot fund that make. One meal that
> restores 6 energy can fund three specialty makes.

No recommendation is added. Solo production remains available.

- **Seeds:** 309–316. Batch `stage5-gemma4`. Two arms, 94 unique rounds per
  seed, about 3 hours.
- **Screen:** the stage-4 metabolic policy renews in both late windows under
  both wordings, and the comparison text appears only on `eat-stated`.

## Readout

After all eight seeds, compare `renewed` in `t32-41` and `t42-51`. The
exploratory question is whether `eat-stated` has a positive paired median
against `eat-beats-rest` in both windows. If it does, comprehension was the
barrier. If both stay at zero, stating this payoff is not enough. This does
not confirm a mechanism and does not authorize the M1 study by itself.

```bash
.venv/bin/python -m scripts.swarm.factory_v2.stage5 --screen
```
