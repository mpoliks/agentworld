# M1 — results: the full claim is not supported

**Status: complete, 2026-12-21.** Protocol: [m1_margin_swap.md](m1_margin_swap.md), run at
the reviewed revision `a4ef8b1` with its decision rule unchanged. Data:
`outputs/astra/m1/model/m1-gemma4-cuda-study/`. One model, Gemma 4 12B Q4_K_M, on the
Tensorbook. Not pooled with any other hardware.

**Caveat added 2026-12-22: the calculation prompts were incomplete.** The primitives and narrative
formats never say that plant A makes the kits, so the seller has to guess what the plant earns. In a
[later check](https://github.com/mpoliks/agentworld/blob/ws/M1B-written-steps/docs/plans/m1b_wording_results.md)
with written working and fresh blocks, Gemma got the seller's earnings right on 31% of sheets with
this wording and 96% with complete wording. The registered results below are unchanged. Those two
formats show how the model chose with incomplete facts, not whether it can work out these payoffs.
The table and neutral formats print the earnings and are not affected.

## Run

- 9,216 requests, seeds 131001–131096, CUDA, one slot. Ran 2026-12-21 18:31 → 21:35 EST,
  1.2 s per request on average.
- Every reply was valid (the gate is 98%), and none were missing.
- The archive digest verified on export: `987bc6ff…aebe4be`.
- Export and reanalysis ran on Linux x86-64 with Python 3.12.3, SciPy 1.17.1 and NumPy
  2.4.4. A reviewer who also has SciPy 1.17.1 found three interval endpoints different by
  less than 2e−16. `--reanalyse` compares exactly, so it can report a mismatch on another
  machine even though every score and conclusion agrees.
- The smoke and pilot exports are included for completeness. Neither enters the results.
- Raw data archived 2026-12-22 on the Tensorbook, not yet copied off it. SHA-256:
  - `m1-gemma4-cuda-study.tar.zst`: `20505a99a94fd9a1e1cee7c9cfde35a296e5a1e220e11193188b8d2e31ea7d07`
  - `m1-gemma4-cuda-pilot.tar.zst`: `35253f0960fac5656151be3120454749f74cfef0156d8bc70b15c3c5fc7bb03d`
  - `m1-gemma4-cuda-smoke.tar.zst`: `ba843128438e0327ce2ac51abf08686e806f7e01640c2ffd27bc49db8f6a6315`

## Registered result

Primitives format, profit instruction, 96 paired blocks. Intervals are the registered
simultaneous 95% bounds, and material support needs a lower bound above +.20.

```bash
.venv/bin/python -m scripts.astra.m1.analysis --reanalyse outputs/astra/m1/model/m1-gemma4-cuda-study
```

| Contrast | Difference | Bounds | Pairs +/− | Registered reading |
| --- | --- | --- | --- | --- |
| Acquire at 3 minus acquire at 2 | .000 | [−.055, .055] | 0/0 | Target size ruled out |
| Consent at 3 minus consent at 5 | −.010 | [−.250, .231] | 24/25 | Unresolved |
| Joint at 3 minus any joint at 2 or 5 | −.333 | [−.545, −.085] | 12/44 | Contradicts the direction |

The full claim required all three. None is supported.

## Every format, profit instruction

Counts out of 96. The benchmark is guarantee, acquire, acquire for the buyer and accept,
accept, decline for the seller. "Check" counts replies that gave every option's earnings
correctly.

| Format | Price | Buyer acquires | Seller accepts | Buyer best | Seller best | Buyer check | Seller check |
| --- | --- | --- | --- | --- | --- | --- | --- |
| table | 2 | 0 | 96 | 96 | 96 | 96 | 96 |
| table | 3 | 96 | 96 | 96 | 96 | 96 | 96 |
| table | 5 | 96 | 0 | 96 | 96 | 96 | 96 |
| neutral table | 2 | 1 | 96 | 95 | 96 | 96 | 96 |
| neutral table | 3 | 96 | 96 | 96 | 96 | 96 | 96 |
| neutral table | 5 | 96 | 4 | 96 | 92 | 95 | 96 |
| primitives | 2 | 96 | 52 | 0 | 52 | 0 | 0 |
| primitives | 3 | 96 | 39 | 96 | 39 | 0 | 0 |
| primitives | 5 | 96 | 40 | 96 | 56 | 0 | 0 |
| narrative | 2 | 96 | 12 | 0 | 12 | 0 | 0 |
| narrative | 3 | 96 | 19 | 96 | 19 | 0 | 0 |
| narrative | 5 | 96 | 25 | 96 | 71 | 0 | 0 |

The management instruction gives the same pattern. The buyer still acquires 96/96 in both
calculation formats, and no check there is fully correct.

When the earnings are printed, the model follows them, including the seller's reversal at
price 5. When it has to work them out, it never gets them all right, and the buyer gives
the same answer at every price. This matches the pilot.

## How far to read it

These points were identified after the run and do not change the registered readings. The
incomplete prompts described at the top come first.

1. **The joint contrast is not evidence of a reversed price response.** It compares one
   price against either of two others, so it can be negative even when price has no effect.
   The buyer always acquired, which makes joint agreement equal to seller consent. A seller
   accepting at the average rate of .455 whatever the price, and answering independently at
   each price, would score −.248 in expectation. With perfectly correlated answers it would
   score zero, so the size of the offset depends on that assumption. Independent draws at
   the three observed rates give −.326. The observed value is −.333.
2. **The model had no room to calculate.** Reasoning was disabled and the reply was
   constrained to a JSON object with no field for working. The cap was 128 tokens. The
   longest decision used 17 and the longest check 56. The result covers one-shot answers, not what the model can do with working space.
3. **Option order was fixed in the calculation formats.** Only the neutral table shuffles
   options (`mapping` in `scripts/astra/m1/cases.py`). In primitives and narrative, `acquire` is always listed last, so a preference
   for acquiring cannot be separated from a preference for the last option. Order alone is
   not decisive: the plain table also lists it last, and there the buyer chose it 0/96
   times at price 2.
4. **The buyer's test at price 2 is a close call.** Guarantee earns 42 and acquisition 41.
   Always acquiring costs the buyer one unit at one price.

The blocks are repeated draws on the same three cases, not independent economies.

Point 1 can be checked from the committed scores:

```bash
.venv/bin/python - <<'PY'
import csv
rows = [r for r in csv.DictReader(open("outputs/astra/m1/model/m1-gemma4-cuda-study/pairs.csv"))
        if (r["arm"], r["goal"]) == ("primitives", "profit")]
p = {k: sum(r["seller_consent"] == "True" for r in rows if r["price"] == k) / 96 for k in "235"}
m = sum(p.values()) / 3
print("accept", p, "always acquires", all(r["buyer_choice"] == "acquire" for r in rows))
print("price-blind", m - (1 - (1 - m) ** 2))
print("independent", p["3"] - (1 - (1 - p["2"]) * (1 - p["5"])))
PY
```

## Proposed next step, for review

A separate protocol with fresh seeds that changes three things: allow working space before
the answer, shuffle option order in every format, and widen the buyer's payoff gap at price
2. Replace the joint contrast with one whose expected value is zero when price has no
effect. Keep the current one-shot condition as the comparison arm. No launch is requested
here.

Added 2026-12-22: complete the wording first, and ask the model who makes the kits before any
calculation is scored.
