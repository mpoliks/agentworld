# Factory baselines: how much does "random" matter?

**Status: design fixed 2026-12-23, before any of these games ran. Exploratory.** This is task 2 in
[issue 30](https://github.com/mpoliks/agentworld/issues/30), which Roberto left open.

The [baselines](factory_v2_baselines.md) say random play keeps production going after the outside buyers
leave, and that Gemma without reasoning does not beat it. Both rest on one definition of random. Here are ten.

| Kind | What changes |
|---|---|
| `even` | Nothing: every legal kind of move is equally likely (the same rule with new random draws) |
| `moves` | Every legal move is equally likely, so kinds with more options come up more |
| `cheap`, `dear` | Prices drawn from 1–12 or 37–48, not 1–48 |
| `slips` | One move in eight is rejected and wasted, about Gemma's rate |
| `restful` | Half of all turns are rest |
| `quiet` | Never talks, cancels or leaves a partnership |
| `solo` | Never trades or partners |
| `no-tools` | Never builds, alone or with others |
| `gemma-mix` | Kinds of move weighted by how often Gemma chose them in stage 3 `control`, details random |

Same games as before: buyers leave, stay or never arrive, 200 games per cell, seeds 2001–2200, turns 12–51.

**Two questions, per kind:**
1. Does production continue? Compare goods made then used with buyers leaving against staying and never.
2. Does it score at least what Gemma did (20.3 in `control`, 14.8 in the rerun)? That comparison uses
   seeds 201–232, the seeds Gemma played.

Every kind is reported. No kind was tuned, and no test is claimed.

```bash
.venv/bin/python -m scripts.swarm.factory_v2.random_kinds --games 200 --workers 6 --out outputs/factory/random-kinds
.venv/bin/python -m scripts.swarm.factory_v2.random_kinds --first 201 --games 32 --workers 6 --out outputs/factory/random-kinds
```
