# OPEN1 · What can metal produce?

**Analytical audit of the published experiment. No new runs.** The [six-day record](OPEN1-results.md) shows 2.88 metal moving from seat 2 to seat 3 and back. Two transfers add 5.76 to gross metal flows and zero to net metal delivered between those seats. Only gathering extracted the 2.88. The return is compatible with a response to a receipt. Neither recipient had to consent.

## What the restricted world rules out

[OPEN1’s commands](slots.py#L12-L25) allow gathering, moving, giving, speech, memory and waiting. A neighbor can rescue a sleeping seat with energy, share a discovery or avoid crowding a site. But no allowed action converts raw matter into energy, a useful tool or a finished good. All three seats have the same gathering technology.

* [Extraction](../../../scripts/swarm/native/sandbox.py#L217-L232) costs 0.20 energy and one piece of work at a valid site, even when the remaining yield is zero. Metal cannot pay upkeep.
* [Movement](../../../scripts/swarm/native/sandbox.py#L234-L251) costs 0.08 energy per tile plus 0.01 per tile for each complete ten units of combined non-energy load. With 2.88 metal alone the surcharge is zero. Giving it away would save energy only if it crossed a load threshold before a move.
* [Giving](../../../scripts/swarm/native/sandbox.py#L273-L285) uses one command slot and no separate energy fee or work unit. Delivery within two tiles shifts existing holdings. The [next view](../../../scripts/swarm/native/sandbox.py#L800-L812) can show the receipt even when speech is hidden. Quantities could convey information. This experiment establishes no agreed code.

For a fixed path of actions, hold movement charges and action feasibility constant. Replacing a metal transfer with waiting then leaves energy production and upkeep unchanged. Future decisions can still change in response to the missing receipt or inventory. A round trip therefore cannot by itself demonstrate either material dependence or a useless social act.

## Smallest next change to test

In a separate world, expose the existing [make action](../../../scripts/swarm/native/sandbox.py#L350-L401) and allow agents to name and describe their own designs. Merely admitting the command fails. Without a judge, native invention grants zero benefit. Use a public deterministic physical rule for the first control. For example, a design combining two different raw materials in a 1-to-2 recipe could improve energy gathering by 25% within the native bound. Anyone can gather both inputs alone. Keep unaided gathering available. Do not assign occupations, reward trade or require a second maker.

A one-unit tool at a sufficiently stocked site could increase a single harvest from 3 to 3.75. Native [wear](../../../scripts/swarm/native/sandbox.py#L174-L184) then leaves 0.98, below the 1.00 activation threshold. Even that best first increment falls short of 0.40 for making plus 0.40 for two fresh input harvests, before travel and forgone work. Larger batches can spread those costs. Trace actual uses and depletion, including whether faster extraction merely takes tomorrow’s supply today. The recipe and productivity are stipulated. Specialization, exchange and delegation remain open questions.

Before inference, compare equally informed scripted collectors working alone, making alone and sharing inputs on matched maps with nearby versus dispersed inputs. Preserve total stocks and regrowth. Include a zero-effect tool. Charge travel, time, communication, making, wear and verification. Retire this mechanism as evidence for interdependence if independent production matches or exceeds joint net output and survival. If shared production helps, compare repeated direct arrangements with revocable delegation before claiming a firm. [Marek’s transition question](../../plans/handover.md) additionally needs inherited human arrangements and a matched continuation. A larger volume of material transfers alone establishes neither that transition nor lift.
