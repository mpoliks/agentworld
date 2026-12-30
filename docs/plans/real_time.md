# Time in the day

Written on 30 December 2026, before any model has lived by this clock. Code: `scripts/swarm/native/live.py`. Tests: `engine/tests/test_native_live.py`.

## Why

Until now a day had two rounds. In each, everybody answered at the same time, and only then did anything happen. Roberto Alonso Trillo found in [GROUND-EXCHANGE.md](https://github.com/mpoliks/agentworld/blob/ws/H6-world-lab/docs/world-lab/seat/GROUND-EXCHANGE.md) that a payment on the same day was therefore impossible, and planned four mornings for one building job. Marek's question is what deals cost among agents. A cost that comes from our clock says nothing about that.

In the last long world (written-1401, 177 days):

- 24% of the words said to one being were answered on the same day, 36% on the next, and 26% not within five days.
- In 17% of the contacts both spoke or acted in the same round, neither having seen what the other did.

## The change

1. **A day has 24 hours.** Everybody begins at some hour between 0 and 6, drawn anew each day. A piece of work takes 3 hours, an answer without work a quarter of an hour.
2. **What one does happens at once,** and whoever is near sees or hears it at that hour.
3. **After each answer a being says how it goes on:** go on, wait until somebody turns to it, listen to all talk nearby, or end its day. Waiting costs nothing.
4. **Two who are in touch take turns.** Who has spoken or dealt with somebody by name, today or yesterday, is never asked at the same time as the other. All others can think at the same time, those near one another within the same hour. Nobody is ever more than 6 hours ahead of anybody else.
5. **Up to 6 answers a day** from one's own head, 10 with machines that think. It was 2 and 5. Each answer still costs energy by how long one thinks, and speaking costs energy by the word. So a deal still has a price, but it is what the beings spend on it.

Nothing else differs. Machines and programs still work once a night. `--live` goes with `--ground shared` and `--ground apart` alike, and all older worlds keep their old clock.

## The free check

The same two scripted beings make the same deal: an offer, a yes, half the pay, the work and word of it, the other half. On 40 maps:

| | Days from offer to last payment |
|---|---|
| With the new clock | 1 on all 40 |
| With two rounds | 3 on 21 maps, 4 on 16, 5 on 3 |

The tests also hold that no word is heard before the hour at which it was said, that two who talk are never asked at the same time, and that a slow answer holds up nobody far away.

## What to watch

- **More answers cost more,** in money for us and in energy for the beings. How many they use is up to them, and we will count it.
- **Do they wait?** Whoever ends the day early is still reached only the next morning. If most do, the old delay is back by their own choice, and that is then a finding.
- **What this does not tell apart:** the new clock also gives more answers a day. A difference from older worlds can come from either.
- **The order of far-apart acts** within the 6 hours can depend on how fast a model answers. Each answer's hour is in the record.

## How it is run

`scripts/in_docker.sh python -m scripts.swarm.native.anything_run --ground shared --live --seed 1501 --days 100 --cap ... --spend-approved`, and the same with `--ground apart` for the comparison. The worlds are then called `live-shared-1501` and `live-apart-1501`. The measure is the one in [shared_ground.md](shared_ground.md).
