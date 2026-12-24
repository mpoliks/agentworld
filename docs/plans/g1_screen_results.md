# G1 · Exploratory comprehension screen · 24 December 2026

**Hosted model replies, no economic games. Neither model qualified.**
The [screen](g1_model.md) at d63fae0 required 9/10 in each family.
Both would pass a pooled 90% rule. That was not the decision rule.
No resampling, substitutions or changes to the task.

| Model on PrimeIntellect | Equipment life | Unmatched offer | Best plan | Total | Completion tokens | USD |
|---|---:|---:|---:|---:|---:|---:|
| Qwen4 35B FP8 | 10 | 8 | 10 | 28/30 | 9,689 | 0.00398892 |
| Inkling 2 Mini FP4 | 7 | 10 | 10 | 27/30 | 22,144 | 0.00561312 |

The two routes returned all 60 responses with normal stops, no retries,
and USD 0.00960204 combined. Each saw the same 30 items separately.
Qwen missed items 4 and 28 (zero-based), both with equipment and a partner
choosing Idle or Cycle. Inkling missed 9, 15 and 27, always undercounting
remaining life by one turn. Replaying the transitions in game.py verified
all 30 answer keys. The two models got all ten four-turn plan comparisons
right. Those comparisons give the partner's plan explicitly. Actual play
would require anticipating a simultaneous choice.

The 30 items are variants, not independent histories. Ten unmatched
questions all have the same answer. Equipment questions ask for calendar
arithmetic while the game displays current life. A failure can reflect
wording, arithmetic or sampling. This is no estimate of economic ability,
trust or the effect of buyer exit. The stricter per-family gate is a
design choice with consequences for eligibility.

## Verification and next decision

Run from the pinned 2127817 checkout with the G1 tree on PYTHONPATH:
`python -m scripts.astra.final_use.verify_screen "$PRIVATE_G1"`.
The offline verifier reconstructs each request hash, checks provider metadata
and the ledger, and scores private responses without sending new prompts.
Raw replies remain outside Git. Only aggregate evidence is public.

Propose a separate version with matched and unmatched items interleaved,
explicit start-of-turn life and a worked transition unrelated to scored
items. Cross old and new wording on fresh items before attributing failures
to ambiguity. Freeze separately, retain these failures, and seek review
before any new calls. No pilot launched.
