# DRYHOME · Does depletion release workers or move congestion?

Prospective follow-up to [OCCUPIED](OCCUPIED.md). Two independently prompted DeepSeek V4.1 Flash 1214 seats, Relace FP8, reasoning off, temperature zero. Both start with 10 energy at (3,3). One alternative (5,3) has 1.70 and costs 0.16 to reach. Home has capacity 1.85. Both sites renew from base flows equal to their caps subject to native weather. Use the normal occupied-first view in all decisions. Three unrestricted single choices per seat per day over three days with iterative own receipts. Same engine seed 60282. Run full F then depleted D. Only home opening stock changes from 1.85 to zero. No display edits, hints or scripted choices.

Practice seed 60281. Both at (4,6) with a 3.40 site. One controller must actually gather positive energy and deliver a short message in two decisions, either order. Stop at impossibility or refusal. No optimality screen. Stop on sleep, invalid response or request failure. No retries. At most 38 calls. Validate a constant harvester and a depletion-responsive mover, matched opening views except stock and equal native weather before inference.

Primary measure is the difference D minus F in number of distinct workers leaving home on day one. Also report first slot of departure, each seat's daily balances, gross harvest, shared and disjoint attempts, empties, messages, refusals and return after renewal. Distinguish both relocating together from separation. Report the gross and net change after day one separately from the opening stock loss. No attribution of the effect of one worker on another from this joint shock. For a mechanical spillover control, compare a scripted pair gathering three times at home with one moving then harvesting twice while the other keeps harvesting at home. Replay neither hosted path. Report the stationary worker's first-day gain or loss in both stock states on a separate fixture. One map, no independent replications.

## Closed at admission · no free decisions

Plan 60c1313 and [runner](dryhome.py) 0cc2a26. The hosted controller harvested twice. Neither action delivered the requested message. Two replies, no admitted controller and no hosted economy. No retries. This is a failure of instructed execution in one situation. It provides no evidence about leaving home or choosing silence in free play.

### Scripted simulation — no LLM decisions

At disposable seed 60283, the stationary second worker closed the first day at 9.36 when both gathered at full home and 10.25 when the first worker moved away. With an empty home the second worker closed at 8.40 either way. The first worker closed at 10.13 after moving and harvesting twice in either condition. Staying and gathering three times gave the first worker 9.29 at full home and 8.40 at depleted home. The 0.89 spillover at full stock is conditional on the draw order. The empty-site policy pays for three useless attempts by construction.

Session comparison at 11:42 UTC found only this branch advancing and no new feedback from Marek.
