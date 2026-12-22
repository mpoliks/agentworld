# M1B pilot: Gemma's written working was not accurate enough, so no study

**Result, 2026-12-22.** The pilot failed the [gate fixed beforehand](m1b_written_steps.md), and the
study was not launched. Whether decisions improve with good working is still untested.

- Batch `m1b-gemma4-cuda-pilot`: blocks 171001–171016, 1,104 requests, 12:08 → 12:50 EST on the
  Tensorbook at `0f29520`. Archive digest `6ce5eecb…37b73f`.
- Data: `outputs/astra/m1b/m1b-gemma4-cuda-pilot/`. Raw replies stay on the Tensorbook.

```bash
python -m scripts.astra.m1b.operator reanalyse outputs/astra/m1b/m1b-gemma4-cuda-pilot
```

## Gate

| Check | Needed | Got | |
| --- | --- | --- | --- |
| Valid Steps replies | 98% | 97.9% (141/144) | fail |
| Every other request type valid | 98% | 100% | pass |
| Usable Steps sheets, average | 80% | 55% (53/96) | **fail** |
| Usable Steps sheets, weakest cell | 60% | 19% (seller, price 2) | **fail** |

The three invalid replies ran into the 2,048-token cap. Validity alone would have been a near miss.
Accuracy was not.

| Usable sheets, of 16 | Bare worksheet | Written steps |
| --- | --- | --- |
| Buyer, price 2, fee 4 | 0 | 8 |
| Buyer, price 3, fee 4 | 11 | 12 |
| Buyer, price 5, fee 4 | 11 | 11 |
| Seller, price 2 | 4 | 3 |
| Seller, price 3 | 0 | 4 |
| Seller, price 5 | 16 | 15 |
| **Total** | **42/96** | **53/96** |

Across all nine cells, every expected value was right in 3 of 144 bare worksheets and 20 of 144
written ones.

## What went wrong

These counts were made after the run, from the exported sheets.

**The arithmetic was mostly sound.** In valid Steps sheets, the expected value matched the model's
own normal and outage figures in 405 of 426 cases. The errors came from who pays or earns what:

- **Buyer:** 39 of 95 sheets left out the kit price, giving 64 for normal operation at every
  price. 27 of 95 had it right.
- **Seller:** 26 of 46 sheets credited the plant owner with the assemblers' margin, alone or on
  top of its own. 10 of 46 had the owner's normal earnings right.

## Decisions, for description only

Sixteen blocks are too few to test these, and none of this was a gate.

| Best option chosen, primary cells | Of 96 |
| --- | --- |
| Table with correct earnings | 96 |
| Masked | 54 |
| Shown (bare numbers) | 53 |
| Direct | 51 |
| Worked (written steps) | 51 |

- With the correct earnings printed, Gemma chose the best option every time, as in M1.
- Decisions did not always follow the model's own numbers. After written steps, buyers took their
  highest-valued option in 55 of 95 cases and sellers in 37 of 46.

## Reading

- Written steps helped somewhat, mainly for the buyer at price 2, but not enough to test whether
  good working improves choices.
- The pilot alone cannot say whether the cause is Gemma or the wording. The later
  [wording check](m1b_wording_results.md) showed it was the wording: the prompts never say that plant A
  makes the kits.
- The accuracy minimum should not be lowered to let this through. A new attempt needs a new
  protocol and fresh blocks.

## Overlap with the revised draft

Roberto [revised the draft](https://github.com/mpoliks/agentworld/pull/9#issuecomment-7959471813) at
11:48 EST, before this pilot started at 12:08. The operator session did not recheck the pull request
before launching, so this pilot follows the earlier draft (`e9b3462`) plus the amendment.

- **Blocks 171001–171008 are now used.** The revised draft proposes them for its pilot. It needs
  fresh blocks, because several requests would repeat the same prompt and seed.
- **Its gate is stricter.** It asks for every option's expected earnings to be exactly right on at
  least 18 of 24 sheets per group. Here, over 16 blocks, written steps managed 5/48 for the buyer at
  fee 6, 5/48 at fee 4 and 10/48 for the seller. The bare worksheet managed 0/48, 0/48 and 3/48.
- **Its structured worksheet targets a step that mostly works.** It adds the two
  probability-weighted products, which Gemma already combines correctly in 405 of 426 cases. The
  errors are in the normal and outage earnings that go into them.
- **The code does not combine as it stands.** The revision changes functions in `controls.py` that
  this branch's runner imports.

## Smoke tests

Three one-block smoke tests ran (block 170000), each with 69 of 69 valid replies. The first led to the
higher token cap and four slots. The second ran on code with a faulty batch seal, which the tests
had caught. The third, on the final code, opened the pilot.
