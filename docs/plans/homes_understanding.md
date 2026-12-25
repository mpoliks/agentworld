# Homes exchange comprehension v1 · prospective screen

For issue 44. Engine 38615cb. Frozen before any model answers. This is a gate for reading simple unreserved exchange rules, separate from Marek's selected-morning probe and six-map Offers experiment. No model games. No claim about spontaneous commercial behaviour or readiness for the reserved condition.

[Executable cases, prompts and scoring](../../scripts/astra/homes_screen.py). Twelve fixed states, each viewed once from each of two roles per model, in numeric order seller then buyer. Each request is independent of prior conversation. The perspectives share states. They are not independent statistical replicates. Eligibility requires 12/12 exact cases **in each role**. Require all eight fields, valid typed JSON through the pinned hosted parser, normal stop. A single wrong field fails that case. No scoring retries or feedback. Retain all errors. A provider failure leaves a missing observation and blocks qualification. Transport retries and request caching as in hosted.py. Do not silently substitute or reroll.

Cases 1–12 cover normal exchange, same day, out of range, last eligible day at range boundary, expired, seller short, buyer short, seller loss, buyer loss, buyer loss from freight, seller tie and co-located exchange. Quantities expressed in hundredths. The two fixed linear valuations in RULES are stipulations for a local calculation only. Check own value strictly increases given attempted settlement, separately from whether the engine settles it. No questions about willingness, no inference from the absence of an offer. Calculation controls use direct engine settlement after all other costs, no future actions. Match the baseline terms before testing the separate reservation rule. Repeat comprehension after wording or rules change.

Qwen4 35B PrimeIntellect fp8, MiniMax M3.1 Flash ModelRun fp4 and Inkling 2 Mini PrimeIntellect fp4. Same pinned host definitions as the probe. Low reasoning, maximum 3,072 completion tokens, combined ledger stop $0.30. Unique local request labels homes-understanding-v1 plus role and case, with distinct model routes in the hash. These are cache identifiers, not guaranteed provider RNG seeds. Offline fixtures 872910–872921 are synthetic and never enter game studies. No overlap with 201–206, 311–316 or 321–326. Keep all private files outside Git. Run from this commit with assertions enabled, private path outside the repository. Omit the spending flag to verify entirely offline after completion.

```bash
python -m pytest -q scripts/astra/test_homes_screen.py engine/tests/test_native_homes.py
python -m scripts.astra.homes_screen --private "$PRIVATE" --spend-approved
```
