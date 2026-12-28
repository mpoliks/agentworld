# S3 · Hosted model decisions in a synthetic Sandbox

**Exploratory model rehearsal.** [Protocol](S3.md) · [Action checks](S3.json) · [Native adapter](hosted_seat.py) · [Slot parser](slots.py)

The earlier S1 provider request stopped with HTTP 429. In S2, after the correct move and gather, the model also issued a blank memory overwrite. That failed the exact action check. S3 explicitly represents every unused slot as waiting. All four fresh physical checks passed using Mistral Small 3.2 24B Instruct on Parasail BF16 via OpenRouter.

On pilot map 55301 two model seats and six scripted collectors shared a synthetic world for three days. All six model decisions were inspected. Both initially stored descriptions of their own state. Over three days they submitted three memory updates, two movements and one entirely idle plan. Both moves were applied. No gathering, speech or transfers by model seats. Conservation checks passed. This qualifies the controller for the paired feasibility comparison. It is far too short to judge economic behavior. No human participated.

The paired comparison launched on 28 December. Eight independent map seeds, two controller assignments per seed, 32 observed days per arm at most. The first seat remains model-controlled while the second changes from a scripted collector to a second instance of the same model. Keep the primary contrast, individual outcomes, scheduler effects and incomplete histories. Do not interpret absence of exchange as absence of capacity to trade.

## Completed comparison · 28 December

[Per-seat data](S3.csv) · [Aggregator](analyze_s3.py). Eight matched maps, 16 histories, all 512 observed days completed. The 539 model decisions are repeated observations. They are not 539 independent economies.

The first seat changed by **+0.25 awake days out of 32** on average when a second model replaced a collector. In seed order the differences were 0, 0, 0, 0, 0, 0, 0 and +2. The replaced seat itself was awake **9.375 fewer days** on average (−10, −9, −3, −10, −10, −9, −12, −12). This secondary contrast is descriptive. Recorded drought conditions first diverged on days 25, 21 and 28 on maps 55307, 55308 and 55309. Matched initial conditions did not guarantee identical later weather.

Model seats produced 184 successful moves, 73 memory updates, 15 gathers, two refusals and zero successful messages or transfers. They collected 4.5 total energy units. The scripts gathered 5,255.16 energy over 3,230 awake seat-days. Public table values are gross gathered units, before expenditure. There were no observed deliveries. In a post hoc inspection, 296 of 539 model decisions contained only waits. The instructed wait token and missing link between resource names and gathering outcomes deserve scrutiny. A controller that passes isolated action checks can still fail to maintain itself. These observations cannot establish a preference against exchange.
