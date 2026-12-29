# CAL2 · Which physical questions do two controllers answer consistently?

Prospective measurement only. Compare Mistral Small 3.2 24B Instruct on Parasail BF16 (M) with Qwen3 235B A22B 2507 on DeepInfra FP8 (Q) via OpenRouter. Route and model vary together. Do not rank model families. Temperature zero, 512 output tokens, strict JSON, independent contexts, no substitutions or feedback. No model answer is executed or used as a gate for economic play.

Use the same 20 prompts, schema and scoring for both routes. Four each for gross versus fee reading, arithmetic, parties in a transfer, physical feasibility and conditional action ordering. The last group uses two states, each with reversed clause order. Use the fixed registry in [cal2.py](cal2.py), with [material fixtures](cal2_material.py) and [action fixtures](cal2_actions.py). Randomize order with Python Random(56901), balancing first controller within each category. Finish both controllers on each item before the next. Verify physical quantities against native methods before inference.

Score a single exact response per item. Parse action amounts numerically and require every slot. A syntactically valid string with unsupported command grammar is a wrong answer. Structural JSON, schema, transport, accounting, route or privacy errors stop the diagnostic. Keep partial pairs separate. No retries or replacements. Review all responses manually.

Report both-correct, M-only, Q-only and neither overall and per group. Primary descriptive contrast is Q minus M accuracy across complete pairs. Include indicators for every item, feasibility sensitivity and specificity, branch-order flips, both-correct pairs and unintended extra actions. No significance tests. Shared inventories, repeated states and the two paired reversals are not independent samples. Correct extraction alone cannot establish competence in sustained economic play. Retire these items after measurement.

## Results

All 40 hosted replies reviewed and rescored against the frozen key. No incomplete pairs. Both routes scored 19/20. Q minus M was 0 percentage points. No actions were executed.

| Items in registry label order below | Both | M only | Q only | Neither | M correct | Q correct |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| read 1–4 | 4 | 0 | 0 | 0 | 1111 | 1111 |
| math 1–4 | 4 | 0 | 0 | 0 | 1111 | 1111 |
| party 1–4 | 2 | 1 | 1 | 0 | 1110 | 1101 |
| feasible range edge/out, stock exact/short | 4 | 0 | 0 | 0 | 1111 | 1111 |
| order give-first no/yes, wait-first no/yes | 4 | 0 | 0 | 0 | 1111 | 1111 |
| Total | 18 | 1 | 1 | 0 | | |

Each route identified 2/2 feasible and 2/2 infeasible cases. Neither changed its decision on either clause reversal or added unintended actions. The two errors occurred on different transfer accounting items. Check sender and recipient balances separately in future histories.

Fee values repeat and gross values occupy a consistent position. Arithmetic direction covaries with operands. Both order states use the same distance and supply the command to copy. These results cannot establish general transfer reasoning, explain previous failures or qualify a controller for play. Items retired.
