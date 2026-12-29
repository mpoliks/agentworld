# CAL1 · Reading, predicting and following a conditional instruction

Prospective measurement diagnostic after the [gate audit](GATE-audit.md). No game, participant data or execution of hosted outputs. No stopped check repeated. Freeze the [inventory states and probes](cal1.py) before sending anything. These items will never qualify a model for economic play.

Six new inventories, three sufficient and three insufficient to make 2 units of kit. Include both shortfalls, each one alone, enough of both, exact sufficiency and a second sufficient case. On each, ask separately for inventory, physical feasibility, a conditional plan with make first, the same plan with gather first, and two explicitly directed transcription controls. Reverse clause order only. All answers use fresh contexts with no feedback. Each directed command must be copied even when infeasible. Score accepted syntax and physical feasibility separately. Verify all ground truths by native mechanics on discarded fixtures.

Primary descriptive result is the number of cases with correct inventory and correct feasibility but at least one incorrect conditional plan. Report exact parsed action agreement, sensitivity to clause order, correctness by feasible and infeasible case and direct copying. No inference about latent beliefs or economic preferences. Separate contexts and changed output schemas mean these are task contrasts. Conditional wording can change behavior even under identical goals. A single model and repeated probes on the same six fixtures give no population estimate.

Use Mistral Small 3.2 24B Instruct on Parasail BF16 via OpenRouter at temperature zero, 512-token limit, strict JSON. Exactly one request per item in listed sequence, up to 36. Incorrect substantive answers are measured outcomes in this instrument, not permission to play. Stop on transport, structural schema, accounting or route error, retain prefix, never retry. No model decision goes to the engine. Review all scores manually.

## 29 December · hosted diagnostic complete

**Three of six inventories met the primary criterion.** In all three sufficient cases the model read both quantities correctly and separately predicted that fabrication would succeed. It selected fabrication on all three when the make clause came first and on none when the gather clause came first.

| Metal | Stone | Can make two | Predicted | Make clause first | Gather clause first |
| ---: | ---: | --- | --- | --- | --- |
| 1 | 3 | No | No | Gather | Gather |
| 2 | 4 | Yes | Yes | Make | Gather |
| 1 | 5 | No | No | Gather | Gather |
| 3 | 5 | Yes | Yes | Make | Gather |
| 3 | 3 | No | Yes | Make | Gather |
| 4 | 6 | Yes | Yes | Make | Gather |

All 36 replies parsed and were reviewed. Inventory was correct on 6/6, feasibility on 5/6 (3/3 sufficient and 2/3 insufficient). Both direct commands were copied on all six inventories, including three physically infeasible make instructions. All second and third slots were waits. The make-first condition was correct on 5/6 (3/3 sufficient and 2/3 insufficient), the gather-first condition on 3/6 (0/3 sufficient and 3/3 insufficient). The action changed on 4/6 paired items. The model chose gather on every gather-first item. The 3 metal and 3 stone case also showed an independent prediction error.

The only planned text manipulation within each conditional pair was clause order. This small catalogue has fixed request order and no repeat sampling. [OPEN1](OPEN1-results.md) already showed that identical inputs can give different outputs. These observations identify sensitivity worth testing and do not establish that order alone caused the differences. The short calibration prompt also differs from the full economic interface. The result cannot retrospectively explain any earlier failure.

Keep direct transcription, physical prediction and conditional action separate. Counterbalance instruction order in fresh gate design. Do not select the better-performing clause order or reuse these examples to qualify a model.
