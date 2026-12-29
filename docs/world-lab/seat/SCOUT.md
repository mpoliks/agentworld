# Does knowing where to go save any movement?

**Exact geometry audit · no model decisions.** A possible market for knowledge has a surprisingly strong free alternative. Suppose an inhabitant knows two possible resource locations but cannot see either stock. A nearby inhabitant can send information now. The message arrives next morning. Can the first inhabitant instead move today to inspect both sites tomorrow, without adding any steps to the trip?

For every start and unordered pair of unseen locations within one day's travel on the 8 by 8 board, [scout_bound.py](scout_bound.py) checks every reachable observation point. Native sight is four, travel six and distance is the larger coordinate difference. Minimize the maximum excess distance over the two routes through that point. All **11,308** configurations have minimum zero. This is exhaustive enumeration of geometries, not independent economic observations.

From (1,1) move to (3,3). Both (7,1) and (1,7) become visible next morning. Whichever is rich, two steps plus four equal the original six. Both strategies can move and gather twice on day two. Orders are fixed before movement, so neither can use a new observation mid-turn. A report of yesterday's stock can also be stale. Blind immediate gathering is another alternative.

This rules out a movement saving against that scout under constant load, stable movement costs, no interference and a free first-day slot. It does not rule out value when the slot has another use, when remaining at the origin matters, when the sites themselves are unknown, or when several destinations compete. Test the value of staying at a productive origin before paying for hosted histories. Include immediate departure and partial gathering before scouting among the alternatives.

## Session record

29 December, 09:53 UTC. Session checks showed only the World Lab branch changed since 09:48. No new upstream feedback. [ACCESS](ACCESS.md) closed before play. [CAL2](CAL2.md) and [DEMAND](DEMAND.md) remain separate from this calculation.
