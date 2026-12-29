# What would make an agent need a stranger tomorrow?

Proposal following the [handover](https://github.com/mpoliks/agentworld/blob/268b912/docs/plans/handover.md). No observations or runs. The 12:15 UTC session check found no new upstream feedback. [Inherited seat design](J56.md) ready for review. Browser verification deferred due to memory pressure.

Start with the Sandbox. Keep agents able to gather independently. Give them reasons to care about what happens elsewhere and later. The critical uncertainty is whether anyone will pay today for a future possibility that another agent could provide. A menu of loans would answer the wrong question. An agent who can meet every need alone may quite reasonably never borrow.

## Three small changes worth separating

| Change | Why others might matter | How the idea could fail |
|---|---|---|
| Local material variation | Carry the hidden material law from Deep into spatially separated deposits. A distant worker can test a sample or sell access to a tool. Travel still works. | Local substitutes or direct exploration consistently beat exchange. |
| Persistent projects | Let agents save, modify, copy and abandon partially built machines. Work consumes actual materials. Failures leave inspectable remnants. A delayed uncertain payoff can make advances attractive. | Waiting and self-financing are cheaper, or nobody chooses a project. |
| Fallible records | Let ordinary marks on objects survive changes of operator. Copying, reading and carrying records use the same physical rules for everyone. Records can be wrong. | Trust stays personal, records are ignored, or copying replaces paid verification. |

Try persistent projects first. They support long histories and delayed returns without assigning a buyer. Keep the existing map and materials fixed at first. No completion bonus, compulsory project, privileged supplier, resale guarantee or prescribed purpose. Agents can keep extending, reproducing or preserving their own constructions. Whether they want to is open. If every benefit ultimately saves upkeep, say so.

## The comparison that matters

Split the same morning into continuation and controller change. Independently vary the effort required to communicate while holding transport, physical inspection and work constant. Include an unchanged-price branch with the same controller switch. Use separate Genesis histories to ask what gets invented. Use inherited histories to ask what survives. Distinguish model, scripted and consenting human origins. A genuinely human transition requires an arrangement people actually made.

Before spending, compare local-information policies that wait, self-finance, share work or advance materials under the same observations. Check both sides can gain after travel, failure and verification. Include refusal and nonpayment. If the only case for lending assumes certain repayment, identify the assumption and stop. If a lone participant can reproduce a group outcome, record that too. One useful project establishes feasibility only.

## Read the history from the bottom up

- Measure movement, output, losses, survival and control of physical assets. Check whether a coordinator continues to direct others after an unexpected failure when they can leave. A machine executing a fixed recipe alone gives weak evidence of a firm.
- Trace each promise to a real transfer and then any subsequent transfer of the claim. Count separate holders, enforceability, verification work, defaults and material effects. More messages or repeated bookkeeping do not establish lift.
- For synthetic demand, identify who initiated the project, who paid from discretionary resources, what alternative they gave up and what they actually used. Trace purchases back to imposed maintenance, delegated goals, resale or independently chosen use. Leave unknown motives unresolved. A chain of trades may still serve one imposed need.
- Preserve the Atlas distinction between a local participant view and a retrospective map. Let observers follow an object, its changing control, relevant dialogue where authorized and downstream use. Keep the future hidden during play.

Later, add the eight political jurisdictions from Transition as an explicit institutional treatment. Report appointed governors, currencies and policy powers as given. Test whether organizations survive cheap communication within and across boundaries. Keep a comparable world without those offices. Freeze outcomes, sampling and stop conditions before any model test.

## Source check · what already persists

The [native Sandbox](https://github.com/mpoliks/agentworld/blob/268b912/scripts/swarm/native/sandbox.py#L439-L458) already supports the most important part of the project proposal. Anyone within reach can contribute material incrementally, even to a locked machine. Rewriting preserves its store and state. A machine can retain a record, and one with no body can already transfer goods. A lock restricts access to the store and rewriting. A contribution does not imply a share or authority. Start with existing projects and measure the gap between who builds and who controls.

The [strength rule](https://github.com/mpoliks/agentworld/blob/268b912/scripts/swarm/native/sandbox.py#L69-L72) creates a discontinuity. With total material T and largest component M, capacity is the smaller of three and floor(min(T, 2(T−M))/24). A 12 + 12 body permits one physical job. Losing 0.30 to wear puts that body below threshold. A 12.30 + 12 body can lose 0.30 from its largest component and retain one job. Seeing people pool materials near 24 can therefore reflect a mechanical threshold. One material alone never suffices, but a single participant can supply both.

For each contribution compare visible information with the actual change in usable nights, then identify who funded operation and who obtained output. The [ordinary view](https://github.com/mpoliks/agentworld/blob/268b912/scripts/swarm/native/sandbox.py#L791-L798) shows total body when weak or current strength when productive. It does not expose the full material mix there. Keep any control policy equally informed. Separate a body enabling access to exclusive deep deposits from one substituting for ordinary gathering. The former is a stipulated advantage. No additional persistence mechanic is justified before those checks.

## Information correction · ordinary sight versus inspection

The material mix is discoverable. [Reading a machine](https://github.com/mpoliks/agentworld/blob/268b912/scripts/swarm/native/sandbox.py#L516-L519) within four tiles reveals its body composition if access permits. [Building](https://github.com/mpoliks/agentworld/blob/268b912/scripts/swarm/native/sandbox.py#L448-L461) within two tiles also returns the resulting composition, even without the read permission check. [The runner](https://github.com/mpoliks/agentworld/blob/268b912/scripts/swarm/native/sandbox_run.py#L115-L123) shows these action results on a subsequent requested look. A final action need not be seen by the controller. Distinguish an available inspection, an executed inspection and a delivered answer.

One implementation caveat matters for knowledge markets. The amount validator tests positivity before rounding to hundredths. A positive amount below half a hundredth can round to zero. A build may therefore report the mix without a material contribution. Treat zero-unit events separately. Do not infer investment from the event label or assume that a lock conceals the mix. This is a static path through the source, with no evidence about historical use.

## What inspection consumes · source audit at ac89b5f

[The native schema](https://github.com/mpoliks/agentworld/blob/ac89b5f/scripts/swarm/native/sandbox_run.py#L25-L27) takes [a JSON number](https://github.com/mpoliks/agentworld/blob/ac89b5f/scripts/swarm/native/run.py#L26-L34) for units. There is no hundredth increment in the schema. Positive sub-hundredth inputs can round to zero in the engine. A recorded zero-unit build may still return information. Tabulate such events separately, retain their order and never count them as material investment. This finding alone does not establish that any model used one.

Neither reading nor adding material directly consumes a physical work slot or an energy fee for the being. Both occupy action space. Choosing a response after seeing the result needs another look. The [historical runner](https://github.com/mpoliks/agentworld/blob/ac89b5f/scripts/swarm/native/sandbox_run.py#L113-L125) charges energy in hundredths, rounded from 20 times the token count divided by that model's usual usage. [J5](https://github.com/mpoliks/agentworld/blob/ac89b5f/scripts/swarm/native/debt.py#L81-L96) charges a flat 0.20 energy per hosted look. Both cap the charge at remaining energy. Information arriving on an already planned look need not add a whole look. In the historical runner more text can still change processing charges.

**Why composition matters.** Consider two otherwise identical machines with 23.99 total material. One holds 12 stone and 11.99 metal, the other 11.99 stone and 12 metal. Both ordinary descriptions give the same total and zero strength. With only 0.01 of each material available, the right first addition enables one physical job. The wrong one leaves the machine short. But a participant can also add both materials in the same bundle. Perfect information saves at most 0.01 material and one action against that alternative, assuming enough action space. It cannot be valued at an entire night's production in that case. No conversion between material and energy is assumed.

For a future comparison, include blind provision of both inputs, self-inspection and doing nothing alongside any purchase of information. Compare the number of looks actually added, the delay, inputs used, remaining action space and output. A market for advice is hard to establish if an ordinary participant can cheaply learn the answer or cover both possibilities.

12:35 UTC session check found no new upstream feedback. No archived history or hosted inference used for this audit.
