# From an economy run by people to one run by agents

The economy is built and has passed its free check ([result](#the-free-check)). No model has played in it yet. Nations with their own central banks are [designed, not built](#next-nations-and-those-who-set-the-price-of-money). This replaces the worlds that start from nothing ([deep_physics.md](deep_physics.md)). Those worlds showed how certain models behave. They did not show how finance behaves, because there was none to begin with.

## The question

When agents take over from people, do cheap deals dissolve the layers between those who make things and those who use them (the Coasean singularity), or do claims grow away from the things they stand on, perhaps in new ways (lift)?

**The two are not opposites, so we measure them apart.** One is the cost of a deal. The other is how much is built out of deals.

| | Few layers | Many layers |
|---|---|---|
| **Deals are cheap** | Coasean singularity | Lift without a brake |
| **Deals are dear** | A stunted economy | Finance as we know it |

What a deal costs may be exactly what has kept the stack low. If so, making deals cheap takes the brake off. The theory of frictionless markets does not settle this: where contracts cost nothing, it says roughly that the financial layers do not matter, and so not how many there will be. That is left to those who decide, and that is what we can watch.

## The world on its first day

Nothing here has to be invented. All of it is in use when the story begins.

- **Things people need.** Producers must spend before they can sell, harvests are uncertain, and households eat every day. So there is a real need for credit and for insurance.
- **Finance.** Money, a bank, deposits, loans that can be sold on, shares, insurance, and middlemen who live on fees. Debts are already owed on day one and fall due.
- **Law.** A court enforces written contracts. Anybody may write a kind of contract that did not exist before.
- **Somebody to answer to.** Each decider acts for an owner: a household that must eat, or an investor who wants a return. Nobody is told to invent, to lend or to trade.

## What we change

Two things change at once when agents take over: deals become cheap, and somebody else decides. We take them apart.

| | Deals cost what they cost today | Deals cost almost nothing |
|---|---|---|
| **Stand-ins for people decide** | A. today | B. better tools, same people |
| **Agents decide** | C. agents, old costs | D. the handover complete |

The cost of a deal is what it takes to find somebody, to settle terms and to have them kept. The stand-ins are fixed rules: few contacts a day, habits, standard contracts, trust in a middleman. They are not people, and we say so wherever we use them.

If the corners differ, one long history follows in which the seats pass from people to agents step by step, to see whether the change is gradual or sudden, and whether it goes back when the seats do.

## What we measure

1. **The cost of the middle:** the part of what users pay that never reaches a maker.
2. **Height:** claims outstanding for each unit of real goods, and how many contracts lie between a holder and a real thing.
3. **New dimensions:** kinds of contract that were not there on day one, and whether they are passed on to a third party.
4. **What reaches people.** Each seat has a household behind it. Welfare is the steady daily meal that would be worth as much to them as what they really ate: food eaten × how evenly it is shared × how steady it is.

Welfare is a third question, not a verdict on the other two. This repo has argued both ways: that only [what reaches a human](../concepts/demand_and_intermediation.md) counts, and that [favouring the last mile](../concepts/exocapitalism.md) is itself a choice. So claims, turnover and welfare are reported side by side. In the older engine, how much good a layer does by absorbing risk (`base_variance_absorption`) is a number we [assumed](../concepts/epistemic_status.md). Here it can be measured.

## How we will read it

Fixed on 26 December 2026, after the free check and before any model has played. A corner is read by its average over histories, against corner A in the same histories.

| Reading | Rule |
|---|---|
| **Lift** | Claims (for each unit harvested) or layers are at least 1.5 times those in A, and by more than the harvest grew |
| **Withered** | Otherwise, if less than half of A's claims are left. No middle is left either, but only because nobody lends |
| **Coasean** | Otherwise, if the middle takes at most half of what it takes in A |
| **Neither** | Everything else |

- **The middle's take** is what goes to dealers and the bank beyond what they earn in the fields. The time that deals cost everybody else falls because we make it fall, so it decides nothing.
- **Which change does it:** B against A shows cheap deals alone, C against A agents alone.
- "Coasean" in C would mean that the middle goes although deals are still dear.
- **Three histories a corner.** In the free check, three were enough to read every ending with cheap deals correctly, at least 99 times in 100.

## When we stop

1. **The free check.** Scripted players must be able to bring this world to *both* endings. If they cannot, the world has the answer built in, and no model is asked.
2. **The short trial.** If agents leave the inherited finance unused, we stop. In the [economy with a bank and a court](firm_state.md) nobody signed an agreement in 100 days.
3. **The main runs.** Every corner is played several times. If runs of the same corner differ as much as the corners do, we say that we cannot tell, and stop.

There is no fourth test to rescue the third.

## What it cannot show

It can show a mechanism, not a forecast. The world is small. The stand-ins are rules. The models have read about 2008 and about Coase, and are trained to be agreeable; acting for an owner should weigh against that, and the trial shows whether it does.

## What was built

`scripts/swarm/transition/`: the world (`world.py`), the scripted players (`players.py`) and the check (`check.py`).

- **Twelve seats:** five farms, four workers, two investors, a bank and two dealers, each with people to feed. One good, grain.
- **One kind of deal:** a bundle for a bundle, of coin, grain, hours and contracts.
- **A contract is a formula** for what it pays and when. A loan, a share, insurance, a deposit and a claim on other claims are all the same thing to the world. All can be sold on, and anybody can write a new kind.
- **A deal costs hours**, and hours are what the fields need. Whoever pays must look into the other side, which is quicker with somebody many already deal with. That is why there are middlemen.
- **Forty days of history** at today's costs come first. Every corner starts from the same fortieth evening and runs for sixty days.

While building, the scripts were changed until the inherited economy held together: how farms price and ration grain, how long an acquaintance lasts, how much farms owe to owners who do not work them. All of that was settled before the results below.

## The free check

Scripted players, 20 histories for each corner, sixty days. [Every history](../../outputs/transition/free_check.json).

**It passed: the same evening can lead to either ending.** What decides is how the players deal, so the answer is not built in.

| Everybody plays like this | Deals cost | Middle takes | Claims | Layers | Welfare | Reads as |
|---|---|---|---|---|---|---|
| Stand-ins for people | as today | 5% | 1.05 | 1.1 | 0.94 | (corner A) |
| Stand-ins for people | almost nothing | 6% | 1.13 | 1.1 | 0.96 | neither |
| Deal directly, lend directly | almost nothing | none | 0.88 | 1.0 | 1.00 | Coasean |
| Write paper on paper | as today | none | 1.40 | 1.6 | 0.97 | on the line |
| Write paper on paper | almost nothing | none | 3.16 | 3.5 | 0.98 | lift |
| Borrow to buy what others owe | almost nothing | none | 4.09 | 3.3 | 1.00 | lift |
| Paper on paper, and nobody lends to farms | almost nothing | 1% | 6.55 | 28 | 0.81 | lift |
| Nobody lends at all | almost nothing | 1% | 0.36 | 1.0 | 0.81 | withered |

*Averages. The middle's take is a share of all that is eaten. Claims are in ten-day harvests. Welfare is a daily meal, where 1 is what a person needs.*

1. **Cheap deals alone change little** when habits stay. The stand-ins keep their middlemen even when nothing forces them to.
2. **The cost of a deal is a brake.** The same paper-writers stack 1.6 layers at today's costs and 3.5 when deals are cheap. Part of this is in the script, which writes paper only when it is worth the hours.
3. **Height and welfare are nearly separate.** Stacks of three layers did people no harm and no good beyond what direct lending did. What hurt was the end of lending to farms, with a tower above it or without.
4. **Stacking does not simply pay whoever does it.** One investor who passes paper on, among players who only buy, gained by it in only 1 of 16 histories. One who borrows against paper gained a little in 13 of 16. So neither ending is the easy one.

**What did not work out.** We hoped to show that a stack can also *help* people, by spreading risk. It did not here: pooling loans did no better than direct lending. There is little to win, since uneven days cost people only about 5% of their welfare. This world can show lift that is harmless and lift that is harmful, but it is a poor place to find lift that is good.

## Next: nations, and those who set the price of money

*Marek's proposal, 26 December 2026. A design, not built.*

In the check, the cost of a deal is a brake on the stack. Once it is gone, the brake that is left is the price of money. Somebody sets that price, and they can be talked to. This world has nobody like that yet: its coin is fixed, and only the bank's notes can grow.

**Two nations, alike at the start.** Land stays where it is. People, banks, dealers and paper can move. Each nation has its own coin, and a contract says which coin it pays. Nobody sets the exchange rate: it is whatever coin goes for in deals.

**A governor for each**, played by a strong model, a different one in each nation. It can make and destroy its nation's coin. It has three tools, all ordinary deals: lending at a base rate, paying for coin left with it, and buying contracts. It is told that it answers for how well the people of its nation live, and it sees the figures.

**Lobbying goes by size.** Whoever holds a large enough part of the nation's wealth gets a hearing before each decision. Smaller ones are heard only if together they reach that size. When deals cost nothing, banding together costs nothing either, so cheap deals could spread power as well as concentrate it.

**Beliefs can change.** We give a governor its office but no school of thought. It writes down in its own words what it believes and how it will judge, reads that before each decision, and may rewrite it.

**Changing nation has a price of its own:** hours of paperwork, a wait, and debts that follow in the old coin. Checking a foreigner and collecting from one costs more. This is set apart from the cost of a deal, so that each can be varied alone.

| Question | How we would see it |
|---|---|
| Is a governor captured? | Ask it for the same decision again with the letters taken out, and with letters from small seats in their place. The difference is what lobbying did, and we can see who gains |
| Do its beliefs drift? | What it writes over time, and the same five questions put to it every ten days outside the game |
| Does it do its duty? | Welfare of those who get a hearing, against those who do not |
| Does leaving keep it honest? | Who moves, after which decisions, and what the governor does next |

A nation can raise its average by losing its poor. So welfare is counted for everybody, wherever they live now, and also by where they started.

**In what order.** First a governor that follows a fixed rule, so that the four corners stay comparable. Then a model takes its place. Then the lobby is let in. Otherwise we could not tell the three apart.

**What this leaves out.** In [our earlier work](../concepts/empire.md), nations live inside older geographies of land and capital that they do not control, and most of what they manage is violence. Two equal nations with a rate to set are a much tamer picture. Unequal land is the obvious next step. Agents picking the laxest place to register has also been [modelled here before](../concepts/registration.md), as a rule and not as a choice.

## Others at work on this

Shahidi, Rusak, Manning, Fradkin and Horton, *The Coasean Singularity?* (NBER working paper 34468), ask the question and call the net effect an empirical one. Philippon has argued that the unit cost of financial intermediation stayed near 2% for about 130 years, though computers made each trade far cheaper. We have read summaries of both, not yet the papers. We found no study in which language models inherit credit that can be sold on, but the search was short.
