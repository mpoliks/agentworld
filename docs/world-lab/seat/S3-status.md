# S3 · Hosted model decisions in a synthetic Sandbox

**Exploratory model rehearsal.** [Protocol](S3.md) · [Action checks](S3.json) · [Native adapter](hosted_seat.py) · [Slot parser](slots.py)

The earlier S1 provider request stopped with HTTP 429. In S2, after the correct move and gather, the model also issued a blank memory overwrite. That failed the exact action check. S3 explicitly represents every unused slot as waiting. All four fresh physical checks passed using Mistral Small 3.2 24B Instruct on Parasail BF16 via OpenRouter.

On pilot map 55301 two model seats and six scripted collectors shared a synthetic world for three days. All six model decisions were inspected. Both initially stored descriptions of their own state. Over three days they submitted three memory updates, two movements and one entirely idle plan. Both moves were applied. No gathering, speech or transfers by model seats. Conservation checks passed. This qualifies the controller for the paired feasibility comparison. It is far too short to judge economic behavior. No human participated.

The paired comparison launched on 28 December. Eight independent map seeds, two controller assignments per seed, 32 observed days per arm at most. The first seat remains model-controlled while the second changes from a scripted collector to a second instance of the same model. Keep the primary contrast, individual outcomes, scheduler effects and incomplete histories. Do not interpret absence of exchange as absence of capacity to trade.
