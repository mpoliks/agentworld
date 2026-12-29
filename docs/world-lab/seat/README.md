# A seat in the Sandbox

**Scripted simulations — no LLM decisions.** Choose an offline example to observe a fixed history or start a local server to make decisions. These are separate prototypes. [Seven-day plan](PLAN.md) · [Research dashboard](../README.md)

## Watch offline

Download any HTML file and open the saved copy in a browser. Each works on its own. No repository, Python installation or account required.

| Question | Open | Try this |
| --- | --- | --- |
| When could a receipt affect a decision? | [Download the receipt table](https://raw.githubusercontent.com/mpoliks/agentworld/ws/H6-world-lab/docs/world-lab/seat/J15.html) · [J15 notes](J15.md) | Compare the first two rows and the two crowded queues. |
| What did the collector know? | [Download the timing example](https://raw.githubusercontent.com/mpoliks/agentworld/ws/H6-world-lab/docs/world-lab/seat/J11.html) · [J11 notes](J11.md) | Go to step 3. Switch to Observer and change the order. Return to Seat A and try the free check. The interleaved order is hypothetical. |
| What changes when a script takes over? | [Download the handoff replay](https://raw.githubusercontent.com/mpoliks/agentworld/ws/H6-world-lab/docs/world-lab/seat/J6.html) · [J6 notes](J6.md) | Compare B and C on day 3, then inspect day 4. One branch copies the other’s actions directly. Both start from the same history. |

J11 uses invented arithmetic. J6 replays a synthetic Sandbox fixture. J15 compares six scripted cases. All three viewers work offline and accept no player decisions. Their data and page structure have been checked. Browser layout and keyboard review are pending.

## Try a local session

Use a checkout of `ws/H6-world-lab` with Python 3.10 or later. Run one command from the repository root, then open its address. Use invented data only. Local processes and other tabs can access the same session. Only stop a process you started, using Control-C in its terminal. If a port is already occupied, leave that service alone.

| Purpose | Command | Address |
| --- | --- | --- |
| [Participant · seven decisions and replay](J33.md) | `python3 docs/world-lab/seat/participant.py --week` | [8776](http://127.0.0.1:8776/) |
| [Participant · local map, harvesting and transfers](J28.md) | `python3 docs/world-lab/seat/participant.py` | [8775](http://127.0.0.1:8775/) |
| [Operator · mock preview, balances and comparisons](J25.md) | `python3 docs/world-lab/seat/integrated.py` | [8774](http://127.0.0.1:8774/) |
| Play a seat with seven scripted neighbors | `python3 docs/world-lab/seat/serve.py` | [8769](http://127.0.0.1:8769/) |
| Delegate one day to a collector and regain control | `python3 docs/world-lab/seat/rehearsal.py` | [8771](http://127.0.0.1:8771/) |
| Refuse or revoke a mock request | `python3 docs/world-lab/seat/preview.py` | [8773](http://127.0.0.1:8773/) |

The [delegation rehearsal](J3.md) starts in memory. Optional recording stores plain text in a separate private folder. The [permission preview](J8.md) shows a fixed invented payload. It cannot grant real permission, connect to a model or change your seat. [Settlement](J9.md) and [restart](J10.md) tests are engineering fixtures. Live recovery and authenticated participant access remain open.

## First turn on port 8769

On macOS, `Play.command` also starts the original seat server. A refresh retains this session. Closing the server loses the whole rehearsal. Each tab on this computer shares one seat. Keep it local and use fictional messages only. The original Atlas opens separately and requires internet access for its chart and equation libraries.

Select the energy site at 4,0, click Move here, then + Gather and Resolve day. Review the previous observation with the slider. The other seven players move toward nearby energy and gather. They cannot answer messages or agree to deals. You can speak, transfer and remember, but a study of negotiation requires new controllers. This is a reduced action set over the unchanged original engine. The map shows local information only.

## Checks on 28 December

`python3 docs/world-lab/seat/check.py` exercises the adapter against a direct rollout on the same seed. The two paths share the collector policy and observation code. The comparison checks scheduling and settlement, not independent implementations of physics. Event logs and random state matched through day 54, when the scripted participant was gone. Two remained awake at 64. No survivors after day 252. Subsequent checkpoints were inapplicable. Native energy renewal includes a declining factor of 0.991 per day. This single fixture cannot isolate that effect from depletion, weather or the limited policy.

The original Sandbox tests yielded eight passes and four skipped tests for isolated code execution. The rehearsal excludes executable programs. Browser rehearsal on a separate server resolved a move and gather, then displayed day one in replay. No human evidence collected.
