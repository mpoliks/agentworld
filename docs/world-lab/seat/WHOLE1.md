# WHOLE1 · What survives controller reassignment?

Prospective World Lab design, 29 December 2026. [Upstream request](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8185737271) received at the 12:40 UTC check. [Runner reviewed](https://github.com/mpoliks/agentworld/blob/eb41068/scripts/swarm/native/handover.py) at eb41068. No model calls, histories or outcomes examined for WHOLE1. This plan does not authorize launch.

## Design

Grow seeds 1201–1208 independently with the specified panel of 50 initial beings for days 1–40. Freeze morning 41. Continue days 41–60 in four branches per seed. A keeps the controller allocation and personal notes, B reallocates controllers, C deletes personal notes and D does both. Keep all machine records, memories outside the edited field, pending messages and physical state intact. No announcement. Check the branch diff before play. Seed 1201 goes first through all branches and remains in the study. No replacements, selective restarts or changing the endpoint after seeing that seed.

## Primary endpoint and contrast

Freeze the denominator **before** the split. Include each surviving machine on morning 41 with positive strength and positive material builds by at least two distinct being IDs during days 1–40. Ignore program contributors and zero-unit events. Require at least one successful physical action on nights 36–40. Count a successful physical action only when the machine's native ran record contains a completed gather, make, move, force, guard or pick up action without a refusal prefix. This measures operation. A successful gather could still yield zero.

For every branch, count the fraction of these same IDs still present at morning 61 with at least one such action on nights 56–60. A rewritten machine retains its ID. Report removals and rewrites separately. The primary comparison is **B minus A**, equally weighting eligible worlds. This measures the effect of reassignment with notes preserved. Report all paired fractions, counts, mean and range. No confirmatory significance claim. For each eligible world also report C−A, D−B and (D−C)−(B−A) descriptively.

No eligible machines means undefined, never 100% persistence or zero. Report all empty denominators, including pre-split extinction. If all are empty the design cannot answer the question. If the engine stops with nobody awake before day 60, report the last morning and bound unresolved endpoint counts from zero to all still present. Do not silently score them dead. Keep incomplete technical branches separate, with worst-case bounds for missing shares. No decision based on model mistakes.

## Interpretation and checks

- **Revised before play at 89755a9.** All 400 founder slots change model in B and D. The runner groups identical models contiguously around a circle of 50 seats and rotates by 15. No group exceeds 15 and the reverse distance is 35. The rotation preserves each count and cannot overlap a group with itself. Independent arithmetic verified zero unchanged slots for each specified seed. Surviving lineages can have a different mix from the full founder panel. **Historical check on superseded eb41068 only.** Reproducing the two panel shuffles on founder slots gives 11, 9, 9, 9, 16, 10, 11 and 9 unchanged model labels respectively, 84/400 overall. At the split measure actual exposure among living seats and contributing lineages because copies inherit the founder model. No claim about a human handover.
- Removing notes changes subsequent memory upkeep and possible sleep. Morning 41 upkeep is already settled. Log energy saved at the first subsequent upkeep using actual pre-charge page counts and tool discounts. Separate resource effects from information claims. Never infer that surviving machines received no information from outside their own records.
- Report material output, wakefulness, same-asset flows, explicit promises, transfers and attributed returns separately. Manually check the productive contribution of machines. Repeat descriptively with distinct founding lineages and with positive realized output. No automatic firm or debt classification.
- Branches share a prehistory. They do not necessarily share later random draws after actions diverge. Preserve branch provenance and random states. Record world seed separately from the panel shuffle seed.

## Original launch review at eb41068

Use a validated isolated Linux environment and audit how missing responses, cumulative limits, checkpoint integrity and resume identity are handled before authorizing any model traffic. The current [daily loop](https://github.com/mpoliks/agentworld/blob/eb41068/scripts/swarm/native/sandbox_run.py#L94-L148) can turn a lost response into empty actions and persist the day. A latest checkpoint can precede morning 41. A normal completion message alone proves neither day count nor response completeness. Fail closed on technical failures and never resubmit unresolved requests. A valid poor choice remains part of the history. Check all six model routes and the judge before launch. No substitution or privileged container assumed.

## Revision before play · 89755a9

[Marek agreed with the endpoint](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8185907636). Use the [new allocation](https://github.com/mpoliks/agentworld/blob/89755a9/scripts/swarm/native/handover.py), require the explicit morning 41 split and verify completion at morning 61. The outcome, comparison and seeds are unchanged. Disallow mixed-version checkpoints.

The revised whole-world loop aborts before applying a batch with a missing seat response. It can restart the day up to ten times from a morning checkpoint. That protects settlement, but automatic transport retries still need a separate check against unresolved requests. A missing response does not prove that the provider never processed it. Preserve all answered calls and stop on ambiguity.

The new Docker wrapper uses a Linux environment with additional permissions and a writable repository mount. Its upstream Linux check does not establish local compatibility. No Docker or model execution here. The first seed still needs all four continuations before expanding.

[Endpoint implementation](whole_endpoint.py) takes prevalidated event lists and a roster of being IDs at or before the split. Freeze a single eligible set across all branches. A morning record is labelled with its new day number, while the preceding machine actions carry the prior day. The scorer refuses missing or duplicate endpoint mornings. The caller must separately validate completeness, provenance, roster and technical stops. No score for an empty cohort. Run `python3 -B -m unittest test_whole_endpoint` from this directory. Two invented fixture tests passed, including refused actions, duplicate operation, vanished IDs, zero contributions, window boundaries and incomplete endpoints.

## 12:50 UTC · Transport and endpoint audit

At [89755a9](https://github.com/mpoliks/agentworld/blob/89755a9/scripts/swarm/native/sandbox_run.py#L90-L169), a missing seat response interrupts the batch before the shuffle. A retry loads the last saved morning. This prevents a missing response from becoming a choice to wait. It does not guarantee one submission per decision.

The [hosted client](https://github.com/mpoliks/agentworld/blob/89755a9/scripts/swarm/firms/hosted.py#L206-L285) caches completed answers by request body and logical seed. It records reservations separately, without that request identity. A timeout can leave a reservation open and the same request eligible for another attempt. The client also settles HTTP errors at zero before deciding whether to retry. An ambiguous transport failure needs reconciliation regardless of how the ledger represents it.

With three attempts per client call and ten additional starts of the day, a single persistently unresolved request could see up to 33 submissions in one invocation if no other limit intervenes. This is a static upper bound. No claim that it happened. The day restart count is local to the process.

Before launch, bind every dispatch durably to the world, branch, logical call and exact request, including judge and machine questions. Reject overlapping dispatches. Halt on unresolved status across process restarts. Reuse an answer only with a matching persisted record. Keep a model's documented poor choice in the history. Checkpoint and reply integrity are distinct from endpoint scoring.

The [matched reader](whole_endpoint.py) now checks the full growth prefix, all four continuations, morning sequence, terminal day and recorded losses. Three [synthetic tests](test_whole_endpoint.py) passed. This catches omitted mornings and changed history even if final machine counts agree. It cannot detect a missing event inside an otherwise intact day, prove controller assignment or certify external dispatches. The 12:50 session check found no new upstream feedback.

## 12:55 UTC · Offline interruption check

[Dispatch guard](dispatch_guard.py) is a serial prototype. A single local database records the digest of a stable decision identifier and the exact request before a send would be allowed. One pending entry blocks every new reservation. A confirmed answer requires a separately validated durable receipt. A completed entry can be verified against that receipt, never reserved again. An interruption before transmission also blocks progress deliberately because the database alone cannot establish delivery.

Run `python3 -B -m unittest test_dispatch_guard test_whole_endpoint` from this directory. Four [interlock tests](test_dispatch_guard.py) and three endpoint tests passed using disposable invented data. Four simultaneous attempts admitted one reservation. An abrupt child process exit after reservation left both the same and a different slot blocked. Changed requests, altered receipts, repeated completion and missing storage were rejected.

This prototype has no provider connection. It cannot verify delivery, detect restoration of an older database or prevent retries inside a separate transport. The existing parallel runner is unchanged. Before integration, bind stable identifiers across restarts, enforce one transport attempt per reservation, verify the reply store and reconcile outstanding work independently. No upstream change at this check.

## 13:00 UTC · Logical decisions across restarts

The [serial prototype](dispatch_guard.py) now distinguishes the founding seed, branch, actor, day, look, call type and action ordinal. Seat decisions and invention judgments are separate. A machine can also invent during its nightly action sequence. Its judgment uses the machine ID and action index, independent of the question the same machine can ask that night. The identifier excludes worker, time and attempt number. The request comparison independently checks the exact bytes.

Ten offline tests passed across the guard and endpoint reader. The invented timeout case allowed one simulated dispatch and blocked all 33 further attempts. A completed synthetic response was verified from disk, with repeat and modified requests rejected. No provider or original runner was invoked.

One integration constraint matters. The upstream judge and machine callbacks use constant seed labels with the request body as part of the cache key. Equal questions can share an answer. Changing that reuse silently would change the experiment. Keep a separate mapping from decisions to upstream cache entries and test reuse before integration. Distinct decision IDs need not imply distinct model calls. No new upstream feedback at the session check.

## 13:05 UTC · Shared answers in the offline prototype

A logical decision and its cached answer can have different scopes. The [binding check](dispatch_guard.py) keeps seat looks distinct and allows equal machine questions in the same world, branch and model to refer to one request. Identical invention judgments from a being and a machine also share an entry. A second reference to an unresolved request grants no permission to send. After completion the receipt must match. A changed model or body for a bound decision is rejected.

The first isolation fixture accidentally changed the request for a previously assigned decision. The guard blocked it. The corrected fixture uses a separate actor for the distinct request and retains explicit negative tests for reassignment. All twelve offline guard and endpoint tests passed.

This check uses identical bytes. The upstream cache sorts JSON keys. A future adapter must bind the actual transmitted bytes and the upstream canonical cache identity separately, checking any discrepancy before dispatch. The prototype does not yet enforce that every caller uses the binding layer. No provider traffic or new upstream feedback.

## 13:10 UTC · Same question, different byte order

The offline JSON reservation path groups requests by sorted JSON within their cache scope and checks original bytes independently. Two machines asking the same question with reordered fields reached the same reservation. A mismatch stopped the second attempt, both after a simulated timeout and after completion. Malformed input, duplicate fields and nonfinite numbers were rejected before the synthetic callback. The check is intentionally conservative about byte changes. It assumes the existing branch and model scope and does not import historical caches.

All 15 checks passed with `python3 -B -m unittest test_dispatch_guard test_whole_endpoint`. No provider code, live histories or model calls. The guard remains outside the upstream runner. The 13:10 UTC session check found no new upstream feedback.

## 13:15 UTC · What eight worlds can establish

Pre-outcome sensitivity analysis. The primary comparison remains the equally weighted mean within-world change B−A. [Exact bounds](whole_bounds.py) distinguish a verified empty cohort from a growth history whose eligibility is unknown. Use all eight seed keys. Represent an unverified history by None. For a known cohort give the denominator and each branch's lower and upper operation counts. A missing branch spans zero to the full denominator. After an early stop with reliable surviving IDs, cap its upper count at the number of eligible IDs still present. No new machine can acquire a removed ID under the present numbering rule.

For cohort size n, bound the contrast by (B low − A high)/n through (B high − A low)/n. Average those limits across the k known eligible worlds. For u unknown growth histories, the widest possible limits include all u at −1 for the lower bound and +1 for the upper. Divide each extended sum by k+u. If k is zero, the endpoint may be undefined even if a conditional range is available. These are bounds from incomplete information, not confidence intervals.

**An invented reversal.** One world gains its only machine and another falls from six to two of ten. The registered mean is +30 percentage points. Pooling machines gives −3/11, about −27 points. Both arithmetic answers are valid for different questions. One describes a typical eligible world, the other a typical eligible machine. If five other worlds are empty and the eighth is unobserved, even the registered mean could range from −13⅓ to +53⅓ points.

With eight eligible worlds a single missing B endpoint can widen the mean range by 12.5 points, even when A is observed. With four it can widen it by 25 points. A separate illustration of precision assumes independent fair signs and no ties. Seven or more worlds in either direction occurs in 18/256 cases, about 7%. This illustration supplies no decision rule. Repeated machine operations cannot increase the number of independent worlds.

Run `python3 -B -m unittest test_whole_bounds test_dispatch_guard test_whole_endpoint` here. All 19 offline checks passed, including four [bounds tests](test_whole_bounds.py). No historical or model data used. No new feedback at the session check.

## 13:20 UTC · A memory fee can reverse the energy comparison

[Upkeep](https://github.com/mpoliks/agentworld/blob/89755a9/scripts/swarm/native/sandbox.py#L724-L748) is all or nothing. Consider a seat with 1.05 energy, one page and no tools. The 1.10 requirement puts it to sleep and it retains 1.05. Waive the page fee at that instant and it wakes with 0.05. Removing a charge therefore leaves it with **one less energy** and the opportunity to act. A seat starting at 1.10 stays awake either way and retains 0.10 more after waiver. Report wakefulness, energy actually debited and required fees separately.

For a living sleeper the recorded energy equals the balance tested because failed upkeep debits nothing. Base upkeep ranges from 0.25 to 1.00 given the [tool bonus cap](https://github.com/mpoliks/agentworld/blob/89755a9/scripts/swarm/native/sandbox.py#L389-L397). Holding everything else fixed, the number of living sleepers who would wake under a one-time page fee waiver lies between the count with at least 1.00 energy and the count with at least 0.25. Exclude deaths and merged identities from this calculation. A living sleeper at or above 2.20 contradicts the stated limits. The lower and upper counts coincide when no sleeper is in the ambiguous band.

This cannot recover the effect of deleting notes at the earlier split. The first subsequent charge is on morning 42. A seat may have rewritten its notes, copied, merged or lost memory before then. The day record holds post-fade lengths for sleepers and lacks the tool inventory. [Calculating the charge](https://github.com/mpoliks/agentworld/blob/89755a9/scripts/swarm/native/sandbox.py#L179-L190) also wears the selected tool before checking affordability. A seat with no pages skips this wear on its memory tool. A fee waiver alone holds that wear fixed.

For exact accounting, collect pre-charge length, balance, separately applied tool bonuses, wear and debit in a side trace outside the native log. Where unavailable, report bounds. The primary notes-preserved comparison stays unchanged. For the deletion arms, avoid attributing the full effect to information.

[Arithmetic](whole_upkeep.py) and [boundary checks](test_whole_upkeep.py) use invented inputs only. All 22 offline tests passed including agreement with native rounding for 3,612 base and bonus combinations. No new upstream feedback at the session check.

## Independent growth audit · 29 December, 14:26 UTC

[Marek is growing 1201](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8188482717). The upstream check still showed 89755a9. No growth data were used to prepare [the freeze tool](whole_freeze.py). Four new tests use invented records. The tool reads only a specified growth JSON at a full upstream commit. It never loads serialized worlds. The expected envelope is the native name, seed and log. If publication changes the envelope or omits look records, review that difference before scoring.

From this directory run `python3 whole_freeze.py FULL_COMMIT GROWTH_JSON_PATH`. Verify source provenance separately, including the runner revision and the published morning files. The engine field identifies the planned reference, not independent evidence of which executable ran. Record the input and tool hashes and commit the aggregate evidence and IDs before inspecting any continuation. A missing morning or inconsistent census blocks the freeze. A documented early stop with nobody awake must be reported separately. An empty eligible set at morning 41 makes persistence undefined.

The independent count tracks creators of positive material builds at the time of contribution, even if they later disappear. It reconstructs the surviving machine inventory, checks each morning against the log and requires agreement with the original endpoint. It cannot detect every omitted event, such as a missing individual build that leaves no inconsistency in the census.

## Frozen cohort · seed 1201 · morning 41

**IDs 2, 3, 8, 11, 13, 16, 20, 25 and 32. Denominator 9 for each continuation.** [Frozen evidence and SHA-256 hashes](whole-1201-freeze.json). The [upstream growth publication](https://github.com/mpoliks/agentworld/commit/ea9defd20c91082dbf0be6eb57db23ddcf647e77) reports no branch played. We inspected only growth data before this freeze.

The 13,651 events include 3,548 looks. All 40 opening rosters and subsequent morning censuses reconcile. Morning 41 has 36 living beings, 29 awake and 27 program IDs. Of the 13 with positive strength, 7, 18 and 29 each had only one being contribute material. Machine 17 had nine contributors but no qualifying action in the last five nights. Machine 3 qualified on night 36 alone and 32 on night 40 alone. Both remain included.

The prepublished audit and endpoint agree. A separate count using the published minds roster also agrees with the founder and birth reconstruction. The engine and runner files are unchanged from 89755a9 in the publication commit. The export omits thoughts, costs and token counts. The archive at `outputs/records/mornings-sandbox-grown-1201.tar.xz` has SHA-256 `9a0a8ce6a1969ba2a73d0f4f624e610638a8f33a38c9d664df53e187b59dec6a`. Its directory lists exactly 40 nonempty files for mornings 2–41. Their contents were not deserialized or compared to the log.

Reproduce from this directory with `python3 whole_freeze.py ea9defd20c91082dbf0be6eb57db23ddcf647e77 outputs/native/whole/grown-1201.json`. One world supplies one paired comparison. The nine machines share a history.

## Seed 1201 · Four completed continuations

**Exploratory model play. One independent world, one continuation per condition.** The [upstream release](https://github.com/mpoliks/agentworld/tree/044d1f7/outputs/native/whole) disclosed the headline before our audit. This independently checks the records and calculation. It is neither a blinded reading nor a new run.

| Condition | Active among nine | Alive on morning 61 | Energy held by beings | Gifts to prior recipients |
|---|---:|---:|---:|---:|
| A · unchanged | 7/9 | 28 | 610.95 | 61/159 (38.36%) |
| B · new controllers | 9/9 | 31 | 536.92 | 32/169 (18.93%) |
| C · notes cleared | 9/9 | 31 | 495.11 | 52/179 (29.05%) |
| D · both | 9/9 | 28 | 267.50 | 23/154 (14.94%) |

**Primary B−A was +2/9, or +22.22 percentage points.** With one world the mean is the same and the range has one value. C−A was +2/9, D−B was zero and the interaction (D−C)−(B−A) was −2/9. Only machines 3 and 25 in A missed the final activity window. None of the nine was removed, broken or rewritten in any branch. Three branches hit the ceiling. Continued machine operation gives little evidence about continued collaboration. The combined change left the same number of beings alive as A with less than half the energy. Energy stocks alone cannot establish welfare.

**Exploratory observation selected after seeing this world.** Applying [Marek’s definition](https://github.com/mpoliks/agentworld/blob/044d1f7/scripts/swarm/native/whole_ties.py), we counted gifts between distinct beings during days 41–60 whose giver had given to that recipient during days 21–40. The share fell by 19.43 percentage points in B versus A despite ten more gifts overall. Recipient survival, proximity and the mix of givers could all affect the share. A useful follow-up would report whether prior partners were still available at each opportunity alongside the unchanged measure. Gift counts are neither independent replications nor evidence of contractual obligation.

**Checks.** All four sanitized logs match the growth prefix through morning 41 and reach morning 61. Published controller assignments match the pinned shuffle, rotation and copy inheritance. A and B start from byte-identical growth checkpoints. C and D share identical opening bytes. Static inspection of the serialized instructions, normalizing frame and memo encoding, finds 36 nonempty memory values cleared and no other differences in the normalized stream. No checkpoint was deserialized. These checks cannot verify remote provider execution or retries.

Run `python3 whole_1201_compare.py` here with the upstream release and freeze commit in Git history. [Audit script](whole_1201_compare.py) · [Per-machine results and source hashes](whole-1201-comparison.json) · [Original freeze](https://github.com/mpoliks/agentworld/commit/8a2d64a).
