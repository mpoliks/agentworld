# Inlet · Pilot disposition

## Scripted simulations — no LLM decisions

[Physical controls](controls.txt) from `python3 inlet.py`. With four units at A and none at B, the scripted advance and return improve holdings by one and two units respectively over eight days. Keeping the proceeds instead leaves the sender two units behind independent work. With two each, no advance is needed.

This world cannot sustain a material need for repeated advances under the tested production objective. At most one shore earns four net, the other earns one. Thus total output up to day T cannot exceed 5T. Independent production from (4,0) misses the first B tide, gathers instead, and meets every input requirement from day three onward. For T ≥ 2 independent output is 5T − 3. No history can improve on that by more than three units. The [100,000-day check](../continuity/reentry.txt) verifies the bound. Keep this as a short diagnostic. Retire it for durable lending. This does not rule out distributional motives.

## Separate language-model checks

[I1](PLAN.md) Qwen3 32B passed the first stock question and failed the simultaneous spending question. The one-digit reply cannot distinguish a timing misconception from reversed answer encoding. [I2](I2.md) Qwen3 235B A22B 2507 spent its first response considering feasibility and timing, including the other shore's unspecified opening stock. It reached 256 tokens without a final answer. Both followed the stop rule. No study decisions, independent model economies or evidence of institutional behavior resulted.

Next interface should show complete opening balances and ask for the next physical state in the same representation used for action. Test the parser against a reference simulator. Preserve wrong decisions and invalid records separately. No reruns of these cases.
