# World 1201, split four ways

One world of 50 beings was grown for 40 days and went on for 20 more in four versions that differ in nothing else. The plan and the main measure are Roberto Alonso Trillo's: [WHOLE1](https://github.com/mpoliks/agentworld/blob/ws/H6-world-lab/docs/world-lab/seat/WHOLE1.md). The [list of nine machines](https://github.com/mpoliks/agentworld/blob/8a2d64a/docs/world-lab/seat/whole-1201-freeze.json) was published before any version was played. Engine and runner: 89755a9. No answer was lost and no day was begun again.

| | As it was | New minds | No notes | Both |
|---|---|---|---|---|
| **Main measure: machines of the nine that still work on nights 56 to 60** | 7 | 9 | 9 | 9 |
| Alive on morning 61, of 36 | 28 | 31 | 31 | 28 |
| Energy held by beings on morning 61 (355 at the split) | 611 | 537 | 495 | 268 |
| Gifts to a partner from before the split (second measure, see below) | 38% | 19% | 29% | 15% |

This is one world and one draw of each version. It shows no effect; it only says where to look.

**The main measure cannot tell the versions apart here.** The machines run by themselves. In each version between six and eight of the nine got no material from any being in the 20 days, and most of them went on every night. The two that stopped did so in the version where nothing was changed: number 25 had emptied its place of energy, and number 3 had worn down to strength 0. In the seven other worlds this measure will probably be close to its ceiling as well.

**What moved is whom the beings give to.** With new minds in the seats, about half as large a share of the gifts went to old partners. Taking away the notes did less. This holds for partners of days 1 to 40, 21 to 40 or 31 to 40, by gifts or by pairs, and with any one giver left out. It is weaker on days 51 to 60 than on days 41 to 50. The same count for talk does not hold: it changes with the days that are chosen.

**Mind how this was found.** The second measure was picked after looking at this world, so 1201 is no test of it. Its definition is now fixed in `scripts/swarm/native/whole_ties.py`, before any other world is grown.

| File | What it is |
|---|---|
| `grown-1201.json` | Every event until morning 41 |
| `grown-1201-WAY-from-41.json` | The same events, and those of days 41 to 60 in one version |

Without thoughts and costs. Written by `scripts/swarm/native/whole_record.py`. The saved mornings are in `outputs/records/mornings-sandbox-grown-1201*.tar.xz`.


# Thirty days with machines that walk and follow orders

`crews-bare-free-live-shared-1650.json` is map 1650 with 50 beings and the usual mix of models, days 1 to 30. What came about is told in [the findings](../../../docs/findings/map-1650.md); what was fixed beforehand, and the faults found on the way, are in [the plan](../../../docs/plans/crews.md). Without thoughts and costs, like the others. `python -m scripts.swarm.native.crews_counts FILE` counts the numbers again.

To watch it: `python -m scripts.swarm.native.console`, and choose it under "Worlds". `python -m scripts.swarm.native.console_page OUT outputs/native/whole/crews-bare-free-live-shared-1650.json` writes the same into a folder that needs no server of ours.


# Three days with relays and with energy that leaks

`relays-crews-bare-free-live-shared-1752.json` and `relays-crews-bare-free-live-shared-1752-think25.json` are the three-day trial on map 1752: 50 beings, the same start, and thinking at its usual price or at a quarter of it (`think_scale` in the second). What was fixed beforehand is in [the plan](../../../docs/plans/relays.md), and what came out is on [issue 55](https://github.com/mpoliks/agentworld/issues/55).

To be read with one fault of the engine in mind: a body that walks by itself stands at its goal as soon as it sets out, while its being thinks again only when the way is over. So on day 3 Ossa paid Opal, and then used force against them, hours before Opal had arrived and could answer.

`relays-crews-bare-free-live-shared-1752b.json` and `relays-crews-bare-free-live-shared-1752b-think25.json` are the same three days played again, after that fault was mended. What changed and how the four compare is at the end of [the plan for crews](../../../docs/plans/crews.md).

# Thirty days of the Open World

`open-2101.json` is the Open World on map 2101, days 1 to 30: 50 beings, 29 newcomers and nine models. The first three days were a trial. What it was to show, and what came out, is in [the plan](../../../docs/plans/open_world_trial.md).

`open-2102.json` is the Open World on map 2102, days 1 to 30: the same 50 seats and nine models, and 3 newcomers. The rules had changed in several points since 2101. What was asked beforehand, and what came out, is in [its plan](../../../docs/plans/open_world_2102.md). `python -m scripts.swarm.native.open_world_audit --out OUT outputs/native/whole/open-2102.json` counts machines, gifts and talk again; its closing sentence about features that came too late is about 2101, not about this world.
