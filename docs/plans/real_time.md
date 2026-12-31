# Time in the day

Written on 30 December 2026, before any model had lived by this clock. The first three days are at the end. Code: `scripts/swarm/native/live.py`. Tests: `engine/tests/test_native_live.py`.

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

## The first three days

Map 1500, 50 beings, `--ground shared --live`, played on 30 December 2026. It is a trial of the clock and none of the worlds to be compared. Record: `outputs/native/whole/live-shared-1500.json`. Beside it the first three days of written-1401, which had two rounds, but also another map and another ground, and 43 beings awake where here all 50 were. So the numbers show a direction and no size.

| Days 1 to 3 | New clock | Two rounds |
|---|---|---|
| Answers for a being and day | 2.9 | 1.5 |
| Words to one being by name | 171 | 39 |
| Things handed from one to another | 37 | 5 |
| Words of days 1 and 2 answered on the same day | 48% | 23% |
| Middle time until such an answer | about 1 hour | the next round |

- **They trade, and settle at once.** In ten cases matter went one way and energy the other, each time within one day. Eight of the ten were at exactly 1 energy for a unit, the rate that Kern had called out for copper on the first day. In nine the goods came first and the pay hours later.
- **They plan together.** On the first day Orla, Sabe and Enki agreed within three hours on a common deep well: what it takes, who brings what, and shares of 1, 2 and 2. Pram offered to bring stone the same afternoon. On day 3 they made it larger, as the store had sunk. By the morning of day 4 it had not been built, and salt and stone were missing.
- **Some work out the depth of the store, others learn it by building.** Sabe and Orla reckoned beforehand what size they need. Hask built too small, saw that it brought up nothing, and added to it the next day.
- **A quarter of the words still came too late:** 42 of 171 were read only the next morning, all because the other had already ended its day. That happened on 107 of 150 days of a being (we first counted 108, with an answer that could not be read; Roberto found it). Of those who chose to wait or listen, 76 of 117 were called. We leave this as it is: being out of reach is their own choice.
- One of 435 answers could not be read. Since then such an answer is no longer noted as "done", as Roberto asked for.
- **A slip of ours, corrected afterwards:** whoever was spoken to while it was still thinking could go on up to an hour before the words had been said. At most 6 of the 166 words and gifts with a later answer on the same day were touched by this. Now nobody goes on at an earlier hour than that of the last thing that reached it. Any world begun with the code before this note should be told apart from later ones.
- **A second slip, found in map 1502 on day 21:** an order to build that named the same matter twice ("3 stone, 2 ore, 1.80 stone, 1 coal", with 1.80 stone in hand) had it counted twice, and the pocket went below nothing. The check of the books at the end of the day caught it and the world stopped. Now what is named twice is there only once. No answer of days 1 to 20 names a matter twice in an order, so those days are the same by both versions; day 21 was begun again. 30,000 odd orders on four maps left the books in balance.

Three days say nothing about whether wells, credit or lasting groups come about.
