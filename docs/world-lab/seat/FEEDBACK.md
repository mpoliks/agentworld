# What can change after the first command?

[DELTA](DELTA.md) and upstream use the same [native spatial observation](../../../scripts/swarm/native/sandbox.py#L800-L812). It marks a site underfoot with HERE. When no site exists at that coordinate, the information is implicit. Our instructions already said gathering happens where the inhabitant stands and that moving and gathering can happen on the same day. We cannot explain the earlier error by a missing map.

The [upstream runner](../../../scripts/swarm/native/sandbox_run.py#L89-L125) permits up to three looks, with up to ten actions per look. It charges for thinking and, when requested, returns action results, recent news, mail, balance and remaining work before a new decision. Our [single submission](open_world.py#L26-L66) commits three slots before execution. The analyst receives the results. The inhabitant cannot revise those orders today. This difference could affect recovery after a mistake. It cannot explain the first command, and a later correction would not pass an errand that forbids refusals.

## Two separate engineering checks · no model decisions

* [Current tile](tile_status.py) labels only a cached observation, distinguishing no site, empty stock and positive stock. Both rehearsal openings retained the exact same world state across rendering, review and settlement-page inspection. No label directs a move or sorts alternatives. This prototype is isolated from live sessions.
* [Second look](second_look.py) keeps a three-slot total. Two synthetic seats use one command each and see their own result, position, balance and remaining work before the last two slots. Each stage shuffles execution. New messages remain delayed. A disposable copy guards against partial settlement. No executable programs, external controllers or live sessions.

In the second fixture a gather away from any site fails. Waiting afterwards is the baseline. Moving one tile and harvesting a full site instead returns 3.00 less 0.08 travel and 0.20 gathering, a **2.72** improvement before charging for the extra look. The successful initial plan of moving and gathering twice improves by **5.52**. The first mistake still consumes a slot. The threshold is specific to this example. The corrective branch is scripted and knows the destination. An already committed identical tail would do just as well. A causal information test needs uncertainty about the first outcome and a blind continuation control. The fixture assumes both can afford the fee.

## Reading existing evidence

No model was called and no history replayed for this audit. [OPEN1 aggregate](OPEN1-aggregate.json) records 62 settled gather events on each continuation, days 7–30. [Export](open_export.py#L17-L33) includes all materials and zero yields. [Gather charges](open_counts.py#L60-L82) divided by 0.20 recover counts for each seat.

| Seat | Intact gathers | Other fork gathers | Intact gross energy | Other fork gross energy |
| --- | ---: | ---: | ---: | ---: |
| 1 | 18 | 16 | 32.95 | 41.95 |
| 2 | 21 | 23 | 24.86 | 23.68 |
| 3 | 23 | 23 | 43.74 | 43.21 |
| Total | 62 | 62 | 101.55 | 108.84 |

There were no messages to hide. The 7.29 difference cannot be attributed to speech. Gross energy per event mixes energy and material gathering. The published counts cannot give attempted work, refusals, destination or stock at execution. Future exports should separate attempts from settled commands and gross physical gains by resource, without writing new events into the engine.

10:40 UTC session checks found only World Lab updated. No new upstream feedback.
