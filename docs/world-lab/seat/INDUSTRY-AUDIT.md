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
