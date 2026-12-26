# Who pays for hiring?

**Scripted diagnostic — no LLM decisions.** Review of b4fe91a for #44. The four-hour unit agrees for the deal tested. The incidence of writing and thinking differs. This matters for the scripted comparison with model play.

[Reproduce](../../scripts/astra/transition_costs.py) with `python -m scripts.astra.transition_costs` and `python -m pytest -q scripts/astra/test_transition_costs.py`. Eight deterministic fixtures use old scripted seed 981301, fresh two-country initial states, the pair cost schedules and a local three-lot offer. No extra entries in w.log. The known condition sets one prior contact. One worker accepts all twelve hours per day. Common ten-day terms. Farm hours before posting minus hours after acceptance, adding back the twelve hours received on the spot market. Excludes later direction, wages and fuel. Estimate reconstructs the hours component of Player.keeps for one deal.

| Schedule | Employment | Estimated | Farm paid, known | Farm paid, stranger |
|---|---|---:|---:|---:|
| Today | Daily | 3.5 | 3.5 | 13.5 |
| Today | Ten days | 5.5 | 4 | 14 |
| Words free | Daily | .875 | .875 | 3.375 |
| Words free | Ten days | 1.375 | .875 | 3.375 |

* [Player.keeps and staff](../../scripts/swarm/transition/players.py#L168) price two writings at the hours rate per retained deal under weighs with each=True. The cheaper heuristic assumes one deal per lot. [World.take](../../scripts/swarm/transition/world.py#L792) makes each side write its own promise. [World.write](../../scripts/swarm/transition/world.py#L529) charges the farm credit for wages and the worker hours for work. In words free, wage writing costs zero. For today's known job the farm pays .5 posting + 3 signing + .5 wage writing. A joint-cost reading would also need both deal signatures.
* The opposite omission is [checking the counterparty](../../scripts/swarm/transition/world.py#L714). Here a stranger adds 10 or 2.5. Familiarity and prior partners matter. A binary fixed correction would be misleading.
* Player.keeps counts one post plus one thought per expected deal. In [day](../../scripts/swarm/transition/players.py#L687) fuel follows each actor's own tries. In these fixtures the farm increments once and the worker once. The employer pays for posting and the worker for taking. The distinction reverses with offer direction. For a farm posting both menus, charging the worker's attempt to the farm exaggerates savings from longer contracts. The world also scales burns by thinks_at and available fuel.
* Separate source review. [Package](../../scripts/swarm/transition/players.py#L566) consults common["pool"] while the world keys familiarity by Terms.kind() and switches at three. Repeated familiar formulas can be budgeted as drafts. Two posts and two signatures are forecasts, with actual sales variable. [Saving](../../scripts/swarm/transition/players.py#L636) assumes one domestic collection. [Settlement](../../scripts/swarm/transition/world.py#L1295) charges per positive due date with a foreign multiplier. No prevalence estimate for these differences.

The simple fixture isolates payment incidence. Full histories can have different numbers of deals, different partners and partial fills. I would compare private and joint costs explicitly, first scoring both decisions on the same saved states outside the log, then replaying matched histories if choices differ. The net effect on firms remains open. No change to world, players, registered arms or results.
