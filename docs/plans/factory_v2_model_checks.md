# Which other models can play Factory? Qwen4 can; Ministral is doubtful

**Status: exploratory, 2026-12-22.** Granite's full batch was uninformative because it
barely took part in the market ([F5](factory_v2_f5_results.md)). These short checks look for
a second model family before another full batch. There is no treatment arm here, so nothing
below bears on joint building as an effect, and these seeds must not be pooled with a later
batch.

All runs use the unchanged stage 3 code (`v2/stage3.py`, `8dbdcc40…18d4`), prompt and
sampling, with reasoning off.

## 1. Smoke-test gate

`gate.py` reads the 8-turn warmup: 64 agent-turns on one seed. The limits were fixed before
either new model ran: at most 16 rejected actions, at least 16 goods made, no invalid replies.
They sit between Gemma (48 seeds: 0 rejected, 22–37 made) and Granite (32 seeds: 36–64
rejected, 0–1 made).

| Smoke test | Seed | Rejected | Goods made | Agents making goods | Gate |
| --- | --- | --- | --- | --- | --- |
| Gemma 4 12B | 201 | 0/64 | 29 | 8/8 | pass |
| Granite 4.2 8B | 401 | 39/64 | 0 | 0/8 | **fail**, both limits |
| Ministral 3 14B | 433 | 6/64 | 7 | 5/8 | **fail**, goods made |
| Qwen4 35B-A3B | 434 | 0/64 | 13 | 8/8 | **fail**, goods made |

Gemma and Granite set the limits, so their rows are not independent tests of the gate. The
table comes from raw warmup rounds, which are not exported. On the Tensorbook:

```bash
.venv/bin/python -m scripts.swarm.factory_v2.gate stage3-smoke-qwen4
```

**The goods limit is too blunt.** Qwen4 failed with no rejected moves and every agent
producing. The limit was a round number inside a wide gap between two models, and it measures
how much a model chooses to produce as well as whether it can play. The recorded results stay
as fails, and the limit was not lowered.

## 2. Control-arm pilot on Qwen4

The pilot asks more directly whether the stage 3 outcome can occur: `pilot.py` runs the
control arm alone to turn 51. It was designed after Qwen4 failed the gate, so it is a
follow-up and not an independent confirmation. Its two criteria were written into `plan.json`
before the first round.

- Batch `stage3-qwen4-pilot`: seeds 435–438, 204 unique rounds, 0 failed seeds.
  Ran 2026-12-22 10:24 → 11:20 EST, about 16 s per round, partly from system memory.
- Data: `outputs/factory/stage3-qwen4-pilot/`.

```
.venv/bin/python -m scripts.swarm.factory_v2.pilot --read stage3-qwen4-pilot
stage3-qwen4-pilot: qwen4, control arm, exploratory
  s435: rejected 0/320  made 35 [12, 5, 10, 8]  joint builds 0 [0, 0, 0, 0]  peer sales 17  idle 83
  s436: rejected 2/320  made 40 [8, 9, 11, 12]  joint builds 7 [0, 0, 4, 3]  peer sales 18  idle 75
  s437: rejected 2/320  made 26 [6, 7, 2, 11]  joint builds 0 [0, 0, 0, 0]  peer sales 12  idle 105
  s438: rejected 3/320  made 24 [3, 7, 7, 7]  joint builds 4 [0, 1, 1, 2]  peer sales 18  idle 85
  1. seeds producing after the cutoff: 4/4 (need 4)
  2. seeds with a joint build: 2/4 (need 1)
USABLE: both criteria met.
```

Bracketed counts are turns 12–21, 22–31, 32–41 and 42–51.

Against Gemma's 32 stage 3 control seeds, over the same turns:

| Per seed | Qwen4, 4 seeds | Gemma, median (range) |
| --- | --- | --- |
| rejected actions, of 320 | 0–3 | 39.5 (13–130) |
| goods made | 24–40 | 41.5 (29–78) |
| idle turns | 75–105 | 50 (32–61) |
| public messages | 90–107 | 23.5 (0–45) |
| share of turns with full storage | 3–5% | 34% (10–56%) |

Qwen4 talks and idles more, produces less, and rarely fills its storage.

## Reading

- **Qwen4 is usable** as a second model family for Factory. Four seeds cannot estimate its
  rate of joint building, so they should not be used to size a study.
- **Ministral is unresolved.** It mostly plays legal moves but made few goods, and 27 of its 64
  warmup actions placed or cancelled bids. It had one seed and no pilot.
- **For the next model,** use the gate to catch a Granite-like failure, then decide on the pilot
  and not on the goods limit.

## Not proposed here

A full stage 3 batch on Qwen4 is 5,760 rounds, about 25 hours at this speed. It would recheck
a result that was null on Gemma. Decide what that would settle before registering it.
