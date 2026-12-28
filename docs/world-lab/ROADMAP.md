# Agentworld · From human decisions to agent economies

Development plan · 28 December 2026 · First demonstration target 4 January 2027

[Working rehearsal](seat/README.md) · [First week engineering plan](seat/PLAN.md) · [Research questions](NEXT.md) · [Original Atlas](../../dashboard/index.html) · [Upstream handover](../plans/handover.md)

**One demonstration should make the central question visible.** A person spends several days building up a position. From exactly the same morning they continue in one history and hand the position to an AI in another. An observer can see who made each decision, what it changed, and whether an arrangement survived the handover. A third, fresh economy lets us ask which arrangements needed a history. One demonstration can expose a mechanism and test the interface. It cannot settle an economic hypothesis.

## Status and scope

| Capability | Today | January 4 target |
|---|---|---|
| Human input | Local participant and seven scripted collectors | One active participant with a clearly identified controller for every role |
| Language models | Three preliminary screens closed before economic play | One model neighbor in a synthetic rehearsal, then opt-in mixed play if reliable |
| Delegation | Absent | Handover and revocation without changing assets or identity |
| Time | In-memory player history | Local checkpoint, deterministic replay, continuation and paired fork |
| Starting conditions | One fresh Sandbox map | Fresh start and a saved prior session with its actual provenance |
| The World | Local map, memory, movement, speech, transfers and day review | Select a participant or event and inspect what was observable then |
| The Observatory | GitHub status and offline A1 comparison | Synchronized history comparison with controller, actions, resources and missing data |
| Economics | Scripted screens and analytical bounds | A demonstration of an investigable transition. No promised emergence |

A saved scripted session is a legacy proxy. A human-origin branch needs recorded human choices. A human-assisted decision requires the participant to approve the proposed action. An independently delegated decision requires a traceable grant of control. An LLM playing a human role is still a model observation.

## What to build on

| Existing work | Reuse | Assumption to challenge |
|---|---|---|
| [Atlas](../../dashboard/index.html) | Scenario comparisons, sensitivity, welfare and nominal ledgers, distribution bands | Its 8 billion humans and 800 billion agents are represented by weighted prototypes. The population ratio, speed, capabilities, wealth and branching of transactions are inputs. Do not prescribe those advantages in the baseline. |
| [Sandbox](../../scripts/swarm/native/sandbox.py) | Spatial resources, local sight, energy, memory, sleep, transfers and physical accounting | Scarcity can follow from declining renewal. Compare stationary renewal with the legacy decline before attributing extinction to markets. |
| [Deep Physics](../plans/deep_physics.md) | Hidden material laws and reproducible experiments | A useful recipe must survive physical testing. False beliefs and independent rediscovery are possible. |
| [Transition](../plans/transition.md) | Eight regions, inherited structures, public policy, seat replacement and replay | Separate ownership, employment and actual discretion. Remove payoff assumptions that mechanically decide which arrangement wins. |
| [Sandbox replay](../../outputs/native/replay.html) and [Ventures](../../outputs/firms/commons/replay-ventures2.html) | Selecting recorded days, places, dialogue and consequences | Label editorial selection and distinguish observed events from reconstructions. Keep historical artifacts unchanged. |
| [World Lab](README.md) | Matched controls, savings, reentry, reversal timing and stopping bounds | A scripted arrangement can pay even when nobody would invent or honor it. |

The original Atlas and both replay pages are linked from the working seat. Deep Physics and Transition remain planned integrations. The Valley remains archived.

## First seven days

Each row ends in a runnable acceptance test. Work in parallel on gameplay, measurement and model reliability. No new mode displaces a working rehearsal until its checks pass.

| Window | Priority deliverable | Acceptance check |
|---|---|---|
| Dec 28–29 | **Play.** Local human seat and local-only neighbors. Completed first pass. | Inspect a site, move, gather, resolve and return to the prior day. State and random draws match direct engine execution under identical actions. |
| Dec 29–30 | **Remember.** Add a versioned action journal, local save/load, read-only replay and controller assignments. | Interrupt on a partial day. Resume with no duplicated decision. Replaying a completed session reproduces every daily state digest. |
| Dec 30–31 | **Understand.** Build a shared observation format with complete balances, range and movement examples. Compare native outcomes against a reference parser. Freeze fresh model questions and a tiny synthetic interaction. | Valid and invalid actions, insufficient energy and out-of-range transfers score correctly. One model must pass before taking a seat. A malformed response pauses that branch. |
| Dec 31–Jan 1 | **Hand over.** Add direct, advisory, delegated and revoked control. Fork one saved morning. | Identity, resources, location, knowledge and environmental shocks match at the fork. The first changed decision has a named controller. Revocation works on the next decision. |
| Jan 1–2 | **Compare.** Add Genesis and saved-history starts, a continuation control, and synchronized World and Observatory views. | Match elapsed days. Display initial endowments and provenance. Clicking a difference opens the contributing events. Unmeasured fields show unavailable. |
| Jan 2–3 | **Rehearse.** Try a local mixed session with explicit consent and a separately labeled offline fallback. Test shocks, depletion and missing connections. | No transmission of human messages by default. A disconnect cannot silently replace a human. Report incomplete histories. Confirm the browser can recover without resetting the economy. |
| Jan 3–4 | **Deliver.** Freeze a tagged candidate locally, package the launcher, example session, research notes and known failures. | A second person can start a fresh session, view a fork, replay it and distinguish a recording, script and model decision without coaching. |

**Critical path.** Save and replay → trusted controller changes → paired histories → readout. Model readiness proceeds independently. If model access fails, present human versus scripted control and mark the mixed demonstration incomplete. If time compresses, remove decorative animation, additional models and additional map sizes first. Preserve attribution, replay, accounting and consent.

## Architecture and work ownership

| Component | Responsibility | Boundary |
|---|---|---|
| World runtime | Native physical state and deterministic settlement | Only the engine mutates the world. The UI never grants resources or decides whether an institution exists. |
| Controller registry | Human, script, advisor, autonomous model, delegated model | Separate identity, authority, controller and decision provenance. Explicit grant, scope, expiry and revocation. |
| Observation adapter | Same local evidence and clocks per treatment | Record what was actually shown. The observer sees additional data only outside the decision loop. Control for external replay memory. |
| History service | Immutable event batches, periodic snapshots, fork ancestry | Store version, seed, tick, action order, actor, controller, observed input digest, applied effects and failure status. Keep private content separate. No extra entries in native world logs. |
| Experiment runner | Paired seeds, common external shocks, checkpoints and failure recovery | Separate weather draws from policy scheduling. A changed action count must not inadvertently change tomorrow's weather. |
| The World | Play, spatial inspection and recorded day navigation | Player sight and observer map are separate. Never reveal hidden recipes, future shocks or other players' private messages. |
| The Observatory | Paired trajectories, distributions, uncertainty and evidence links | Each aggregate links to its source. Compare independent histories as replicates and days as repeated measures. |
| Operations | Private usage limits, model versions, latency, failures and alerts | Public summaries exclude credentials, accounts, provider receipts, raw responses and participant identifiers. |

World Lab owns implementation and reproducibility on its dedicated branch. Upstream remains the reference. Review shared assumptions with Marek before proposing canonical integration. A participant supplies actual choices. The system cannot manufacture human observations.

## Beyond the first demonstration

The following windows are planning estimates, conditional on the previous milestone and participant availability.

### Weeks 2–3 · What survives replacement?

- Support multiple local or authenticated participant seats with separate sight and private memory. Add explicit join, leave, pause and withdrawal of consent. Keep a participant's identity separate from their controller.
- Start from one common history and fork continuing human control, human approval of AI suggestions, gradual delegation and immediate replacement. Compare with AI from inception. Include script-only and same-controller handoff controls.
- Vary takeover share separately from action speed, information, cognition and communication cost. Begin with equal opportunity, then isolate Atlas asymmetries one by one. Test whether offers remain available when a decision is applied.
- **Exit test** — same-controller forks reproduce identical traces. A takeover changes decision provenance without transferring ungranted property. Report person-level losses alongside aggregate material outcomes.

### Weeks 3–4 · Discovery, knowledge and real stakes

- Integrate the hidden material law behind an adapter. Allow experiments, recipes, equipment, local records and messages. Infer the skill tree from successful input–output dependencies. Keep failed attempts and false theories visible.
- Introduce bounded computation, memory upkeep, scarce execution and voluntary knowledge transmission independently. Compare continuity, curiosity, lineage and delegated objectives. Include a no-growth objective. Track who supplied every goal.
- Test death as permanent loss of a running identity and unshared memory. Test inheritance, copies and succession separately. Do not infer subjective suffering from software state.
- **Exit test** — a record can spread, be wrong, be corrected or disappear. An independent party can reproduce an invention. New abilities change feasible physical actions.

### Weeks 4–5 · Firms, obligations and economic lift

- Introduce three or more independent parties, storage, repeated shocks, switching and expiring opportunities. Permit voluntary transfers, communication and limited revocable control. Add a constrained programmable substrate only after isolation checks. Never execute arbitrary participant code on the host.
- Record proposals, assent, delivery, default, resale and consequences separately. Test saving, gifts, spot purchase, pooled risk and automation as competing explanations. Seek transfer of a claim to a third party before looking for higher-order instruments.
- Compare cheap communication with expensive verification and vice versa. A firm candidate must involve continuing discretion over unforeseen decisions. Compare with an editable instruction and the ability to refuse.
- **Exit test** — scripted participants using only local information can construct each candidate arrangement, decline it and lose from it in some regimes. Independent readers can reconstruct what happened without relying on economic vocabulary.

### Weeks 5–6 · Political economy and historical accumulation

- Expand toward eight regions with transport frictions, policy seats, explicit welfare constituencies and auditable lobbying. Distinguish imposed public institutions in Inheritance from institutions first assembled during Genesis.
- Compare regional policy mandates, changing policy beliefs, generational replacement, irreversible equipment and knowledge transmission. Permit failure or disappearance of institutions.
- Test whether production creates demand for genuinely new inputs, and whether institutions create demand for their own maintenance. Remove a proposed source of demand in a matched fork and observe subsequent use.
- **Exit test** — separate changes in welfare, nominal activity, concentration and policy. Show at least one negative control in which a policy or institution has no advantage.

### Weeks 6–8 and onward · Long histories and public apparatus

- Benchmark 8, 32, 128 and 512 seats progressively on CPU. Compare 64, 512, 4,096 and 100,000 turns only where state can still change. Scale model calls after measuring actual demand per agent and verifying budgets privately.
- Estimate uncertainty across independent founding histories. Use exploratory variance and a declared meaningful effect for power. Freeze fresh confirmatory protocols separately. Check autocorrelation, regime shifts, tail losses, survival and late windows.
- Build an original navigable map with a replay clock, selected agent, exchanges, transcript excerpts, invention genealogy and institutional timelines. Provide a kiosk mode, local reset, accessible text view and offline recorded fallback. Clearly label live, recorded and hypothetical views.
- **Exit test** — a visitor can trace a consequence from an aggregate graph to a decision and its material effects. An independent researcher can reproduce the aggregate from reviewed records. Public use requires participant safeguards and a separate installation rehearsal.

## What would count as an answer?

| Question | Stronger evidence | Rival explanation to test |
|---|---|---|
| Does AI dissolve firms? | Less enduring discretion after takeover while physical service persists | Mass failure, a change in names or selection of only surviving employers |
| Does lift emerge? | New, consequential layers of transferable claims independently adopted | Mechanical folding, duplicate turnover, gifts or unfulfilled promises |
| Can both happen together? | Less delegated authority in production alongside deeper claims in the same histories | Different denominators, different populations or one unrepresentative episode |
| Does an abstraction become necessary? | Loss after removal exceeds a matched disruption even with functional substitutes | Missing information, short reconstruction deadlines or shared capacity constraints |
| Is demand endogenous? | A newly produced capability generates repeat use without an assigned final buyer | A reward rule, survival tax, prompt suggestion or external purchase |
| Does past organization matter? | Convention effects persist after physical stocks and shocks are matched | Starting reserves, aging infrastructure or finite observation windows |

No EBI readout until nominal activity and realized material welfare have compatible definitions and units. If welfare is zero, show the ledgers separately. Do not force financial complexity into the simulation to make it measurable.

## Operating discipline

Publish validated changes and hourly status on the research branch while the Mac is available. Report what changed, the strongest rival explanation, next test and any blocked capability. Keep evidence classes distinct. Freeze before observing answers. Stop individual invalid tests, preserve the failure and continue useful work on independent tracks. No silent retries or threshold changes.
