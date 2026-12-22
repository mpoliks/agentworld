# M1B amendment: written steps and an accuracy minimum

**Fixed 2026-12-22, before the pilot.** This amends
[Roberto's M1B draft](m1b_working_space.md), which stays unedited. Where the two differ, this
note applies. Marek, who operates the Tensorbook, asked for the two additions and for the run
to go ahead once they were in. Roberto has not reviewed this note.

## Why

M1 found that Gemma follows printed earnings but never gets every option right when it has to
calculate. The draft's worksheet still asks for bare numbers. If those are wrong, comparing
shown with masked tests bad estimates and not working space.

## What is added

| Request | What the model gets | Purpose |
| --- | --- | --- |
| Steps | The worksheet request, plus a free-text `work` field to fill in before the numbers | Working space |
| Worked | The decision, with that role's own numbers from Steps | Decision after working |

Worked uses the same layout as Shown and Masked, so the three differ only in the numbers. The
written working itself is never shown to the decision call. With both additions a block is 69
requests: 18 sheets and 51 decisions.

## Accuracy minimum

A sheet is **usable** when its highest expected earnings belong to the option that is really
best. A tie or an invalid sheet is not usable.

The pilot must meet all of these, or there is no study:

1. At least 98% of replies are valid for every request type.
2. Across the six primary cells, Steps sheets are at least **80%** usable on average.
3. No primary cell is below **60%**.

The primary cells are the buyer at prices 2, 3 and 5 with fee 4, and the seller at 2, 3 and 5.
The 80% figure comes from the size of effect the study needs. If each role is right with
probability *q*, independently and equally at every price, the joint contrast is about
*q*(2*q* − 1). That is .48 at *q* = .80 and .28 at *q* = .70, against a target of .20 and a
design value of .45. The 60% floor stops a model that always favours acquisition: it would
score 83% on average and 0% for the buyer at price 2.

The gate reads validity and sheet accuracy only. It does not look at decisions. Sheets with
every expected value exactly right are reported too, but have no minimum.

## Primary analysis

The primary route is **Worked**, at fee 4. All five must be supported for the full claim:

1. Joint contrast, Worked minus Direct, above .10.
2. Joint contrast, Worked minus Masked, above .10.
3. Buyer contrast, seller contrast and joint contrast under Worked, each above .20.

Contrasts, 99% intervals, missing-data bounds and the Hoeffding fallback follow the draft. The
98% validity rule applies to every role and request type in the study. Shown gets the same five
contrasts as a **secondary** result, as does fee 6. Neither can support the claim.

`coverage.py` simulates the interval rule with the true value set exactly at each target. The
worst false-support rate was 0.7% per endpoint against a nominal 0.5%.

## Other changes from the draft

- **Pilot:** 16 blocks (171001–171016), not 8, so that each accuracy cell has 16 sheets.
- **Pilot validity** pools the two roles. With 48 seller sheets, one bad reply would otherwise
  end the study.
- **Placeholder:** `X.X`, not `X`. Gemma splits numbers into digits, and `X.X` takes as many
  tokens as a two-digit number. Remaining length differences are reported.
- **Number format:** 48.0 is shown as 48. Values are otherwise uncorrected.
- **Sizing:** gains are sized at .45, not .25. M1's direct joint contrast was −.07, so a route
  that reaches .45 should also gain about that much. At .25 the study would need several hundred
  blocks. A true gain near .25 may therefore come out unresolved.
- **Token caps:** 2,048 for Steps, 256 for the worksheet, 128 for decisions.
- **Four slots for sheets.** Sheets do not depend on each other, so four run at once, each with
  M1's 4,096-token context. Decisions run one at a time, as in M1. Batching can change a sheet's
  sampled text, so sheets may not replay exactly from their seeds.
- **No review pause** between pilot and study. The rules here decide, and the operator starts it.

## Size and stopping

The study size is the smallest of 96, 112, 128, 144, 160, 176 or 192 blocks with 80% simulated
power for all five endpoints together. The spread comes from the pilot, raised to a one-sided
80% confidence bound and never below .60 for gains or .40 for the others. If 192 blocks are not
enough, there is no study. Study blocks start at 172001 and pilot blocks are never pooled.
There is no interim scoring and no extension.

## Run

Gemma 4 12B Q4_K_M, build b13304, CUDA, 4,096 context per slot, reasoning off, temperature 0.7. All sheets run first in random order, then all decisions.

```bash
python -m scripts.astra.m1b.operator launch smoke --operator-approved
python -m scripts.astra.m1b.operator launch pilot --operator-approved
python -m scripts.astra.m1b.operator gate
python -m scripts.astra.m1b.operator launch study --operator-approved
```

The smoke test is one block (170000). Every reply must be valid. It checks the format and token
cap, and enters no result.

A first smoke test at `4dce70b` used one slot and a 1,024-token cap for Steps. All 69 replies were
valid, but the longest working took 928 tokens and Steps averaged 24 seconds. The cap and the slots
were changed for those reasons. The prompts, accuracy minimum and analysis were not changed.

## Limits

- Steps differs from the worksheet in output length as well as in having written working.
- The blocks repeat the same three price cases. They are not independent economies.
- One model, and one set of prompts.
