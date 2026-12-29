# Industry · Can a recorded machine actually work?

**Static code review · 29 December 2026 · 486a41f.** No model history inspected. The following example is arithmetic on invented inputs. It does not show how frequently this occurs.

The [history reader](https://github.com/mpoliks/agentworld/blob/486a41f/scripts/swarm/native/industry_counts.py#L66-L75) adds all material ever fitted to a machine. It uses this cumulative inventory to date the first functioning body with at least half of each power. The [world](https://github.com/mpoliks/agentworld/blob/486a41f/scripts/swarm/native/industry.py#L201-L213) removes material through work and nightly rust. These quantities can disagree even when nobody uses the machine.

## A false wind milestone

Take an empty program. On one day two builders each fit 3.60 fibre and two others each fit 3.60 stone. This fits the initial allowance of three work units per builder at 1.20 each. Nobody uses the machine. Overnight, rust removes 0.04 from each stock, rounding up from 0.036. The next day two fresh builders add 3.60 each, one of each material.

| Inventory after final build | Fibre | Stone | Balanced mass | Strength |
|---|---:|---:|---:|---:|
| Cumulative contributions | 10.80 | 10.80 | 21.60 | 1 |
| Material still present | 10.76 | 10.76 | 21.52 | 0 |

Both compositions meet the wind proportions. Under the [strength rule](https://github.com/mpoliks/agentworld/blob/486a41f/scripts/swarm/native/industry.py#L59-L66), a balanced body requires 24.00 less the 2.40 tolerance. The reader can therefore record the first working wind machine when the world still grants zero work. The difference is eight hundredths of a unit.

## Before interpreting a model history

Compare each reconstructed strength against the strength recorded on that build. A zero recorded strength rules out a working body at that instant. Positive strength alone cannot establish the proportions. For historical logs lacking surviving composition, mark uncertain milestones explicitly. Keep the original counts alongside any correction. For future histories record the actual post-build composition and powers outside the event stream, indexed by event position. Test a boundary case with rust and another with active wear.

This issue concerns the reporting of first capabilities. It does not establish an error in the scripted energy results, the simulation physics or any particular model outcome.

## 29 December · Two separate model histories at 7f55208

We read the [plain logs](https://github.com/mpoliks/agentworld/tree/7f55208/outputs/native/whole) without executing any recorded programs. The last day record is the following morning. Summing the awake flag and energy in hundredths over living beings gives these checks.

| Attempt | Completed days | Living | Awake | Energy | Programs placed | Build events |
|---|---:|---:|---:|---:|---:|---:|
| 1301 | 14 | 50 | 42 | 169.98 | 2 | 10 |
| 1301b | 25 | 8 | 8 | 19.88 | 2 | 0 |

The second attempt changed the prompt and gathering action together. It met the day 25 stopping rule. Two placements with no builds explain why programs in the log do not imply working machines. The cumulative-material issue above cannot create a build where none occurred.

In 1301b, 101 of 106 give events had beings at both ends. Imre sent Orla 34 salt. Orla returned 12 energy on day 8, 2 on day 17 and 5 on day 23. At the [reported posted rate](https://github.com/mpoliks/agentworld/blob/7f55208/docs/plans/industry.md) of four, even counting all 19 as payment covers only 14% of 136. That calculation assumes a uniform rate. Transfers alone cannot determine what both parties accepted, which transfers were care or what remained legally or socially owed.

## Scripted simulations — no LLM decisions

[The limited-visibility check](https://github.com/mpoliks/agentworld/blob/7f55208/scripts/swarm/native/industry_blind.py) includes development map 1301 alongside the 16 reserved maps. The authors disclose this. The [rounded pooled means](https://github.com/mpoliks/agentworld/blob/7f55208/outputs/native/industry_blind.json) cannot establish either held-out decision independently.

With 50 participants per map, 89% rounded across 850 implies 753–760 awake. Removing a map with at least 36 awake (reported minimum 72%) leaves at most 724/800 or 90.5%. If the removed map were the sole minimum, the remaining worst map could meet 80%. Likewise 83% implies 702–709 awake. Removing a map with at least 28 awake (minimum 56%) leaves at most 681/800 or 85.125%. These upper bounds do not establish a pass. Preserve the reported failures and request the existing per-map counts for a separate, exact check of maps 301–316. No rerun or threshold change is needed if those counts remain available.

## Third start · Model decisions · 1301c

The [third report](https://github.com/mpoliks/agentworld/blob/e59b632/docs/plans/industry.md) combines two time windows. The [registered](https://github.com/mpoliks/agentworld/blob/b341c30/docs/plans/industry.md) day-25 failure stands. Seven programs were placed but there were zero build events. Halving daily upkeep left 19 awake compared with eight in 1301b on the same map. One history per condition cannot separate the effect of upkeep from variation in decisions.

| Through completed day | Morning | Alive | Awake | Messages mentioning salt / all |
| --- | --- | ---: | ---: | ---: |
| 25 · decision point | 26 | 34 | 19 | 570 / 669 |
| 26 · end of published log | 27 | 30 | 17 | 573 / 673 |

The release contains 19 looks on day 26. The reported population matches the decision point, while the message totals include the extra day. The log alone cannot explain why play continued. Keep that day separate. Six distinct participants successfully gathered salt in either window. Frequent mentions alone do not identify a cause of failure.

Reproduce from the public event log without running the world, from this directory in a checkout with the upstream commit available.

```sh
python3 - <<'PY'
import json, subprocess
rows = json.loads(subprocess.check_output([
    "git", "show", "e59b632:outputs/native/whole/industry-1301c.json"
]))["log"]
for day in (25, 26):
    people, = [r["people"] for r in rows if r["kind"] == "day" and r["day"] == day + 1]
    events = [r for r in rows if r["day"] <= day]
    messages = [r["text"].lower() for r in events if r["kind"] == "say"]
    print(day, len(people), sum(v[1] for v in people.values()),
          sum("salt" in m for m in messages), len(messages),
          len({r["by"] for r in events if r["kind"] == "gather"
               and r["what"] == "salt" and r["got"] > 0}),
          sum(r["kind"] == "program" for r in events),
          sum(r["kind"] == "build" for r in events),
          sum(r["kind"] == "look" and r["day"] == day for r in events))
PY
```
