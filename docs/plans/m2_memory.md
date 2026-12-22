# M2 · Does a record of one's own vote matter?

**Offline tokenizer and scripted checks only. No LLM decisions.**
Review proposal for [staged disclosure](m2_disclosure.md). Preserve the
original two-context fixture. M1 remains first. No scheduling request.

## Proposed defaults

Keep the equal prior over 0% and 25% mobility, disclosed once for the lease
at C. At A and B the model knows the two possibilities. Select one ballot
uniformly for everyone after C. This keeps the material budget constant.
The setup measures responses under stipulated uncertainty. It does not
estimate a buyer's own beliefs or guarantee sincere votes.

Use a shared A, then three parallel histories at B, each forked into
both announcements at C. Each branch inherits only its own earlier choices.
The current economic facts are restated in full. Every call starts clean.

| Condition | Earlier yes then no | What is visible |
|---|---|---|
| Fresh | X X | No record |
| Reminder | R R | A response was recorded on each occasion |
| Retained | Y N | Both choices and their order |

Invalid answers give X at that position in every condition. Keep invalid
receipts, never redraw. No reasoning, forecasts, peer votes or settlement
outcomes enter these histories. R conveys response validity. With missing
votes it can reveal participation, so report validity by arm and retain
all networks in the primary bounds. Even X may cue an earlier decision.

Use retained minus reminder for the incremental effect of showing direction.
Use reminder minus fresh for the effect of acknowledging participation.
At B the same A precedes all three arms. At C the B votes can differ, so
the contrast measures the full history policy. Conditioning on a B switch
would select on an outcome. Keep the original retained minus fresh
comparison and report all three contrasts together. Equal token counts
cannot remove word associations or establish learning.

Ten nodes per buyer (1 + 3 + 6), eight buyers, vote and forecast separately
give 160 prospective requests per network, up from 112. No extra calls
for actual mobility. One independent unit remains one network. Keep the
64-token response ceiling. Count costs again after operator rendering.

## Audit

From the repository root with the pinned local artifacts available

```bash
set -eo pipefail
.venv/bin/python -c 'from scripts.open_models import CACHE,MODELS,verify; m=MODELS["gemma4"]; verify(CACHE/m.filename,m)'
node scripts/astra/m2/disclosure/audit.mjs | diff - outputs/astra/m2/fixtures/token-audit.json
```

[Audit fixture](../../outputs/astra/m2/fixtures/token-audit.json) covers
seeds 150001–150032. Within each buyer, task and stage compare every
possible earlier yes, no and missing sequence, including both announcements
at C. These are engineering cases. Each stage has 512 matched groups.

| Stage | Original groups with unequal lengths | Largest gap in tokens | Revised unequal groups |
|---|---:|---:|---:|
| A | 0 | 0 | 0 |
| B | 512 | 1 | 0 |
| C | 512 | 2 | 0 |

Gemma combines the question mark with the period. X, R, Y and N avoid
that boundary issue. At C use 0.00 and 0.25 for equal precision. The
audit uses llama-tokenize with zero offload, no automatic BOS and an
explicit BOS separator between deduplicated user texts. It checks code
visibility, probability decoding and unchanged non-user fields. It does
not match across stages, tasks or networks. It cannot certify server
rendering. Recheck complete templated inputs, context headroom and
response grammar on the selected build before any decision pilot.

## Comprehension checks for later review

In isolated contexts replace the decision request with one factual
question. Never show answers or use these contexts for economic choices.
Include both option orders. Require exact answers on the scripted key.

| Question | Correct answer |
|---|---|
| Four of eight vote yes on the selected ballot. Is the lease funded? | No |
| Five vote yes. How much does a dissenter pay over the lease? | 22.50 |
| How many ballots settle? | One |
| Does R reveal whether the buyer voted yes? | No |
| Is the buyer's own supplier disclosed at A? | No |
| At B is the mobility announcement already known? | No |
| At C with p = 0.25, how many reshuffle opportunities occur? | Four |
| With no congestion, what is the net gain from funding? | −22.50 |

Separate rule recall from earnings arithmetic. A wrong calculation is
an outcome. Never drop a buyer for failing it. Before any model work,
agree the prior, draw and memory definitions, freeze comprehension and
missingness rules, and size a fresh paired pilot. No claim about model
understanding follows from this offline audit.
