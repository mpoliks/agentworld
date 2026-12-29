# Uneven ground · Independent design review

**Scripted simulations — no LLM decisions.** Review of [the proposed test at b6b8518](https://github.com/mpoliks/agentworld/blob/b6b8518/docs/plans/regions.md), 29 December 2026. We examined code and initial conditions only. We ran no economies and reserved maps 101–116 for the original study.

The proposed comparison asks whether a particular division of labour can beat self-provision. Keep that comparison intact. Three details matter before interpreting a positive result.

## 1. Geography also changes endowments

[The map generator](https://github.com/mpoliks/agentworld/blob/b6b8518/scripts/swarm/native/regions.py#L50-L76) uses one random stream for site attributes and placement. Clustering draws extra random numbers for nearby tiles. Later sites then receive different stocks and flows even with the same seed.

Initial totals below are clustered minus scattered, in game units. Flow is the sum of nominal site rates before seasonal adjustments.

| Development map | Surface energy | Energy flow | Deep energy | Salt | Metal |
|---|---:|---:|---:|---:|---:|
| 1 | −65.44 | −17.58 | +360.64 | +125.60 | −278.16 |
| 2 | −58.29 | +7.50 | +687.63 | −124.72 | −140.24 |
| 3 | +204.54 | +3.00 | +506.44 | +202.00 | −274.40 |
| 4 | +111.16 | +28.14 | −703.81 | +210.32 | −53.76 |

The trade and solo arms at a given pull still share a map. The issue concerns the **difference in the trade advantage across geographies**. Varying stocks can change that advantage. The table establishes no direction of bias. Deep energy and metal are outside the main scripted production route.

For a separate sensitivity check, generate each site's attributes once, then vary placement alone. Keep initial participants fixed. Require exact equality of the ordered site attributes before measuring the contrast. Preserve the original output and publish map-level differences for both versions.

## 2. A carrier can pay without receiving salt

[The candidate supplier list](https://github.com/mpoliks/agentworld/blob/b6b8518/scripts/swarm/native/regions_check.py#L90-L110) includes living sleepers. [The swap](https://github.com/mpoliks/agentworld/blob/b6b8518/scripts/swarm/native/regions_check.py#L56-L62) checks distance and balances, then attempts both transfers without checking the first result. The [engine](https://github.com/mpoliks/agentworld/blob/b6b8518/scripts/swarm/native/sandbox.py#L162-L174) allows a sleeping recipient, while [the actor check](https://github.com/mpoliks/agentworld/blob/b6b8518/scripts/swarm/native/sandbox.py#L192-L207) prevents a sleeper from giving.

Consider a living sleeping digger holding 4 salt beside an awake empty carrier holding 10 energy. With no competing supplier, the carrier requests 4 salt for 2 energy. The digger cannot act. The carrier can still transfer 2 energy and the helper returns true. This is a feasible code path. Its frequency in the original maps is unknown.

Count completed exchanges, one-sided payments and one-sided deliveries from balance changes outside the event log. Separately test an awake-supplier filter and require two feasible legs before settlement. Report how much energy reached sleepers, since these transfers may change subsequent wakefulness.

## 3. Practice creates a strong advantage for specialists

Under [the skill rule](https://github.com/mpoliks/agentworld/blob/b6b8518/scripts/swarm/native/regions.py#L79-L111), let h be morning practice and k the number of gathers of one resource today. Tomorrow's practice is 0.9(h + k). Today's j-th gather uses the multiplier 0.2 + 0.8 min(1, (h + j − 1)/25). Each gather adds practice even when the site yields zero.

Starting from zero with constant k, morning practice after d days is 9k(1 − 0.9^d). With three gathers every day, full efficiency first applies on the third gather of day 20, action 60. With two per day, practice before the second gather tends to 19, so peak efficiency approaches 80.8%. A self-provider who spends time travelling can therefore face a persistent productivity gap even with equal resource access.

A separate comparison with identical fixed skills in both arms would isolate how much specialization depends on the practice rule. Retain the same salt requirement, travel costs and supply schedules. The scripts assign roles, prices and knowledge of the map. Evidence of productive specialization alone cannot establish voluntary exchange, price discovery or new demand.

## Reproduction

From this directory run `python3 regions_inputs.py` and `python3 -m unittest test_regions_inputs`. The [draw-count calculation](regions_inputs.py) and [explicit placement check](test_regions_inputs.py) agree on the eight development layouts. Both are independent reconstructions of the pinned generator. No canonical engine files changed.

## Follow-up · 29 December 2026 · ff5227f

**Static review of the development branch.** The [map code](https://github.com/mpoliks/agentworld/blob/ff5227f/scripts/swarm/native/regions.py#L50-L78) separates site contents from placement. The [swap helper](https://github.com/mpoliks/agentworld/blob/ff5227f/scripts/swarm/native/regions_check.py#L56-L64) checks wakefulness and records whether both recipients gained. The [third condition](https://github.com/mpoliks/agentworld/blob/ff5227f/scripts/swarm/native/regions_check.py#L134) gives everyone maximum skill. This changes average productivity as well as removing learning. Interpret the difference as sensitivity to that joint change. No new maps were run here.

### Machine lookup is shadowed

Before model play, check a separate regression. [Regions.machine](https://github.com/mpoliks/agentworld/blob/ff5227f/scripts/swarm/native/regions.py#L43-L44) and [Industry.machine](https://github.com/mpoliks/agentworld/blob/ff5227f/scripts/swarm/native/industry.py#L64-L67) are now classes. Both shadow [Sandbox.machine](https://github.com/mpoliks/agentworld/blob/ff5227f/scripts/swarm/native/sandbox.py#L256), the method that finds an existing program. A [build](https://github.com/mpoliks/agentworld/blob/ff5227f/scripts/swarm/native/sandbox.py#L452-L453) calls the class with two arguments. The inherited [constructor](https://github.com/mpoliks/agentworld/blob/ff5227f/scripts/swarm/native/sandbox.py#L63) needs six. The action handler catches TypeError and can log a valid action as unclear. Similar calls occur in reading, rewriting and picking up machines.

Rename the class selector to `machine_type` in both subclasses and use it in `do_place`, leaving the lookup method intact. In each world, place a program, read it, build with available material and verify the material ledger and the stored program ID. A salt-only benchmark does not exercise this path. This observation concerns the draft, with no change to the completed WHOLE1 results.
