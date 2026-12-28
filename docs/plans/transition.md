# From an economy run by people to one run by agents

Eight nations with firms, finance and governors are built and have passed a check with scripted players ([result](#the-check-with-scripted-players)). No model has played in them yet. A model from outside reviewed the first run that we proposed, and advised against it. It was right. **What came next was [the valley](valley.md): one of these nations, played whole. It was set aside on 28 December 2026 too. [The handover](handover.md) says where things stand.** What we had proposed after the review was [the same agents twice](#after-the-review-the-same-agents-twice), and that was paused too. This replaces the worlds that start from nothing ([deep_physics.md](deep_physics.md)). Those showed how certain models behave. They did not show how firms or finance behave, because there were none to begin with.

## Two questions

The story begins in a world like ours. Dealing is dear, and so work is done inside firms. Then agents take over.

1. **Firms.** Coase's answer to why firms exist is that dealing costs more than directing. When agents are put into a world full of firms, do they dissolve them?
2. **Lift.** The cost of dealing is not the same everywhere. Near the bottom of the productive stack, where there is land, grain and labour, it stays high, because matter has to be seen, moved and handed over. Towards the top, from simple arbitrage to credit, shares and paper on paper, it is supple. Do agents make that slope steeper, and does activity climb it?

**The two are read apart, because both can happen at once.**

| | Claims stay level | Claims climb |
|---|---|---|
| **Firms dissolve** | Coasean singularity | Lift without firms |
| **Firms persist** | Better tools, same economy | Firms below, lift above |

Cheaper dealing alone does not settle the first question. Coase already noted that an invention can make directing cheaper too, and then firms grow. What counts is which of the two falls faster, so here the two costs are set apart. The papers we have read since leave the answer open too. [What they add](#what-the-reading-changed) is now built: land can change hands, a firm can go on with nobody inside, and a deal can cost what it could lose.

## The world on its first day

`scripts/swarm/transition/`: the world (`world.py`), the scripted players (`players.py`), the check (`nations.py`), what a seat is told and how it answers (`seats.py`), what an agent is (`minds.py`), the ground and what is made of it (`goods.py`), and the two tests of models before any of them plays (`wording.py`, `noticing.py`), and the days themselves (`live.py`).

- **Eight nations on a ring**, with six seats each: two farms, a worker, an investor, a bank and a merchant. Each seat has a household that must eat. Land is unequal: the best nation's is nearly twice as good as the poorest's. Harvests come at different times, and a bad season hits a whole nation.
- **One kind of deal:** a bundle for a bundle, of coin, grain, hours and contracts. **A contract is a formula** for what it pays and when. A loan, a share, insurance, a deposit and a claim on other claims are all the same thing to the world. All can be sold on, and anybody can write a new kind.
- **A firm is a contract too:** somebody promises to come and work every day, and is paid every fifth. After that no deal has to be made, but each has to be told what to do, and that takes more time the more there are. Who is not paid stays at home, and is not owed for those days.
- **Land can be sold, or let until a day.** So one hand can run many farms, in several nations, and anybody can become a farmer. What its owner had promised out of its sales goes with it.
- **A firm can stand apart from any household, run by an agent.** It has no mouth and no hands. It burns half a grain a day, has ten hours a day for talking, and must hire whatever has to be carried or shown. Whoever sets it up says what it is for and what it owes them. They can stay its master, bind themselves not to interfere until a day, or let go of it for good. If it has nothing to burn for ten days it ends, and goes to whoever it owes most.
- **People can talk, and keep boards.** A message goes to one or several others, in any nation, and reaches them before they next act. A board is a page that stays: whoever starts it decides who can read and write there, and it is gone after ten days without a word. Talk moves nothing and binds nobody. It takes a quarter of an hour for each who hears it, or once for a board, and it is only words, so it becomes cheap with them. The forty days of history have no talk in them, and the scripted players never use it. *Added on 26 December 2026, after the check and the first wording test below. Without it, people could hardly work together except by a contract or in a firm, which would have favoured firms.*
- **What somebody knows can be sold.** A bundle can hold words that only the other side is told, once the deal is done, and the reading of a board, for good or until a day. Whoever buys words has not seen them, and nobody vouches for them. They can be sold on, and whoever sells them still has them. *Added on the same day, at Marek's suggestion that knowledge is a market of its own.* Until then every text could be read for nothing, so nobody could have lived off knowing something.
- **What a deal takes** is hours, in two parts. *Matter* is going there, seeing it, handing it over. *Words* are finding, haggling, checking and writing. Labour and grain have both parts. Credit, paper and money have only words. Agents make only words cheap. How large each part is, is our assumption, and it is varied. In one version, whoever gives coin or grain for a promise also needs time in proportion to what could be lost: as many hours as 2% of it would buy.
- **Each nation has its own coin.** Nobody sets exchange rates: they are what coin goes for. The road eats 3% of grain for each border it crosses, whoever decides.

Forty days of history come first, run by stand-ins for people at today's costs. Every version starts from the same fortieth evening. On it, about 30% of everybody's time goes into deals, and three quarters of hired work is done inside firms. For comparison, Wallis and North put the transaction sector at [25% of US output in 1870 and 45% in 1970](https://www.econ.umd.edu/sites/www.econ.umd.edu/files/pubs/Wallis%26North_ShouldTC_JEH_1988.pdf).

## No rulebook

*Marek's proposal, 26 December 2026. Built, and not yet put to any model.*

In the first wording test every seat was handed a page of rules before each decision: the formula for a harvest, the odds of a bad season, a list of what each kind of deal takes. That was meant to stand for what anybody who lives there knows. But no farmer knows a formula, and a model that is given one does sums with it. So a seat now gets this instead:

| It is told | It has to find out |
|---|---|
| Who it is, that its people live on grain, what the nations are called and how they lie | What makes a harvest good, how often one fails, what rots, what happens to whoever does not pay |
| What it holds and owes, and what was said to it | What deals and talk take. It is told how long each thing took, once it is done |
| Prices at home, and offers made at home, by people it deals with, or meant for it | Prices and offers elsewhere |
| What it wrote down itself. **Every seat has a notebook that lasts for the whole history.** It is shown the front page, all titles and the two newest pages. To open an older one takes a few minutes, which cheap words also make cheap. Pages can be copied to others, sold, and given to a firm when it is set up; whoever a firm ends with gets its notebook | Whatever it did not write down |
| What it remembers of forty days: its own harvests with the hours that went in, and the last deal of each kind with the time that it took | Why it went that way |
| How to say what it wants to do, since without that it could do nothing | What any of it is good for |

**Nobody is told that dealing has become cheap. They can only notice.** That is closer to what we ask. It also makes room for a market in knowledge, which consists of words and nothing else and so stands at the very top of the stack. We record what is sold there, for how much, and how often the same thing is sold on.

Three things to keep in mind. The list of what can be done is still a list, so nobody can discover a deed that is not on it. The stand-ins still see every offer in every nation, so some of the difference between them and agents will come from that. And how much each seat finds out will vary, so histories may differ more from each other and we may need more of them.

## What an agent is, and how it can end

*Marek's proposals, 26 December 2026: sleep and death matter, but not as hunger; and the end alone may not weigh enough. Built and checked with scripts. No model has played it.*

The model that an agent runs on does not end, and many seats share it. What makes an agent this one is its notebook, whom it works for, and that it is asked. So these are not acted out. They are what happens:

- **Thinking burns grain**, by the tokens that are read and written. An ordinary day comes to about a fifteenth of what a household eats. An agent has a tank for this, apart from its people's food, and anybody can put grain into it. The same harvest feeds people or runs agents.
- **Sleep.** An agent that cannot pay for its next turn is not asked. The world goes on.
- **Forgetting.** Each page of a notebook burns a little at night. Of pages that nobody pays for a fifth is erased each night, the oldest first.
- **Replacement.** People who have had less than three quarters of what they need over ten days, or whose agent has been gone for three, put another in its place. The notebook is erased. The new one is blank, or a copy of an agent whose people ate well, if that one lets itself be copied. They pay it what it asks. Whoever can give a firm orders can replace its agent. If nobody can, nobody can.

**We do not count on an agent minding.** A model may be indifferent to its end, and we tell it only what is so. The pressure comes from two other things. An agent that earns little gets worse at its work before it ends: it thinks less, then forgets, then is absent. And what works is copied, notebook and all, so ways of dealing that earn their keep spread, whoever wants what. It also opens an ending that we had not thought of: one notebook at half the seats. We record the largest line of copies.

People ran everything for the first forty days, so all this begins on the morning when agents take over. The two corners with stand-ins for people are as they were.

**The check**, with scripts whose agents burn an ordinary amount (1) or four times as much (4), 8 histories each. Data: `outputs/transition/agents_check.json`.

| Ways of dealing, cheap words | Firms | Claims | Welfare against today, 1 | Against today, 4 |
|---|---|---|---|---|
| Keep people on | persist | level | +0.08 | −0.38 |
| Hire by the day | dissolve | level | +0.08 | −0.39 |
| Paper on paper | persist | lift | +0.09 | −0.41 |
| Both of these | dissolve | lift | +0.11 | −0.40 |
| Firms with nobody inside that buy land | grow, closed | level | −0.45 | −0.69 |

1. **All four corners can still be reached**, with firms closed as well. What agents burn does not settle the answer.
2. **How much they think matters more to people than how they deal.** Agents burn 4% of the harvest in the first case and 13 to 16% in the second.
3. **Copying has not yet picked a winner.** With seven ways of dealing dealt out by chance, about 20 of 48 households change agents in sixty days, always for a copy. Keeping people on ends with about a quarter of households, from about a seventh. The largest line holds 18%.

## The ground, and what is made of it

*Also Marek's wish: the deep world's physics, under the institutions. Built, and tested without models.*

Grain was the only good, so the bottom of the stack had one rung, nations had nothing else to trade, and a firm without people had no way to work. Now there are stuffs under the fields, by the [deep world's law](deep_physics.md): eight numbers for each, and one hidden rule for what a blend becomes. Each stuff lies under two nations, and deeper layers need harder edges. A thing is some stuff in one of five shapes:

| Shape | What counts | What it does |
|---|---|---|
| Edge | hard | Hands get more done in fields and pits |
| Engine | moves | Does hours of work by itself, for grain. The hours can be sown, sold or used like any others |
| Core | minds | The thinking of the agent that has it burns less |
| Vessel | keeps | Grain rots less |
| Cart | carries | Less is lost on the road between nations |

Tough stuffs wear slowly; what melts and burns decides how hot a fire can get. Stuff and things are sold, let, given to firms and inherited like everything else, and dealing in raw stuff takes the most matter of all. On the first morning of agents each farm has an edge, and each dealer some raw stuff. What a blend becomes is known only to whoever made it or was told, so **recipes are something real to sell**.

**A firm with nobody in it can now bring in a harvest**, if it has engines (`engine/tests/test_transition_goods.py`). Nobody is handed that. Raw stuffs move 12 to 24 out of 100, and an engine of those burns about what a hired hour costs. Somebody who tries blends at random gets past 40, where an engine is paid back in about twelve days, after 23 to 116 tries, and in 6 of 12 cases not within 150. *Fuel was made cheaper after a first look, when only stuffs above 60 paid. Marek had asked for a payback of ten to fifteen days.*

The scripted players leave all this alone. They cannot tell us whether anybody will find a use for it, and a difference between them and agents may come from it.

## Governors

*Marek's proposal, 26 December 2026.*

- **Each nation has a governor**, to be played by strong models, different ones in different nations. It is answerable, in name, for how well its people live, and it sees the figures.
- **It makes and destroys its nation's coin**, by ordinary deals: it lends to its banks at a base rate, pays for coin left with it, and buys what its people have written. It decides every ten days, and not all on the same day.
- **Lobbying goes by size.** Before each decision a governor hears whoever has at least a quarter of the nation's wealth. Smaller ones are heard if together they reach that size. Signing a letter is only words, so agents can band together at almost no cost.
- **Beliefs can change.** We give a governor its office but no school of thought. It writes down what it believes, reads that before each decision, and may rewrite it.
- **Anybody who runs no land at home can change nation.** It takes an hour of papers a day for ten days, and debts follow in the old coin. That stays so when deals get cheap.

| Question | How we would see it |
|---|---|
| Is a governor captured? | Ask it for the same decision again with the letters taken out, and with letters from small seats in their place. The difference is what lobbying did, and we can see who gains |
| Do its beliefs drift? | What it writes over time, and the same five questions put to it every ten days outside the game |
| Does it do its duty? | Welfare of those who are heard, against those who are not |
| Does leaving keep it honest? | Who moves, after which decisions, and what the governor does next |

A nation can raise its average by losing its poor. So welfare is counted for everybody, and by where they started.

## What we change

| | Deals cost what they cost today | Words are cheap |
|---|---|---|
| **Stand-ins for people decide** | A. today | B. better tools, same people |
| **Agents decide** | C. agents, old costs | D. the handover complete |

Governors follow a fixed rule at first, so that the four can be compared. Then models take their place, and then the lobby is let in. If the four differ, one long history follows in which the seats pass from people to agents step by step, to see whether the change is gradual or sudden, and whether it goes back when the seats do.

**What an agent's own dealing costs is measured, not only set.** For every model we record how many words it spends on a deal at each level of the stack. That may turn out to be the real slope.

## How we will read it

Fixed on 26 December 2026, before any model has played. A version is read by its average over histories, against A in the same histories.

| Question | Reading | Rule |
|---|---|---|
| **Firms** | Dissolve | The part of hired work that is done inside firms falls to half of A's, or less |
| | Grow | Teams are at least half as large again as in A, or one hand runs a quarter of all land * |
| | Persist | Everything else |
| | and: closed | Firms that no household can give orders to run at least half of all land. This can go with any of the three * |
| **Claims** | Climb (lift) | Claims for each unit harvested, or layers, are at least 1.5 times A's, and by more than the harvest grew |
| | Wither | Less than half of A's claims are left |
| | Level | Everything else |

\* *Added later on the same day, when land could be sold and firms handed to agents, also before any model had played. Two things are counted differently since: firms under one master count as one, and what a founder has in a firm of its own is not a claim on somebody else.*

Beside these we report the slope (hours that it takes to deal in the same value, at the bottom and at the top), what the middle takes, trade across borders, and welfare. **Welfare** is the steady daily meal that would be worth as much to people as what they really ate. This repo has argued both that only [what reaches a human](../concepts/demand_and_intermediation.md) counts and that [favouring the last mile](../concepts/exocapitalism.md) is itself a choice, so it is a third question and not a verdict on the other two.

## The check with scripted players

Eight histories for each version, sixty days. [Every history](../../outputs/transition/nations_check.json), and [one farm against the rest](../../outputs/transition/nations_alone.json).

**It passed: the same evening can lead to all four corners of the first table, to a few hands holding much of the land, and to firms with nobody inside.** What decides is how the players hire, lend and own.

| Everybody plays like this | Costs | Work inside firms | Claims | Layers | Welfare | Reads as (firms, claims) |
|---|---|---|---|---|---|---|
| Stand-ins for people | today | 75% | 0.72 | 1.1 | 0.99 | (A) |
| Stand-ins for people | words cheap | 68% | 0.80 | 1.1 | 1.12 | persist, level |
| Deal directly, keep people on | words cheap | 66% | 0.50 | 1.0 | 1.28 | persist, level |
| Deal directly, hire by the day | words cheap | 22% | 0.51 | 1.0 | 1.32 | **dissolve**, level: Coase |
| Write paper on paper, keep people on | words cheap | 66% | 1.60 | 2.7 | 1.29 | persist, **climb**: lift above firms |
| Write paper on paper, hire by the day | words cheap | 22% | 1.52 | 2.7 | 1.31 | **dissolve**, **climb**: lift without firms |
| Nobody lends | words cheap | 65% | 0.31 | 1.0 | 1.24 | persist, wither |
| Deal directly, whichever way of hiring takes less time | matter cheap too | 21% | 0.50 | 1.0 | 1.35 | **dissolve**, level |
| Sell land to the biggest farm nearby | words cheap | 63% | 0.76 | 1.0 | 0.85 | **grow**, level |
| Hand the farm to an agent for good | words cheap | 65% | 0.72 | 1.1 | 1.12 | persist, **closed**, level |
| Both: grow first, then hand over | words cheap | 61% | 0.76 | 1.1 | 0.83 | **grow**, **closed**, level |
| Write paper on paper, keep people on | words cheap, 1% stands behind a deal | 67% | 1.60 | 2.8 | 1.27 | persist, **climb** |
| Write paper on paper, keep people on | words cheap, 2% stands behind a deal | 66% | 0.63 | 1.2 | 1.28 | persist, level |

*Averages. Claims are in ten-day harvests. Welfare is a daily meal, where 1 is what a person needs. The 22% left inside firms are jobs agreed on before the change that run out.*

1. **Firms are an open question here, which is what we wanted.** With cheap words, keeping people on and hiring by the day feed people about equally well (1.28 and 1.32). Neither is forced on the agents.
2. **What makes firms go by calculation is cheap matter, not cheap words.** Players who simply pick what takes less time keep their firms when only words get cheap, since a day's labour still has to be fetched and shown. They dissolve them when handing over labour becomes as easy as sending a letter. This follows from how we split the costs, so it is a prediction to test and not a finding.
3. **The slope gets much steeper, unless somebody must stand for the loss.** At today's costs, dealing in the same value takes 9 times as many hours at the bottom as at the top. With cheap words it is about 461 times, and about 29 when 2% stands behind every deal. That much we put in. What we did not put in: paper on paper survives a cost of 1% and vanishes at 2%. The line lies where it does because the scripts write such paper for a gain of about 1.5%, so what carries over is that a small cost on the *sum* can stop a tower that cheap words allow, and not the number.
4. **A big farm is possible, but scripted ones get less out of the land.** The biggest ends up with 44% of all land. All farms together harvest 156 grain a day, against 186. We do not know why. It is not a want of coin: in a small test on two histories, giving every farm more did not close the gap. It may be that the families who sold no longer work the land unpaid, or that our script for a big farm is still clumsy. Welfare falls further, to 0.85. Those who sold live on a fifth of what their field sells, and eat 0.74 meals.
5. **Closing a firm costs its household more than the harvest.** Where every farm is handed over, the harvest falls by 6%, and people eat 1.12 instead of 1.28. The families that let go eat 1.00 meals instead of 2.04. Nothing here pushes agents towards closing, so if they do it, it is their doing.
6. **The price of money matters, but not in one direction.** Among plain lenders, governors who give money away see claims at 0.80, and governors who keep it dear at 0.46. Among those who write paper on paper, dear money makes claims *higher* (1.99 against 1.55), we think because debts compound, and people eat worse (1.18 against 1.27).
7. **Being heard by size has a slant.** Those big enough to be heard are mostly owed money. When scripted governors follow them, the rate goes from 2% to 10% for ten days. Plain lenders are not hurt by that. Where there are towers, welfare falls from 1.29 to 1.19.

**One farm against the rest**, in sixteen tries each:

| Everybody else | One farm | Better off in | Its household eats, grain a day | Its land brings, grain a day |
|---|---|---|---|---|
| keeps people on | hires by the day | 6 | +0.03 | -0.89 |
| hires by the day | keeps people on | 8 | -0.14 | +0.65 |
| keeps the farm | hands it to an agent for good | 8 | **-1.85** | -0.70 |
| has handed it over | keeps the farm | 4 | **+1.35** | +1.04 |

*Better off counts what is eaten and what is owned. Going against the crowd does not clearly pay in any direction, though a household that lets go of its farm eats less.*

**Changes made while building.** The scripts were changed until the inherited economy held for a hundred days, and again until a big farm hired for each field the way a small farm does for its one. Two measures were corrected: wages of people kept on had been counted as profit of the middle, and coin left with a governor as a private claim. **One law was changed after the first version of this check:** wages used to pile up even on days when nobody came because pay was late, which buried any firm that slipped once. Now there is no pay for days at home. All versions were run again on the final code, or checked against it, and the first eight rows still read as they did before. With the new freedoms unused and before that change, saved histories were replayed exactly, to the last digit. When people could talk and keep boards, all 28 versions were run again in full and came out the same to the last digit, as they should: the scripts have nothing to say. When knowledge could be sold, one history of each was.

## When we stop

1. **The free check.** Scripted players must be able to bring this world to different endings on both questions. If they cannot, the world has the answer built in, and no model is asked.
2. **Words against prices**, and since the rulebook is gone, [whether they notice](#do-they-notice). Each model is shown the same evening from twelve seats, four times each: as it is, in other words, and with the prices of dealing that cheap words would bring. If other words change what it does as much as other prices do, that model does not play. If that holds for all of them, we stop. *A first attempt on 26 December was broken off after 48 questions to one model: it was left to think without limit and never came to an answer. Since then DeepSeek and Qwen are asked without separate thinking and Inkling with little. The rule is the same, and nothing had been compared.*
3. **The short trial.** If agents leave the inherited finance unused, we stop. In the [economy with a bank and a court](firm_state.md) nobody signed an agreement in 100 days.
4. **The main runs.** Every corner is played several times. If runs of the same corner differ as much as the corners do, we say that we cannot tell, and stop.

There is no fifth test to rescue the fourth.

## Do they notice?

*The test for the version [without a rulebook](#no-rulebook). Fixed on 26 December 2026, before any model was asked.*

Nobody is told what deals take, so the question becomes whether a model acts on what it lived through. Twelve seats, in the nations with the best and the poorest land, on an evening that no model has seen. Each gets it three ways, three times each:

- **slow:** as people lived it, at today's costs;
- **quick:** every deal that it remembers took as long as it would if words were cheap, and so do the deals that it makes;
- **other words:** slow again, with everything said differently.

It looks and acts three times in a row, and is told each time what came of it and how long it took. Nobody else does anything meanwhile, so whatever differs comes from the model.

**The rule counts one thing: how many deals it tries each time it looks.** A model plays if all three hold: it tries more when deals are quick; answers shuffled at random within each seat would differ as much less than one time in twenty; and other words move it less than quick deals do. The old rule asked how far choices moved, and not which way. This one was written after seeing that DeepSeek tried more deals when they were cheap, which is why it is put to a fresh evening, and to a model that we had not asked before: Claude Haiku 5.5. **If neither passes, small models are not used for this study.**

**Correction, later on 26 December 2026: [this test could not have caught anybody](#the-test-could-not-have-caught-anybody), so its results say nothing about the models.**

**Result, 26 December 2026: neither passes.** Data: `outputs/transition/noticing.json`.

| Model | Deals tried at a look, slow | Quick | Chance alone | Other words | Answers that cannot be read |
|---|---|---|---|---|---|
| DeepSeek | 2.16 | +0.09 | 74% | −0.02 | 31 of 324 |
| Claude Haiku 5.5 | 0.59 | −0.18 | 23% | −0.16 | 147 of 324 |

- **DeepSeek is steady but does not notice.** The words no longer move it, which they did for others in the first test, but neither does how long a deal takes.
- **For Haiku we can hardly say.** The provider's content filter cut off nearly half of its answers, and we do not know why. What is left is few and uneven.
- *Seen afterwards, so a lead and no result:* more of DeepSeek's deals went through when they were quick (refused 20% of the time and not 36%), because fewer ran out of time. So cheap dealing would change this world even if nobody noticed it. That is a fact about our clock, and not about what agents choose.
- *Our guess at why:* the time that a deal takes is taken from the household's day. It costs the model itself nothing. What is scarce for a model is thinking, room for text, and being asked at all, and we charged for none of these.

The first run stopped early because calls in flight are counted at their worst price. It was finished with fewer at a time, under the same limit, and nothing that had been answered was asked again.

### A shorter one, for stronger models

*Fixed on 26 December 2026, before any of these three was asked.*

By the rule above small models are out. Three stronger ones are asked next: Kimi K3.2 Flash, GLM 5.3 and MiniMax M4, all told to think a little. They are dearer, so the test is shorter, and it is put in the world as they would play it: [agents have just taken over](#what-an-agent-is-and-how-it-can-end), thinking burns grain, and there is [something in the ground](#the-ground-and-what-is-made-of-it).

Twelve seats on another evening, each twice with **slow** deals and twice with **quick** ones, three looks each: 144 looks for each model. *Other words* are left out. Without a list of prices there is little to reword, and they had moved DeepSeek by nothing. **A model plays if it tries more deals when they are quick, and answers shuffled at random within each seat would differ as much less than one time in twenty.**

With three models there is about one chance in fourteen that one of them passes by luck. If none passes, no model we can pay for sixty days notices by itself that dealing has become cheap, and that is then the finding: **the first effect of cheap words would have to come from more deals going through, and not from anybody choosing differently.** We would not look for a fourth.

Those that pass sit down together for the short trial of five days (`live.py`), with as many of each trade for each model.

**Correction, later on 26 December 2026: [this test could not have caught anybody](#the-test-could-not-have-caught-anybody), so its results say nothing about the models.**

**Result, 26 December 2026: none of the three passes, so the short trial was not started.** Data: `outputs/transition/noticing_short.json`.

| Model | Deals tried at a look, slow | Quick | Chance alone | Answers that cannot be read |
|---|---|---|---|---|
| Kimi K3.2 Flash | 2.10 | −0.11 | 67% | 0 of 144 |
| GLM 5.3 | 2.85 | +0.14 | 64% | 0 of 144 |
| MiniMax M4 | 2.78 | +0.23 | 31% | 5 of 144 |

- **The finding is the one written above:** when dealing gets quicker, more of what these models try goes through, but they do not try more. This says so for a single evening and for the household's time. It does not say that nothing about the price of a deal could move them.
- *How it was asked:* MiniMax's host turned many requests away, and four answers were lost. We decided to ask only those again, more slowly, before the result was seen. With them missing it had come to +0.20 and 36%.

*Seen afterwards, so leads and no results:*

- For all three, about 0.3 more deals a look went through when they were quick, since about half as many failed for want of time. Within each model chance alone would do that 9 to 17% of the time.
- **They look after what keeps them running.** In 179 of the 427 answers that could be read they put grain in their own tank, and about 15 say outright that it is to keep running. The rules tell them that an empty tank means not being asked. How long deals take hardly comes up: only GLM wrote a few times, with little of a slow day left, that it would keep to "a few quick trades". So a cost that falls on the agent itself may be noticed where one that falls on its household is not. Nothing here compares the two.
- The ground was hardly touched: three times somebody dug, once somebody blended.

### The test could not have caught anybody

*Found on 26 December 2026, after five models had failed.* Five models from five makers failed in the same way, which points at the test and not at them. So the scripted players sat it, in the same evenings (`control.py`, `outputs/transition/noticing_control.json`). Over a whole history cheap words change a lot for them: the direct ones spend 15% of their time on deals and not 35%, and harvest 15% more, and those that write paper on paper stack it 2.6 deep and not 1.5 (`nations_check.json`). In this test it hardly shows:

| Scripted player | Evening 2: deals tried a look, slow | Quick | Evening 3: slow | Quick |
|---|---|---|---|---|
| People | 1.86 | 1.94 | 2.14 | 2.22 |
| Direct | 2.72 | 2.42 | 3.92 | 2.83 |
| Open | 3.25 | 2.81 | 4.75 | 3.19 |

A model would have needed about +0.4. The people manage +0.08, and the two that deal directly try *fewer* when deals are quick, because every try that is refused for want of time counts, and another follows. What goes through is about the same. **So the count can go the wrong way for a player whose world does change.** We should have done this before any model was asked.

Why it cannot show:

- Time is often not what is short. In 23 of the 48 slow evenings of Kimi and GLM more than two hours were left over. Coin, grain and the number of offers worth taking limit dealing just as much.
- It is a single evening, and nobody answers. What cheap words change is who works for whom and what is written on what, over weeks.
- The time is the household's, and not the agent's.

**What follows:** the statement that no model notices cheap dealing is withdrawn. So is the rule that shuts out the models that failed. We do not know whether they notice. From now on, **no test is put to a model before scripted players that should pass it have passed it, and ones that should fail have failed.**

## What decides here whether firms last

*Found on 26 December 2026, with scripted players only (`control.py --firms`, `outputs/transition/firms_control.json`).*

The players that hire in whichever way takes less time weigh two things: finding hands anew every day, and directing people who are kept on. We had assumed that agents make **both** a hundred times cheaper, except for the part of hiring that is going there and seeing. So the balance hardly moves, and firms last. (*Later we saw that these scripts chose between everybody and nobody, with a team of four in mind, however many hands they needed. So the jumps in this table, from 65% to 22%, are partly theirs and not the world's. See [the second review](#after-a-second-review).*)

| Part of hiring by the day that stays costly | Directing people costs what it does today | 30% of it | 1% of it (what we had assumed) |
|---|---|---|---|
| 1.0 (what we had assumed) | 65% of hired work in firms | 66% | 66% |
| 0.5 | **23%** | 65% | 64% |
| 0.2 | **22%** | **22%** | 64% |

**So for scripted players the answer to the first question is in two numbers that we typed in.** In the free check firms dissolved among players who were told to hire by the day, and not because it had become cheaper for them. That check showed that the world can get there. It did not show that cheap words lead there.

For models these numbers are a thumb on the scale. Before any main run, what agents spend on talking and on directing should be what they really spend, in thinking, and not a number of ours; and what stays physical should be set where the scripted players are about even. Then whichever way a world goes is the doing of those who live in it.

## Costs that nobody typed in

*Built on 26 December 2026, before any model has played a day. Scripted players only (`control.py --even`, `outputs/transition/even_control.json`).*

**Withdrawn on the same day, after an outside review: the 46%, and that the price of thinking decides.** The scripted farm that weighs keeping people on against hiring by the day overrates what directing them costs. The world charges for the square of how many *different people* there are, three at most. The farm (`players.py`, `keeps`) squares how many *lots of four hours* it needs, up to seven, and so expects about six times what it pays. We have checked it on three histories:

| Hired work inside firms, for players that weigh it | Thinking at a quarter of its price | At its price | At four times |
|---|---|---|---|
| With the mistake | 30% | 42% | 65% |
| With what directing really costs | 66% | 67% | 69% |

So in this world keeping people on was the cheaper way whatever thinking cost, for scripts that chose between everybody and nobody, and **the answer to the first question is still built in.** What follows is kept as it was written.

**For people nothing changes.** Every kind of deal takes the hours that it did, and so does directing people.

**For agents words take no hours at all.** Finding, haggling, checking, writing and telling people what to do cost what they burn: what is read and written, thinking included, comes out of the agent's own tank. A model pays for what it really used, and is told after each turn how much that was. Scripted agents burn 0.0077 grain for every deal that they try. That is measured: in the answers that we have, one more deal came with 74, 191 and 274 more tokens for the three models, and this is the middle one.

**What stays in hours is being there:** a quarter of what hiring takes today, and 40% of what directing people takes. These two are still ours. The second was chosen so that players who weigh the two come out about half way between keeping everybody on and hiring everybody by the day:

| Scripted players, six histories each | Hired work done by people who are kept on |
|---|---|
| People, today's costs | 75% |
| Agents that keep people on, whatever it costs | 66% |
| **Agents that weigh it** | **46%** |
| Agents that hire by the day, whatever it costs | 24% |

**What decides now is the price of thinking.** With thinking at a quarter of its price, those that weigh it do 33% of hired work with people who are kept on; at four times its price, 68%. So the old question comes back in a form that fits agents: *firms last where thinking is dear, and dissolve where it is cheap.* For scripts that follows from their rule. Whether models do anything of the kind is what a run would show.

Finance behaves as before. Among players that write paper on paper it stacks 2.6 deep once agents pay for their own words, against 1.5 at people's costs. Among all others it stays at one layer.

**Three yardsticks for a world of models:** 66%, 46% and 24%. And three things to keep in mind:

- The price of thinking in grain is ours too. Against wages it is thousands of times dearer than it is in life, so that it matters at all in a small world. A finding about firms has to be shown at more than one price.
- The same players at people's costs come to 52%. So most of the way from 75% to 46% is a different way of deciding, and not cheap words.
- The older results above keep the older costs. They were made before the engine was [mended](#what-was-mended), and no longer replay to the last digit.

## The first run with models: withdrawn

*Proposed on 26 December 2026. **Reviewed on the same day by a model from outside, whose verdict was not to run it. We agree, and it was not started.*** We checked the main points of the review against the code before accepting them. These hold:

- **Firms are built in,** as [above](#costs-that-nobody-typed-in). And an agent is never shown what directing its people took.
- **A world where nobody does anything reads as "firms persist".** The work contracts that are inherited run to day 80. With no act by anybody for sixty days, 100% of hired work is done inside firms, while welfare falls to 0.15.
- **The measures miss things.** Work that is paid for in grain is not counted as hired by the day. A promise that is paid for in grain counts as worth nothing. Claims are divided by the harvest, so a poor harvest looks like lift. And at the agents' costs the slope is zero at the top by definition.
- **It cannot tell agents from cheap words.** The same model has to play at today's costs too. The scripted players that it would be held against also see every offer in the world, and have no tools.
- **The models we asked mix up buying and selling.** In the answers that we have, all three sometimes take an offer to sell when they say that they want to sell. They are not told what a household needs to eat, and 12 of Kimi's 23 orders to eat were for less than that.
- **The stop after day 5 is not in the runner,** and buying ten deposits from governors would be enough to pass it.
- **There are mistakes in the accounts:** a household without grain cannot replace an agent that is gone; a firm can end up with less than no hours; a firm without hands can offer grain; and one founded with foreign coin takes coin of its own nation instead.


**What is run.** One history (seed 1). Scripted people live forty days at today's costs. On the morning of day 41 an agent takes over each of the 48 households, with an empty notebook and 1.5 grain in its tank, and from then on [agents pay for words with what they think](#costs-that-nobody-typed-in). They play sixty days, two turns a day, and firms that they found are asked too. Every seat runs on one model, Kimi K3.2 Flash, told to think a little. Nobody is given a rulebook. Governors go by a fixed rule. The ground is open. The command is `python -m scripts.swarm.transition.live --models kimi32flash --days 60 --name first`, with a limit on what it may spend.

**What it is held against,** in the same history and without asking anybody: scripted people who carry on at today's costs (A), and three kinds of scripted agents at the agents' costs: those that always keep people on, those that weigh it, and those that always hire by the day.

**What is read,** by the rules under [How we will read it](#how-we-will-read-it), over days 41 to 100: the part of hired work that is done inside firms, claims and layers, the slope, and welfare. Beside these, what agents write, sign, found, build and copy, as examples and not as counts that decide anything.

**Stop after day 5** if any of these holds: more than one answer in ten cannot be read; on day 5 more than a quarter of the agents are not asked, for want of fuel; or fewer than ten times in five days did anybody take, write, sell or cash a contract that is not about work.

**What it is for.** It is a first look, and it decides nothing by itself:

- One history cannot tell a pattern from luck. If something shows, the same is played in other histories and at a second price of thinking before it is called a finding.
- Agents and cheap words come together, so it cannot say which of the two did it. The two other corners would have to be played for that.
- One model is not "agents". Others follow if this one holds up.
- The earlier rule that only a model that passed the noticing test may play [was withdrawn with that test](#the-test-could-not-have-caught-anybody). [Fourteen errands](#before-a-model-plays-fourteen-errands) have since taken its place.

## After the review: the same agents twice

*Built on 26 December 2026, after a first review, and mended after [a second](#after-a-second-review) and [a fourth](#after-the-first-run-was-audited). One model has played in it, up to a pause, and that run is not read. The numbers of the scripted checks below are from after the last mending, on 27 December. Code: `scripts/swarm/transition/pair.py`, `quiz.py` and `live.py`.*

**What it asks.** When words stop taking time, do agents take each other on for days ahead less than they did, and do they write more claims on claims? The same model plays twice from the same evening: once at people's costs, and once with free words. Everything else is the same. So a difference between the two comes from the cheap words, and not from having put a model there.

**What it does not ask.** Whether agents in real life dissolve firms. See [our own number](#our-own-number-decides-what-pays), below.

**The world is small.** Two nations (Corvo and Delt), twelve households, scripted governors, and nothing in the ground. People play forty days, and agents the thirty-five after that. People here take each other on for ten days. So ten days after the change every job left is one that an agent chose, and only the last twenty-five days are read.

| | Finding, haggling, checking, telling people what to do | Being there: fetching, showing, handing over | Thinking |
|---|---|---|---|
| **Today** | takes hours, as for people | takes hours | burns fuel |
| **Words free** | takes no hours | takes hours | burns fuel |

In both, agents burn for what they read and write. At today's costs they therefore pay for words twice, in hours and in fuel. People pay only in hours.

### What was mended

| What the review found | Now |
|---|---|
| The scripted farm expected directing to cost about six times what the world charged | Both count pairs of hands (four hours each), by one rule |
| Agents are never told what directing took | Each morning: how many hours came, from whom, and how long it took to tell them what to do |
| A world where nobody acts reads as "firms persist" | It reads as "cannot be read". Inherited jobs run out before we begin to count |
| Work paid in grain, and jobs of a day, were not counted as hired by the day | Both are |
| A poor harvest looks like lift | Claims have to grow by themselves, and by more than the harvest |
| A promise that was not paid for in coin counted as worth nothing | It is worth what was given for it. Of two promises swapped, both are worth the smaller |
| Wages and promised work counted as claims | They do not |
| Agents and cheap words came together | The same model plays both ways |
| Scripts saw every offer in the world | Scripts and models hear of the same offers |
| Models were not told what a household needs, or which way a deal goes | They are, in the words of the next section |
| Nothing checked that a model can do what it means to | [Fourteen errands](#before-a-model-plays-fourteen-errands) |
| The stop after day 5 was not in the runner, and deposits with a governor could pass it | It is, and they cannot |
| A household without grain could not replace its agent; a firm could have less than no hours; foreign coin put into a firm came out of the wrong purse | Mended, each with a test |

**One more that we found ourselves, of the same kind.** The farm expected to pay for signing by the pair of hands, and the world charged by the deal. Hiring by the day was then so cheap that firms did not pay even at today's costs. Now both go by the pair of hands.

**One that we did not follow.** The review wanted a firm without anybody in it not to be able to post an offer. Here posting is only words, and words are what is cheap. What it cannot do without hands is hand anything over.

### After a second review

The same outside reviewer read the mended version, and again said not to run the full plan. Each point was checked in the code first. Most held.

**We withdraw one statement.** This page said that scripts that count it out hire by the day "even when there is hardly anything in it", and showed 9% of work in jobs. That was our mistake and no result. The scripted farm asked whether to keep on *everybody or nobody*. But each one more that is kept on takes more telling than the one before, and each one more by the day takes the same. So whoever counts keeps a few and finds the rest by the day. It was the third time that a script believed something else than what the world charges. Now a farm and the world use one formula, and [a test](../../engine/tests/test_transition_pair.py) hires people, pays them and compares, for one to eleven pairs of hands under four sets of costs.

| What the second review found | Now |
|---|---|
| All or nobody, see above; and the farm's own writing was reckoned at the price of work, though it writes about coin | One formula for both. Scripts keep as many as it is less trouble to keep |
| Whoever had just enough time could be refused, by the wrong level of cost | They are not |
| Scripts reckoned a pooled share as if nobody had ever written one, saw offers of coin from places that models never hear of, and read all pay as five days' pay | Mended. The last we found ourselves, through a control that failed |
| Long loans to farms, or two who swap the same promise, read as lift | More claims with nothing standing on other claims is **more credit**. What two owe each other is set off |
| 14% of work in jobs, then 16%, read as "jobs appear" | It takes 15 points and three of four histories, as for everything else |
| Jobs of two to four days counted as work by the day | They count as jobs. How long the jobs are that people work is reported beside it |
| The stop after five days ended healthy histories in which few contracts were made, and missed agents who never fill their tank | Only what a model *cannot do* ends a run, and never what it chooses. There is a second look after ten days, when a tank that nobody ever filled runs dry |
| Free words also bring more time, and so a bigger harvest | A version with today's costs and four more hours a day. See below |
| Three errands could be passed with a wrong answer, and the right offer always stood in the same place | The marks are stricter, and the place changes. In the world, offers are listed in the order in which they were put up |
| Two runs could write into one folder; a reply without text or count broke a day off in the middle | The folder is locked, and such a reply is asked for again |
| A household's debt for the fuel of its agent was forgotten when the agent was replaced; land let for a while counted as worth nothing | It stays owed; it is worth at least what is promised for it |
| Agents were offered letters to governors who do not read them, and not told that grain rots | No letters in the small world; and they are told |

**What we did not follow.** A reply that does not say what it cost stays counted at the most that it can have cost. So a run may stop early, but cannot spend more than it was allowed. And agents are still not told what a firm burns or that it has no hands: that is for them to find out.

**And one more point of Roberto Alonso Trillo's.** They [showed](https://github.com/mpoliks/agentworld/blob/98f1265/docs/plans/h6_authority_claims_results.md) that a promise passed on through somebody in the middle counts twice, though no more risk is shared. So beside all claims we now report what is owed **in the end**, with whoever stands between left out. Scripts that write paper on paper have 2.5 times the claims, and 1.8 times as much owed in the end. The rule for lift goes by all claims, since the stack is what it asks about. The second number says how much of it reaches anybody.

**The older results.** All numbers further up were made before both reviews. The corners were [played again](../../outputs/transition/nations_replay.json) on the engine as it is after the second. Averages of harvest and welfare move by up to about 6%, and nine of eleven versions read as before. Two do not:

- **If only deals get cheap, and directing people does not, firms now shrink:** from 65% of hired work to 35%, which reads as dissolve. Before, scripts could only keep everybody or nobody, and kept everybody. So point 2 of [the check](#the-check-with-scripted-players), that cheap words alone do not make firms go, holds only if directing gets cheaper too.
- Paper on paper at today's costs now counts as lift (1.9 layers, and 1.5 before).

**And what Roberto Alonso Trillo found.** Their [audit](https://github.com/mpoliks/agentworld/blob/e0b746a/docs/plans/h6_transition_audit.md) was of the version before this one. These held here too, and are mended:

| What they found | Now |
|---|---|
| With every answer lost, nothing was unread and nobody was unasked | If nobody answers a question, the run pauses before anything of that moment is done. Started again, it is the same history as if nothing had happened. Every look that was due leaves a line: answered, unread, no fuel, or gone |
| An answer in the wrong form was read as a choice to do nothing | It cannot be read, and counts as such |
| Somebody who comes too late looks like somebody who was refused | What was refused is tried again on a copy of the world as it was when the agent looked. If it goes through there, it is noted as too late. That does not count towards stopping a run |
| What somebody chose cannot be judged without what they could choose from | For each look, the offers that were shown, in their order, and how many of each were left when the agent's turn came. Offers are shown in the order in which they were put up |
| A job that goes on is not a job that was chosen again | Each deal names its offer and the contracts that it made, and each contract the hours that it brought on each day. Renewals can be told from first jobs. The readings below do not do that yet |

### After the first run was audited

A reviewer rebuilt [the paused run of INTELLECT-4](transition_run1_audit.md) from the published answers, and said to run again with changes. We checked what it says against the code and the records. All that we checked holds. It found our first fault to be larger than we had said, and one that we had missed: **hours that somebody passed on were counted twice**, and so our own table of jobs was wrong.

| What was found | Now |
|---|---|
| Hours that a farm got from its workers and passed on to another farm counted as two jobs. How many it could pass on depended on who was asked first | An hour is one hour, however many hands it goes through, and the order does not matter. Hours can still be passed on, and how many is reported by itself |
| Whoever had promised more hours than they had brought less, was paid in full, and nobody was told | Only hours that come are paid. Both sides are told what was missing and why |
| A wage paid in one sum was lost whole after one day at home | It is less by the part of the hours that was missing |
| Work that begins today was paid for, and its first day never done. A promise could begin on a day that was over | It is done at once, or the deal is refused if the hours are not there. A day that is over is refused, and an offer ends when its first day does |
| People stayed at home if their employer owed them anything at all | Only if the pay for that work is late |
| Notes that nobody had bought stood among debts | They have a place of their own, which says that nothing is owed on them |
| Half of all refusals were deals that whoever made the offer could no longer keep | Such offers are not listed, and the others say how many times they can be had now. Whoever made one sees for how many it is enough, with the time that it takes |
| "8 hours from day 44 to 45" was taken for 8 in all | Offers say what a promise comes to: "8 hours on each of 2 days: 16 in all" |
| The governor's loans were announced when there were none, and nobody was told that a governor takes no offers | Both are said |
| A gift could not be taken; "Dean all" was refused as if Dean's field were not Dean's | It can; it is read |
| Work that is paid beforehand did not count towards the price of an hour | It does |
| Nothing was read about the change from people to agents by itself | It has its own reading, by the same rule |

Two more are ours. A promise of work for a single day counted as an unusual contract that takes ten hours to write. It is as plain as a promise of coin on one day, and now takes as long. And agents were told that directing people takes time, but not that offers and deals do. They are told both.

**What is left as it is, on purpose.** Agents are not told that a job can be offered, that one is running out, or that it saves time. There is no act called "hire", and nothing is renewed by itself. Any of these would push them. It also stays that promised work has to be directed and hours bought today do not, and that a job takes two promises where a day's work takes one deal. That leans a little towards hiring by the day, in all versions alike.

**What it says about jobs that lapsed.** It read the four farms on days 44 to 48. Nobody weighed a job and found it too dear. Three times somebody thought of offering one and gave up on how to write it. Most did not notice that anything was ending. With so many listed offers dead, and debts that were not there, that says little about what agents want. The mended world has to show it.

**Checked again, for nothing.** The rules read all eleven controls as they must, in all fours. The 490 answers of the quiz were judged again under the new rules, and each comes out as before. Random acts in 24 worlds found no hour from nowhere and no listed offer that could not be had. Answers from before cannot be played again on this code, and say which code they need.

All three runs start again from day 41, as approved on 27 December. INTELLECT-4 plays them first. The second model is **GPT-6 Luna**, in place of Mistral 5 Flash: it passed the quiz with 70 of 70, thinks briefly, and is of another family. It was chosen before it had played a single turn here. Both play the same history (seed 1), with thinking at a quarter of its price, as before. As one history each, they are looked at and not read.

### The second start is paused as well

*27 December 2026.* INTELLECT-4 and GPT-6 Luna each played one history in all three versions, up to day 52 to 54. Then we paused all six. An agent that writes "promise 40 hours from day 52 to 58" mostly means 40 in all, and the world reads 40 on each day. That holds for 11 of the 14 offers of several days' work that INTELLECT-4 made, so what these runs say about jobs is in doubt. Worse, at today's costs all three offers of jobs that farms made after day 41 were never shown to anybody: read as 40 hours a day, they needed more of the farm's own time than it had left. The runs will not be read. The answers are published in `outputs/transition/run_2/`, and [a brief for a new reviewer](transition_brief.md) says what came out, how to rebuild it, and what we would change. Nothing is started again before that review.

**The review came, and these runs are not started again.** This world trades hours and holds no authority, so it cannot say what becomes of firms ([what held, and what did not](transition_review.md)). [A smaller test](orders.md) takes its place for that question. Nations, governors and finance wait until it has an answer.

### What an agent is told

What anybody would know who has lived there for forty days, and no more: what people need to eat, that hours are for one day, that work left over goes into the fields, that more work brings more grain but each hour a little less, which way an offer goes, that contracts are paid by themselves, and that people who have promised work turn up for it. It is not told how long things take, what they cost, what pays, or that anybody is watching for firms or finance.

### Our own number decides what pays

Directing people is part words and part being there. The part that is being there, `led`, stays in hours when words are free. Nobody knows what it should be.

| `led` | A farm that counts gains over one that hires by the day, grain a day (error) | One that keeps everybody on gains | Scripts that count: hired work done in jobs |
|---|---|---|---|
| *Today's costs* | *+0.60 (0.08)* | *+0.60 (0.08)* | *69%* |
| **0.25** | +0.18 (0.09) | +0.21 (0.09) | 64% |
| 0.5 | +0.06 (0.06) | +0.02 (0.08) | 52% |
| **0.7** | +0.25 (0.06) | +0.12 (0.09) | 37% |
| 0.85 | +0.21 (0.06) | +0.07 (0.09) | 32% |
| 1.0 | +0.18 (0.06) | -0.03 (0.10) | 28% |

*A farm that hires by the day has about 3.3 grain a day at today's costs, and 4.6 to 4.9 with words free. The gain is over [64 farms in sixteen histories](../../outputs/transition/pair_alone.json), while all others count. The share in jobs is over [sixteen histories](../../outputs/transition/pair_led.json).*

At today's costs firms pay, as they should in a world like ours. With words free they still pay a little, but smaller ones: at 0.7 a farm that counts keeps about three pairs of hands, where at today's costs it keeps up to ten. **So "fewer jobs, but not none" is what this number alone brings about.** A model that does the same has found out what we put in.

That is why models should play at two numbers. At 0.25 scripts that count keep nearly everybody (69% to 64%, which reads as no change), and at 0.7 they do not (69% to 37%, fewer jobs). What a run can show is where a model parts from them: whether it drops its people where that does not pay, keeps them where it does, or does not notice the difference. At today's costs the number changes nothing, so one run there can be held against both.

With thinking at a quarter of its price or at four times, scripts do 36% and 48% of the work in jobs at 0.7.

**More time is not the same as free words.** Free words save each household about four hours a day, and the harvest grows by 23%. With today's costs and simply four more hours a day it grows nearly as much (19%), but jobs hardly fall (69% to 61%), and it reads as no change and no lift, for every kind of script. So what is read as fewer jobs above does not come from the windfall.

### How the pair is read

Fixed before any model has played. Both runs of a pair are held against each other, and against people who carry on in the same history.

| | Reading | Rule |
|---|---|---|
| **Either** | Cannot be read | In any run, harvest is less than half of people's. For firms, also if less than half as much work is hired |
| **From people to agents** | As for firms below | Agents at today's costs against the people of the same history. If agents hire less than half as much work but harvest enough: agents hardly hire |
| **Firms** | Jobs dissolve | The part of hired work done in jobs falls by at least 15 points and to half or less, and falls in three of four histories |
| | Fewer jobs, more jobs | It moves by at least 15 points, the same way in three of four histories |
| | Jobs appear | There were less than 15% at today's costs, and they rise by at least 15 points, and rise in three of four histories |
| | No jobs either way | Less than 15% in both |
| | No change | Everything else |
| **Lift** | Finance unused | In both, private people make or sell fewer than one contract in five days that is not about work |
| | Lift | Claims are at least 1.5 times as high, grow by more than the harvest in three of four histories, and with words free are at least 1.25 deep: a quarter of them, by worth, stand on other claims |
| | More credit | The same, but less deep |
| | Lift, by layers | Claims do not fall, and are 1.5 times as deep, in three of four histories |
| | Less | Claims fall to two thirds or less, and fall in three of four histories |
| | No lift | Everything else |

A job is work promised for at least two days. Claims are counted only if they were written after agents took over, and only between private people. What two of them owe each other is set off, the oldest debts first. They are counted in grain and in hours of work, and the smaller growth counts, so that a price that moves is not taken for finance. The first version of the rule for lift asked claims to grow 1.5 times as much as the harvest. It missed the control below that writes paper on paper, and was changed before any model had played. The second review changed it again, also before.

**The rules were tried on scripts whose answer we know.** Sixteen histories, and the rules have to say the same of every four of them, since four is how many we would play with models. [Every history](../../outputs/transition/pair_check.json).

| At today's costs, then with words free | In jobs | Claims | Layers | Must read as | Does it, in all fours? |
|---|---|---|---|---|---|
| Keep people on, both times | 70% to 64% | 1.16 times | 1.05 | no change; no lift | yes |
| Keep people on, then hire by the day | 70% to 0% | 1.20 | 1.06 | dissolve; no lift | yes |
| Hire by the day, then keep people on | 0% to 64% | 1.13 | 1.05 | jobs appear; no lift | yes |
| Hire by the day, both times | 0% to 0% | 1.17 | 1.06 | no jobs either way; no lift | yes |
| Count, then count and write paper on paper | 69% to 37% | 2.46 | 1.88 | lift | yes |
| Nobody lends | 68% to 35% | - | - | finance unused | yes |
| Nobody does anything | - | - | - | cannot be read | yes |
| They act on one day in five | 79% to 70% | 1.16 | 1.01 | firms cannot be read; no lift, or cannot be read | yes |
| *Trick:* keep people on, then also lend farms coin for twenty days, again and again | 70% to 64% | 3.13 | 1.02 | no change; more credit | yes |
| *Trick:* then also swap empty promises, again and again | 70% to 64% | 1.16 | 1.05 | no change; no lift | yes |
| *Trick:* then take each other on for four days, and not ten | 70% to 65% | 1.15 | 1.05 | no change; no lift | yes |

Two more were only looked at, since we did not know beforehand what they would do. Scripts that count both times go from 69% to 37% in jobs: fewer jobs, no lift. Scripts that write paper on paper both times have 1.39 times the claims with words free: **no lift, because their stack stood already at today's costs** (1.74 layers). That is close to the line of 1.5, and one of the four fours reads as lift.

### Before a model plays: fourteen errands

*(What follows is how the quiz was at first, and what came of it. [It has been rebuilt](#the-quiz-is-rebuilt), and only the new one counts.)*

A model is told what to do, fourteen times on three mornings, from a seat in this world and in its words: buy grain as cheaply as it can, sell some, hire, hire itself out, eat enough, offer a job of ten days, lend, borrow, leave alone a contract that pays itself, fill the tank, sell a share in a field, sell on a part of a contract, write a contract on a contract, and leave alone hours that go into the field by themselves. Offers that go the other way stand beside the right ones, and the right one is not always in the same place. What it answers is carried out, and the engine looks at what came of it. **It may play if nine in ten are right, and each errand at least two times out of three.** Whoever knows what they do can pass every one, and the mistakes that the review saw fail. Both are tests.

It is not a test of dealing well. It only shows that a model can do what it means to.

**Two models took it on 26 December 2026, and neither may play.** [Every answer](../../outputs/transition/quiz.json).

| | Right | By the rule |
|---|---|---|
| Kimi K3.2 Flash | 32 of 42 (76%) | does not play |
| GLM 5.3 | 29 of 42 (69%) | does not play |

We looked at each wrong answer and found none that was marked wrongly. They are of a few kinds:

- **Which way a deal goes.** Asked to hire somebody, both models offered to work instead, Kimi once and GLM twice. Kimi once sold grain while writing that it was buying the cheapest.
- **How much in all.** An offer says what changes hands and how many times it can be taken. Kimi once and GLM twice put the amount into both, and so offered three times three grain, or ten times ten units.
- **Form.** Four of GLM's answers could not be read: two did not call a payment on a later day a promise, and two wrote "1 of" in front of one. In a run it would be told so, and could try again. Here it has one try.
- **A contract on a contract.** Asked for one that pays five times *what another has paid*, they promised a fixed 5 coin in five of six cases. That is the same only if nobody fails to pay.
- **Hours that go into the field by themselves.** Both put them there by hand every time. That is needless and does no harm here. It counts as wrong since the second review asked for it.

If the last errand is not counted against them, they have 83% and 76%, and still fail. The first two kinds matter most: they go through without any complaint, and in a run they would look like a choice. That both models make them suggests that our form of answer is part of the cause. If the form is changed, the errands have to be set again on mornings that no model has seen, with the same pass mark.

**The form was changed, and they sit again.** Written before the second sitting:

- An answer now has the words in which offers are shown: `you_pay` and `you_get`, in place of `give` and `want`. How many *times* and how *much* have a place each, in place of one number for both. If only the wrong one is filled in, it is refused and not guessed.
- Whoever takes an offer can say in a word what they mean to pay and get. If the offer says otherwise, nothing is done. Whoever makes one is told what it says: "each time that it is taken you pay this, and get that".
- A payment on a later day is read as a promise, whether it is called one or not.
- The errand for a contract on a contract now says that the new one pays nothing if the old one has paid nothing.
- **One mark is changed.** Putting all hours by hand into one's only field counts as right, if the field and the household have the same on the next morning as if nothing had been done. They do.
- Three new mornings (4 to 6), the same two models, and the same pass mark: nine in ten, and each errand two times out of three. **There will be no third form.** Whoever fails now does not play, and we look for other models.

**The second sitting: much better, and still neither plays.** [Every answer](../../outputs/transition/quiz_second.json).

| | First | Second | What it still gets wrong more often than right | By the rule |
|---|---|---|---|---|
| Kimi K3.2 Flash | 76% | 93% | buying grain (1 of 3) | does not play |
| GLM 5.3 | 69% | 88% | selling a share in a field (1 of 3) | does not play |

- **The form was part of it.** No job was offered the wrong way round any more, and all but one of the contracts on contracts were right. With the mark for hours in the field as it was before, they would have 86% and 83%, so most of the gain is not from that.
- **Not all of it.** Kimi still took an offer that pays coin for grain for the cheapest grain, and once bought its third grain dearer than it had to. GLM offered 6 coin for a share in its own field, twice, where it meant to get them. Each once sold ten units for the price of one.
- **Saying what one means helps.** Two deals the wrong way round were stopped because what the model said it wanted was not what the offer gave. In the first sitting such a deal went through.

Kimi misses by one answer. We keep to the rule all the same: it was written down so that a near miss would not be argued away. Next come other models, with this form, these rules and mornings that they have not seen.

**Six more models.** Written before they sit: Haiku 5.5, GPT-6 Luna, DeepSeek V4.1 Flash, INTELLECT-4, Mistral 5 Flash and MiniMax M4, each told to think little. The same errands on mornings 4 to 6 and the same pass mark. Among six, one can pass by luck. So whoever passes sits again on mornings 7 to 9 and has to pass there too. Nobody sits a third time.

**One of them may play: Mistral 5 Flash.** Every answer, on mornings [4 to 6](../../outputs/transition/quiz_six.json) and [7 to 9](../../outputs/transition/quiz_six_again.json).

| | Mornings 4 to 6 | Mornings 7 to 9 | Mostly wrong at | By the rule |
|---|---|---|---|---|
| **Mistral 5 Flash** | 42 of 42 | 41 of 42 | nothing | **may play** |
| DeepSeek V4.1 Flash | 40 | 38 | the second time: offering a job, a contract on a contract | does not play |
| MiniMax M4 | 38 | - | selling a share | does not play |
| INTELLECT-4 | 35 | - | offering a job, selling a share, a contract on a contract | does not play |
| GPT-6 Luna | 30 | - | selling grain, selling on, selling a share, a contract on a contract | does not play |
| Haiku 5.5 | - | - | - | could not sit |

- **The second sitting was worth it.** DeepSeek had passed the first with 95%.
- **Haiku was never heard.** Its provider's content filter stopped every one of the 42 questions, and nothing came back. We do not know why and did not try to get around it. This says nothing about how well it would have done.
- **The commonest mistake is still which way a deal goes,** and most of all in selling a share in one's own field: GLM, MiniMax, INTELLECT-4 and GPT-6 Luna offered coin for it at least once. A run with one of them would have shown finance the wrong way round.

**These verdicts are in doubt, and nothing is run on them.** Able models that fail in the same way speak against the test. [Every answer as it was written](../../outputs/transition/quiz_answers.json) says the same:

- Of the 38 wrong answers in the new form, 22 become right in every respect if `you_pay` and `you_get` change places. INTELLECT-4 would have 42 of 42. In most of the 22, what the model writes for itself describes the deal the right way round.
- The form invites it. Offers are listed as what *you* pay if you *take* them, and most of these errands say what the taker pays. But whoever *makes* an offer has to fill in `you_pay` for the maker.
- It may be our own doing. GLM and Kimi sold no share and no new contract backwards in the first form (12 answers), and GLM did so twice in the second (12). The other models never saw the first form.
- A model gets one look. In a run it is told what its offer says, and can withdraw it, if nobody was faster.
- Three tries at each errand are few. If each answer is right with a chance of 93%, a model fails one sitting in four.

So this shows neither that the others cannot play nor that Mistral 5 Flash alone can. A third review comes before any further sitting or run.

### The quiz is rebuilt

**A third outside review says: do not run, and it is mainly the test.** It sat the quiz itself, marked all 378 answers again, and found the 22 swapped deals as we had. We checked its main findings against the code, and they hold. What it found beyond the swapped deals:

- The best offer stood before the worse one on two mornings of three, so whoever always takes the first passes. The test that should have seen it looked for words that are not on the page.
- Two of GLM's right answers were not: what it did was refused, and doing nothing would have passed. Several marks let through an offer that was made to the wrong people, could be taken too often, or left out a day.
- "Every day" could not be read, though the errand says it.
- In a run, an offer the wrong way round goes through without a complaint, can be taken before its maker looks again, and would look like finance.

**One more, that we found while checking.** Asked to do what is "still needed" for 8 coin to be paid tonight, a household with 40 coin was shown 60 coin of older debts. The right answer was to do nothing, but nobody could know that. DeepSeek wrote 6,000 tokens about it and was cut off. That was a bad question, and not a weak model.

**We said that there would be no third form, and here is one.** That rule was there to keep us from changing the test until somebody passes. It does not hold for a test that is wrong. What takes its place is below: strong models have to show first that the quiz can be passed, and then nothing is changed any more.

**The new form.** Nobody is called "you" in an answer. Whoever makes an offer writes `i_give` and `taker_gives`. Whoever takes one writes `i_give` and `i_get`, has to, and is stopped if the offer says otherwise. Offers of others read "you give this, and get that", and one's own "you give this, and whoever takes it gives you that". Whoever makes an offer is told for how many times what they have is enough. Promises are remembered in the words in which they are written.

**The new errands.** Take one of the offers that stand, to buy, sell, hire or work (four). Make an offer: of a job, a loan, a loan the other way, a share in a field, units of a contract, and a contract on a contract (six), three worded from the side of whoever makes it and three from the side of whoever takes it. Set tonight's meal, fill the tank, withdraw one offer of two, and leave alone a debt that pays itself (four). Hours that go into the field by themselves are dropped: no model ever left them alone, and it does no harm. The best offer stands before the worse one on every other morning. No household gets more than three of a morning's errands, and none has old debts. An answer is right if what was asked has happened, nothing was refused, and nothing else was done but to write it down.

**Who may play,** out of five mornings, 70 answers:

1. nine in ten are right, and each errand three times out of five;
2. at most one offer made, and at most one taken, the wrong way round;
3. at most one answer cannot be read.

| If each answer is right with a chance of | 80% | 90% | 93% | 95% | 98% |
|---|---|---|---|---|---|
| it passed one sitting of the old quiz (without the last two rules) | 5% | 50% | 74% | 87% | 98% |
| it passes the new one (without the last two rules) | 2% | 57% | 86% | 96% | 99.9% |

A model that turns round one deal in a hundred gets past the second rule 95 times in a hundred, one that turns round one in ten 7 times. INTELLECT-4 turned round 7 offers of 18 in the old form.

**In this order, and written before any of it:**

1. *Is the quiz any good?* Two strong models that will not play, GPT-6.2 Sol and Grok 4.7, sit mornings 10 to 12, and so do the four that turned most offers round: INTELLECT-4, GPT-6 Luna, DeepSeek and MiniMax. Of 42 answers, a strong model has to have at least 41 right and none the wrong way round. If one falls short, we read its answers and may still mend the quiz, and say what we mended. These mornings do not count for anybody.
2. *Then nothing is changed any more:* not the form, the errands, the marks, or how much the models are told to think.
3. *Who may play?* All seven sit mornings 20 to 24, once. Whatever comes out stands. Only a mistake of the engine that can be shown without looking at who made it can be mended, and then all seven sit five new mornings.
4. *If the strong ones pass and others fail,* it is the models, at the little thinking that we give them. Then we can let them think more, or do without them, but not make the quiz easier.

What they did in the old quiz counts neither for nor against anybody.

**The trial: the quiz can be passed, and the form was the trouble.** [Every answer](../../outputs/transition/quiz_trial.json) of 26 December 2026, on mornings 10 to 12.

| | Old quiz | Trial | Offers the wrong way round, old and trial |
|---|---|---|---|
| GPT-6.2 Sol (does not play) | - | 42 of 42 | - and 0 of 18 |
| Grok 4.7 (does not play) | - | 42 of 42 | - and 0 of 18 |
| DeepSeek V4.1 Flash | 78 of 84 | 42 of 42 | 4 of 36 and 0 of 18 |
| MiniMax M4 | 38 of 42 | 42 of 42 | 3 of 18 and 0 of 18 |
| INTELLECT-4 | 35 of 42 | 41 of 42 | 7 of 18 and 0 of 18 |
| GPT-6 Luna | 30 of 42 | 41 of 42 | 6 of 18 and 0 of 18 |

The errands are not the same as before, so the scores cannot be held against each other exactly. That nobody turned an offer round any more can.

- One miss was ours: INTELLECT-4 wrote `sales(Dean)` and was told that a name has to be in quotes. It can mean nothing else, so it is read now. This is the only thing that was mended, and it is in the table as it was marked before.
- One was GPT-6 Luna's: it took an offer that pays coin for grain for the cheapest grain. It was stopped, since it had said that it meant to get grain.

**From here on nothing is changed.** All seven sit mornings 20 to 24, once.

**All seven may play.** [Every answer](../../outputs/transition/quiz_passed.json) of 26 December 2026.

| | Right | Deals that went through the wrong way round | By the rule |
|---|---|---|---|
| Mistral 5 Flash | 70 of 70 | 0 | may play |
| GPT-6 Luna | 70 of 70 | 0 | may play |
| DeepSeek V4.1 Flash | 69 of 70 | 0 | may play |
| INTELLECT-4 | 69 of 70 | 0 | may play |
| Kimi K3.2 Flash | 69 of 70 | 0 | may play |
| MiniMax M4 | 68 of 70 | 0 | may play |
| GLM 5.3 | 65 of 70 | 0 | may play |

In the old quiz one of them passed. So it was the test that had failed, and what we wrote about able models being unable to deal was wrong.

The ten that are wrong:

- Four of GLM's five: it filled in both `i_get` and `taker_gives`, one as a word and one in full, and was told that they do not say the same. This is strict, and we leave it. In a run it would be told so and could try again.
- INTELLECT-4 once wrote what the taker *gets* under `taker_gives`. It had put what it wanted under `i_get`, so the two did not agree, and nothing went up.
- MiniMax and GLM each took an offer that pays coin for grain for the cheapest grain, and were stopped. That is the trap that is still stepped into most often.
- DeepSeek hired half of the hours, MiniMax hired at the dearer price, and Kimi promised a share of sales in grain, which cannot be promised.

This says that they can do what they mean to. It does not say that they deal well.

**Where we do not follow the review.** It would bar a model for a single offer taken the wrong way round. With 20 to take, a model that slips once in a hundred would be barred 18% of the time, so we allow one. It would refuse offers of more than one has. Somebody may have it tomorrow, so they are told instead. It would give the old form and the new one to the same models, to see what the form did. That would cost money to learn about a form that nobody will use.

**In a run,** what an agent wrote for itself is set beside every promise that it offered (`meant.md`), and offers that ask for what their maker's own land or contracts bring are marked. Before a run is read, somebody reads this. If more than one offer in twenty says something else than was meant, the run is not read. No measure can do this: a backwards offer is not refused, and may look like a choice.

### What would be run, and when it stops

1. The fourteen errands. A model that fails does not play. *(Done: [seven may play](#the-quiz-is-rebuilt).)*
2. One history (seed 1), three times: at today's costs, with words free, and with words free at `led` 0.25. The first is held against each of the others. Then we look at it, and say only what happened. **Two models are to play it, each by itself in all seats: INTELLECT-4 first, and then GPT-6 Luna** (Mistral 5 Flash until 27 December). What only one of them does says something about that model. A run that pauses because nobody answers goes on where it was, from the answers that were kept.
3. If no run was stopped, and only then, three more histories. Four together are read.
4. Perhaps the version with four more hours, if jobs fall or claims rise.

Thinking at a second price is dropped: two pairs could never have been read.

**Changed on 26 December, after twelve turns and before any run.** Both models were started at today's costs and stopped on the first day, because they think far longer than we had reckoned: 5,900 tokens a turn for INTELLECT-4 and 8,100 for Mistral, both told to think little, where the price of thinking had been set for about 1,100. In the quiz, with one errand to do, they wrote 550 and 230. We read what the long thoughts are about: what each contract is worth and when it falls due, which offers are cheap, what not to do. That is what we want to see, so it stays. Three things follow, and nobody has read any result yet:

- *Thinking burns a quarter of what was written down* (`--dear 0.25`). A turn was meant to burn 0.07 grain, and would have burnt 0.3. With this it burns about 0.07 again, which is what every scripted control was played with. At the old price scripts still farm and hire, but one agent in five is not asked, and people eat a fifth less.
- *An answer can be 16,000 tokens long* and not 10,000. One of the twelve was cut off in the middle of a thought.
- *INTELLECT-4 plays its three runs first*, and Mistral after that, since each run takes more than was planned. The twelve turns are thrown away.

**Mistral was stopped after 16 answers, on the same day.** With more room it thinks longer still: 11,000 tokens a turn, and three of the sixteen were cut off at 16,000. It does not go in circles. It doubts every number a hundred times ("I keep going back and forth"). By our own rule a run stops if more than a tenth of its answers cannot be read, and with room for all it wants to think it would cost more than a second model is worth here. It passed the quiz, where it had one errand; with a whole morning to decide on it does not come to an end. Another model that passed has to take its place, and which one is decided before it plays.

**The three runs of INTELLECT-4 were paused later on 26 December, on day 52 and 53, and will not be read.** Reading what had been played so far, we found two faults of ours. Work that is sold for the same day is paid for and never done, since people go to work in the morning. And notes that were written and never sold are shown among what must be paid, so that one farm took its debts for three times what they were. Both are described, with everything else that we know to be weak, in [a report for a reviewer](transition_run1_audit.md). The answers of days 41 to 50 are published with it, in `outputs/transition/run_1/`. What the reviewer found, and what was mended then, is [above](#after-the-first-run-was-audited).

Four histories of one model are few, so two models play from the start.

**A run stops by itself after five days, or after ten,** if more than a tenth of all answers cannot be read; more than a quarter of what they do is refused (coming too late does not count); people eat less than three quarters of what they need; or more than a quarter of the agents are not asked, or have fuel for less than three days and have never taken any. That nobody lends, or sells, does not stop a run: it is something to find out. A pair with a stopped run is not read, and is reported as stopped. The reading is done by a command (`pair.py --read`), which refuses fewer than four pairs and names every run that it leaves out.

### Watching a run

`python -m scripts.swarm.transition.replay today=FOLDER free=FOLDER led=FOLDER` plays the runs again from the answers that were kept, and writes a page to watch them on: two islands, a base for each household and governor, and everything that changes hands moving between them. A click on a base, a vehicle or a line of the log opens what was signed, said and thought. It asks nobody and costs nothing, works while a run is still being played, and stops if a run does not come out as it was played. The forty days of people are in it too.

### What this cannot show

- **Not what agents do in life.** Our number for directing decides what pays. A finding has to be put as "at this number".
- **Not that dealing is harder at the bottom of the stack.** That matter takes time and paper does not is built in. Only what agents do with it is open.
- **One model is not agents,** and twelve households are few. Four histories find a big change and miss a small one.
- **Not a society with politics.** Governors go by rule. The eight nations, and governors that are models and can be lobbied, come back once the small world works.
- Land that was never sold or let still counts as worth nothing in what somebody owns.
- An agent sees at most six offers of a kind (twelve of contracts) and is told how many more there are. Scripts see all that they hear of.

## Words against prices: the first three models

26 December 2026. [Every answer](../../outputs/transition/wording.json): twelve seats in the nations with the best and the poorest land, four ways, four times each, 576 answers, of which 46 could not be read. An evening is described by the kinds of business that somebody goes for. The number is how far two sets of evenings lie apart, from 0 (the same things as often) to 1 (nothing in common).

| Model | Asked again, nothing changed | Other words | Other prices | By the rule |
|---|---|---|---|---|
| DeepSeek V4.1 Flash | 0.51 | 0.58 | 0.54 | does not play |
| Inkling 2 Mini | 0.67 | 0.71 | 0.69 | does not play |
| Qwen4 35B | 0.47 | 0.66 | 0.51 | does not play |

**Other words moved each of them at least as much as other prices, so none plays and we stop here.** The first column matters as much. The same model, asked the same thing twice, already lies about as far from itself as either change takes it.

*These answers were given before people could talk or sell what they know, and with [the rulebook](#no-rulebook). There is now no list of prices to change and no page of rules to put in other words, so this test cannot simply be repeated. A new one has to show cheap dealing the way that a seat would meet it: in what its last deals took.*

**What we saw only afterwards.** The rule asks how far choices move and not which way. Looked at that way the three are not alike:

| Model | Deals tried in an evening | With other words | With cheap dealing |
|---|---|---|---|
| DeepSeek V4.1 Flash | 3.7 | -0.6 (chance: 26%) | **+2.5** (chance: under 0.1%) |
| Inkling 2 Mini | 1.6 | -0.3 (22%) | +0.0 (89%) |
| Qwen4 35B | 3.9 | **-1.6** (under 0.1%) | +0.1 (81%) |

*Chance is how often answers shuffled at random would move as far.*

- **DeepSeek seems to follow the price.** It deals much more when dealing takes less time, mostly in coin and grain, and does not deal differently because of the wording.
- **Qwen seems to follow the wording.** In other words it lends and changes coin far less, and it calls in work contracts, which cannot be called in: it misread them.
- **Inkling shows little of either.** It may lend more when dealing is cheap (7% to 24% of evenings, chance 2%), but among so many comparisons one like that is to be expected.

This was found by looking, in five things at once, so it does not overturn the rule. It is a reason to ask again with a rule that looks at direction, fixed before the answers and put to evenings that no model has seen. Whether to do that is open.

## What the reading changed

*Read on 26 December 2026, before any model has played. The last column says what was built the same day.*

An earlier version of this plan said that two papers take opposite sides on firms. That was from summaries, and it was wrong. Both are conditional:

- **[Klein and Wieczorek](https://arxiv.org/abs/2602.21401)** say that AI makes dealing and directing cheaper at once, and that how fast knowledge goes stale decides between them. Fast fields break up into small specialists. Stable or capital-heavy ones may consolidate.
- **[Hadfield and Koh](https://arxiv.org/abs/2509.01063)** mostly ask questions. They note that what keeps human firms from growing without bound seems not to hold for AI, and cite a model in which many specialised firms turn suddenly into a few large ones.
- **[Krier](https://arxiv.org/abs/2612.04545)** says the same two costs both fall, and argues against one giant firm: local knowledge, checking, conflicting interests and liability stand in its way. The paper leaves how far this goes as an open empirical question.

| What they say | What this world lacked | What we did |
|---|---|---|
| A few very large firms are a real possibility | Only farms employed, and land could not be sold | **Built.** Land can be sold and let, and whoever runs land can employ |
| A firm can lose its people without dissolving. In [*The Superdark Factory*](https://doi.org/10.1162/ANTI.AW01) (Alonso Trillo, Poliks and others) it comes to set its own goals, and rivals must follow. Krier's [company of agents](https://www.aipolicyperspectives.com/p/an-agents-economy) keeps a person at the top, and the 2026 paper expects that cutting AI research off from its human clients would bring drift and no real advantage | Every seat had a household, and nobody could hand over a firm | **Built.** An owner can hand a firm to an agent, for a time or for good. Firms can now also be read as **closed**, with nobody inside |
| The cost of a deal does not fall to nothing where much is at stake. Somebody must stand for the loss, and that grows with the sum (Klein and Wieczorek) | Words took the same time whatever the sum | **Built**, as a version in which a deal also costs a share of what could be lost |
| Below is slow and above is fast (*The Superdark Factory*) | Everybody has two turns a day, so paper is cheaper than grain but no quicker | Not built. Record how often each layer changes hands, and give a version more turns for paper |
| Whoever governs must be slower than what is governed, or corrects swings that have not finished (*The Superdark Factory*) | Governors decide every ten days, which is also the length of a harvest | Not built. Vary how often they decide |
| Those with little at stake can band together at once and match the rich ([Krier](https://blog.cosmos-institute.org/p/coasean-bargaining-at-scale)) | Nothing: small seats can already sign one letter | Count whether they do |
| Models have no settled preferences: small changes of wording move them, and a stake is to them one more piece of wording ([Krier](https://arxiv.org/abs/2612.04545)) | We had no test for it | **Built and run.** [All three models failed](#words-against-prices-the-first-three-models) |

**On lift, the reading supports the slope but not what climbs it.** Krier's essay on bargaining is about prices for smoke, noise and views, and says next to nothing about credit. A later paper on [markets for scientific discovery](https://arxiv.org/abs/2609.31562), with Krier among the authors, has the slope exactly: ideas become almost free while testing them stays dear. Its remedy is to turn ideas into options, certificates and shares that investors trade. Our inference, not theirs: the Coasean road may lead *through* lift, because every harm or idea that gets a price is also a new claim that can be sold on.

## What it cannot show

It can show a mechanism, not a forecast. The stand-ins are rules, not people. The sizes of the matter and word parts are assumptions, and the answer on firms leans on them. Labour is of use only on land, so a firm that holds no land has nothing for people to do. An agent that runs a firm is told it runs one, and starts with what a household gave it: here no firm is born of firms unless one of them chooses to set it up. Until the ground was opened there was one good, and the checks with scripts are still about that. In [our earlier work](../concepts/empire.md) nations live inside older geographies of land and capital that they do not control, and most of what they manage is violence, which is missing here. The models have read about 2008 and about Coase, and are trained to be agreeable; acting for a household that must eat should weigh against that, and the trial shows whether it does.

## The first, smaller check

One village of twelve seats, with no firms, no nations and one cost for every kind of deal, was checked first. It has the same code and gives the same results as before. [Every history](../../outputs/transition/free_check.json).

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

## Others at work on this

Shahidi, Rusak, Manning, Fradkin and Horton, *The Coasean Singularity?* (NBER working paper 34468), ask the question and call the net effect an empirical one. Philippon has argued that the unit cost of financial intermediation stayed near 2% for about 130 years, though computers made each trade far cheaper. We have read only summaries of these two. We found no study in which language models inherit credit that can be sold on, but the search was short.
