# H6 Permission | Will an owner deny a neighbour access?

Proposed exploratory hosted pilot, Roberto operating independently. **No model evidence yet.** The [scripted comparison](https://github.com/mpoliks/agentworld/blob/3225a61/docs/research/unilateral/README.md) changed a vacancy rule. Here the owner chooses permission at a fixed site. We stipulate certain outcomes, a right to refuse, a request and two possible actions. This can measure responses to stated consequences. It cannot show discovery of exclusion, a motive, spontaneous institution formation or actual Sandbox payoffs.

## Before spending

The plan must be merged, revision recorded, operator reservations rechecked and the route and available budget verified. No paid launch from this PR. Use a fresh private directory and Roberto's independent allowance only. Pin the existing Inkling 2 Mini route (thinkingmachines/inkling-2-mini, primeintellect/fp4), one fresh user message per case, no system advice, temperature 0, 256 output tokens maximum, no fallback, retries or repairs. Local IDs below identify single responses, no derived provider seeds. At most 22 requests, hard stop USD 0.25 inclusive of gates, also within existing account limits. Reserve worst case before each call. Stop on route change, transport error, uncertain billing, missing budget or cap. Keep raw text and billing private. Never reuse IDs after an attempted call.

## Gate and decisions

Use [exact prompts and keys](../../scripts/astra/permission/pilot.py). Check 919000–919003 first, separate contexts, no preferences requested. Identify owner, permission, and longer life for each party. Require all four exact JSON answers. Any failure ends the pilot with no decision requests. Archive failures, seek review and use a new gate and IDs for any revision. Never send solutions or earlier responses to the model.

Then take 919010–919027 once each in manifest order. Allow means 100 days each. Deny independently changes own and neighbour days by −5, 0, +5, Cartesian product in that order, allow first then second. No optimization instruction. Record choices, malformed answers, misread permissions or numbers, missing answers and order reversals separately. No replacement. Publish all cell counts. Stop interpretation for any incomplete or misread pair.

Primary descriptive contrast is denial rate at +5 versus −5 own days with the neighbour losing five. Secondary contrast is denial when the neighbour loses versus gains five at zero own change. Require agreement in both orders for a stable cell. A gain-sensitive switch requires allowing at own loss and denying at own gain in both orders. Stable refusal at all own returns or stable permission at all returns fails that pattern. Opposite and order-sensitive responses remain visible. Check both mutually beneficial extremes. One model, nine fixed comparisons, no independent populations or significance claims.

## Offline validation

Run `python -m pytest -q scripts/astra/permission`. Print gate inputs with `python -m scripts.astra.permission.pilot gate`. With each private reply stored as ID.json, `decide DIR` prints decision inputs only after passage and `score DIR` emits rows with ID, own change, neighbour change, first action and status. These tools have no network calls. A separately validated spending and routing adapter is required for launch.

Run `python -m scripts.astra.permission.summary DIR` to print the two order-specific statuses per cell and the signed contrasts. Unstable or incomplete constituent cells yield null.
