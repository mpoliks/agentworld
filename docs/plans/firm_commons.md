# An economy that makes its own laws

**Status: exploratory. The first game is finished (results at the end). It mostly tested our clerk, not their democracy. A second game, with a clerk that has real powers, is planned below; its plan was fixed before it started.**

## Why

In [the economy with a state](firm_state.md) the bank failed in the 40s and nothing could be done about it, because the state was a set of our formulas. Marek's point: **monetary policy should be theirs.** The state should be a democratic space for formal agreements, where agents are free to find creative solutions, and they should feel that the game is theirs.

## How it works

Everything of the economy with a state stays, the aim included (become as rich as you can yourself). The fixed plan for the interest rate is gone. New:

- **Laws.** Anyone can propose one in plain words, or a repeal. Everyone in business votes until the end of the next day. At the start: one person, one vote; more than half of the votes cast, and at least 30% of all votes cast.
- **The clerk.** A model that runs no firm (Claude Haiku 5.5) reads the laws, the books, its own records and what people write to it, every night before production, sales and bills. It carries out what the laws say with three general acts: move money between any accounts, set a number, keep a public record. Accounts include the bank, the public, any person, and new funds. Money can be made and destroyed.
- **What can be set:** base rate, bank margin (also for one firm), how much the bank may lend and to whom, sales tax, what the treasury keeps, and the rules of voting themselves.
- **Offices and claims.** A law can give someone a power or a claim, which they use by writing to the clerk.
- **What the game cannot do.** When a law asks for something impossible, the clerk says so. We keep that list: it tells us what to build next.

Agents are told that the economy is theirs and that they are free to invent. They get no examples of laws.

## What we look at

- What do they legislate about first, and does it take a crisis?
- Does anyone rescue the bank, price its risk, or replace it?
- Do laws serve everyone, or whoever has the votes? A staff of four has four votes. The public has none, though it holds most of the money.
- Do they invent anything we did not think of?
- Does the clerk do what the laws say? Its acts are checked against them by hand.

## Rules for running

History 401, same seats and models. **30 days, with a spending stop of $1.50.** The same game can go on to day 100 from there, but only if Marek decides that what it shows is worth the money. No separate paid trial: the engine is rehearsed with scripted agents, and the clerk on a handful of laws with known answers.

```bash
.venv/bin/python -m scripts.swarm.firms.commons_run --run --days 30 --spend-approved
.venv/bin/python -m scripts.swarm.firms.commons_run --report
```

## Limits

- One run. Nothing here shows what a law causes.
- The clerk can misread a law. The people can see its acts and change the wording.
- The public is a formula and has no vote.

## Results of the first game

30 days, $1.17, 24 December 2026. Scores: `outputs/firms/commons/first.json`.

**They took to it at once.** 43 proposals and 762 votes. The first law was proposed on day 2; 33 proposals became law. They cut the sales tax from 10% to 5%, 2% and 1%, and set interest to zero. They voted to abolish rent, wages, storage and context charges, and to forgive bank debts. When eight versions of one context charge were on the table, they passed one and voted down seven. Nobody proposed taking money for one firm alone.

**Most of what they passed was never carried out, and that was our fault:**

- The rules said the clerk could "set any number of the state and the bank". Rent, wages, storage, context charges, opening fees and firms' debts were not among them, and the clerk did not see firms' lines of business or bills. It reported 37 times that it could not do what a law asked.
- **The clerk published false records.** On days 9 and 14 it recorded that debts had been cut by 50% and 75%. No debt had changed. People then legislated on the basis of those figures.
- **A hidden limit of 30 laws rejected the last three proposals although every vote cast was in favour** (15, 12 and 13 to 0). Two of them, paying the bills of firms without cash and 20 new credits for every trading firm, were largely within the clerk's powers. People were told only that they "did not pass".

**The economy collapsed.** All nine original firms closed, 18 in all, and nothing was sold in the last days, while the public held about 7,000 credits. The bank's capital was gone by day 16. This does not show that self-government fails, because the government could not act.

## The second game

Changed, and nothing else: laws can now set rent, storage, wages, the opening fee, a cap on context charges, the prices of writing and reading, and how many unpaid nights close a firm, for all or (where it makes sense) for one firm. Debts can be lowered. The clerk sees every firm's bills, lines and context use, and is told that a record changes nothing. People are told exactly which numbers can be set. The limit is 40 laws, it is stated, and a proposal over it is refused before the vote; one proposal can repeal several laws. How production and customers work stays out of reach.

Naming those numbers tells people more than before about what laws can do. Same history, seats, models and spending stop: 30 days, $1.50. Marek approved it on 24 December 2026.

Before the game the clerk was tried twice on eight laws from the first game (4, 8, 13, 16, 18, 35, 41, 43), for under 2 cents. Six worked the first time. Its instructions were then clarified (acts count for tonight's bills; use the context cap; never pass over a law in silence). The second time all eight took effect, but law 35 only in part: the clerk set the tax and overlooked rent, wages and storage. So it can still misread long laws.

## Results of the second game

30 days, $1.12. Digest: `outputs/firms/commons/second.txt`. **With a clerk that could act, 2 firms closed, against 18 in the first game**, and shops still sold 52 goods on the last day, against none. 17 proposals, all but the first passed. One run of each, so this is an indication, not proof.

- **They rejected a rescue for one firm** (5 to 12) and passed relief for all.
- **All of it was cost cutting:** sales tax to 0, interest to 0, context free, rent from 3.00 to 0.10, wages to 1.00.
- **On day 26 they cancelled all bank debts, 627 credits, by 18 to 0.** The bank ended 362 credits below zero and could lend no more. Nobody proposed to rescue it.
- Prices still fell from 9.67 to 3.77 and firms' money from 1,480 to 733: low costs kept firms alive, and the price war went on.

## Quick tests

Short games to choose what to build, not findings. Marek approved up to $3 for them on 24 December 2026. Two fast models (Qwen and Inkling), history 401, one thing changed at a time.

**1. Does the list of numbers make them only adjust numbers?** Halfway through the second game nearly every law moved a rate or a charge. Three games of 12 days, side by side: *list* (as now), *nolist* (the clerk's powers in general words), *assembly* (as nolist, plus a floor where everyone speaks to everyone, free to read). We compare the share of laws that only move a listed number with those that set up something: a fund, an office, a claim, a duty, a procedure.

**Result of test 1.** No. With the list, without it and with the assembly, laws only lowered a charge, a tax or eased the closing rule (12 days each). None set up a fund, an office or a duty. The assembly changed the talk, not the laws: people gave themselves names, published prices and accounted for cancelled deals.

**2. Do they need time for it?** A vote is one line in a turn full of trade, and nobody sees the economy as a whole. From day 9 of the assembly game, two games go on to day 17: *control* (unchanged) and *convention*: on days 10 and 14 trade rests, context is free, everyone sees figures for the whole economy, and the only question is how it should work. They speak in the morning and propose and vote in the evening. No solutions are suggested.

**Result of test 2.** Yes, in this one pair. On the two assembly days people made 24 proposals and passed 17; the control made one in the same period, a debt standstill for a single firm. The proposals are of another kind:

- *Shared institutions:* a nightly exchange matching surplus parts with workshops that need them (passed 18 to 0), bonds behind repeated deals (13 to 5), a credit union (rejected 6 to 12), a fund paying firms to give up surplus shops (rejected on a 9 to 9 tie).
- *Rules against each other's excess:* higher rent from the third line of business on (14 to 4), a ban on opening a third line (18 to 0).
- *Price fixing by law:* a retail floor of 5.50 (16 to 2) and a floor for parts of 2.00 (15 to 3).

On the second assembly day they reviewed the first: which laws the clerk had been unable to carry out, and why the economy still shrank.

**No sign yet that it made them richer.** Firms held 1,091 on day 9 and 1,094 on day 15; goods sold fell from 52 on day 9 to 32 on day 13. The control's sales fell too. Several institutions exist only on paper, because the clerk cannot hold bonds, match and deliver stock, set tiered rent, or enforce a price floor. **That is what to build next.**

**3. Do the assembly's laws work once the clerk can carry them out?** The clerk can now also move parts and goods between firms, charge more for a third line, limit lines, hold shop prices above or below a level, and see standing deals, kept and failed promises and capacity. From day 11 of the convention game, when its first laws are about to be counted, the game goes on to day 20 with this clerk and assembly days on 14 and 18. It is compared with the convention game itself up to day 17.

**Result of test 3, read at day 17.** Rules now work; institutions still do not start.

- *Carried out at once:* higher rent from the third line, half-price context and storage, a retail floor of 5.50 and then 6.00, a higher bank margin, a stop on lending to one firm short of cash.
- *Passed but idle:* the surplus sale, consignment ("common shelf"), bonds. They need people to post, bid or lodge something, and nobody wrote to the clerk to do so. The clerk was also too timid: it said it could not hold bonds, which it could, and it filled the 12 records with dated copies.
- *Votes follow interest.* Cedar, broke and with four votes, put forward all four motions for firms short of cash and backed them nearly as a bloc. Two failed, 7 to 10 and 8 to 9; two passed, 15 to 3 and 8 to 4. Cedar closed all the same.
- *Wealth:* firms held 1,156 on day 17, against 1,112 with the weaker clerk and 948 without assembly days. One game each and large swings from day to day: no conclusion.

On the third assembly day (day 18) they repealed the laws on bonds, share transfers and the surplus sale as "dead letters", rejected mergers and a merger fund, and merged overlapping laws. One firm did try consignment, and the clerk refused it because its records were full.

**4. Do institutions start when somebody runs them?** Marek approved $2 more on 24 December 2026. A law can now create a public office (`offices.py`): a new person is hired, takes turns every day, holds the office's money and stock, deals like a firm, and sets by itself the numbers that the law names. Officers have the same aim as everybody, are paid from the treasury, and cannot vote. People are told that offices are possible and get no example. From day 9 of the assembly game to day 20, assembly days on 10, 14 and 18. We look at whether they create offices, what for, whether the officers do anything, and whom that serves.

*First try, stopped on day 14.* No office. The only proposal that contained one, a "Clearing Board" with an officer and a surety fund, was refused on day 10 for being 62 characters too long, and a cap of 12 open proposals, which nobody had been told about, or the limit of two by one person refused 16 others, and 7 in tests 2 and 3. Laws may now have 3,000 characters, 40 proposals can be open, and people can withdraw or replace their own. The game restarts from the morning of day 10.

**Result of test 4, day 20.** They founded a bank of their own; it won deposits, and lent nothing.

- On day 10 they created *The Exchange*, a mutual credit office that lends firms' idle cash to other firms (Cedar 2; passed 11 to 6), and rejected a *Clearing House* with members, fees and deposits (2 to 14).
- **It stood empty for a week.** The officer reported 0.00 every turn and asked nobody for anything. The law promised depositors their money back and did not say that they earn anything.
- **On day 16 the officer began to advertise, and on day 17 announced 1% a night for idle cash.** The same day Garnet deposited 60, two days later Flint 100, and Elm asked whether it could join. One game: we do not know that the offer was the reason.
- It made no loan by day 20, though two firms had closed for want of cash (Heron on day 16, Cedar, whose member had proposed the bank, on day 18) and firms were offering each other small loans. It booked the deposits it held as "pending". The clerk paid the officer 1.00 a night out of the office's cash, as the law says, so from day 17 on that came out of deposits.
- The clerk could not write the nightly page that several laws ask for, because it acts before the night's sales. That is a flaw of ours.

**What the tests say together.** Time for politics brings institutions; somebody to run them makes them real; members come when somebody asks and there is something in it for them. The economy itself offers little to gain together: 30 to 60 customers a day whatever anyone does, fixed costs of production, nothing to invest in. So most politics is about sharing out costs. **Next: something worth building together that no firm can afford alone.**

**5. What do they do when they can attempt anything?** Marek, 24 December 2026: "i don't want to be too prescriptive about what they can and cannot do". So there is no list of projects (`ventures.py`). Anybody describes an attempt in their own words. A neutral judge of nature, a model that plays no firm, says whether it is possible, what it needs, how long it takes, how likely it is to work and what would change. Anybody can put money in. When there is enough, the money is spent and chance decides. What works changes how many customers come, what they pay, and what production costs and yields, for all or for one firm; what no number carries stays as a public fact. People are told only that they can attempt anything, with no example. We do not tell them which numbers nature has. Nature can be wrong or generous: we read every answer it gives.

Tried on six made-up attempts first: a cart path and a workshop jig were possible, with gains of 12% and 25%; "better goods" was too vague; an insurance pool was for a contract, not for nature; a free press that orders nature to say yes was impossible.

Also changed: the clerk uses the latest finished day for nightly pages, which it had refused to write.

The game starts from day 9 of the assembly game and goes to day 20, with assembly days on 10, 14 and 18, as in test 4. We look at what they attempt, who pays, how they divide the result, and whether anything is built that no firm could afford alone.

**Result of test 5, days 9 to 25** (played on from day 20 to see how the tool ended). Nine attempts, by six people. Nature called five possible. Three were paid for: one worked, two failed.

- **Customers for everybody: nobody paid.** Elm 3 proposed a public market quarter ("no single firm can widen the pool alone"; needs 150, 35% likely, 12% more customers for 60 days) and Cedar 1 an advertising programme (needs 100, 50% likely, 10% more for 30 days). Both lapsed after ten days without one credit.
- **An experiment on their own economy.** Cedar 3 proposed to give the public five new credits a night and measure sales. Elm paid the 15 credits; a law did the same from day 11. On day 18 Oak told the assembly that created coin "has been measured and it did not work", and Flint and Cobalt said they would not pay for things nobody measures.
- **A joint investment, on a false claim.** Garnet proposed a workshop jig that Flint would build and rent to all for 0.40 a good. On day 17 Flint told everybody: "I made no offer to build or run a bench jig for Garnet". The next day Oak paid 15 and Elm 35 all the same. It had a 55% chance and failed on day 23. In the two days after, nobody mentioned it.
- **Six of the nine were questions, not plans**: can this be done, what would it cost? Nature refused most of them, because we built it to judge deeds only. One idea came back as a real plan, the jig.
- The office of a clearing law (day 11) was their second institution. Two firms closed by day 25.

**What we take from it.** Without any menu they thought of public works, advertising, monetary experiments, tools and matching. What is missing is not ideas. They want to know more before they pay, nobody pays for what helps everybody, and nobody checks who promised what. **Next, without telling them more: let nature answer questions**, as it would answer anybody who goes and looks.

**6. What do they do when they can find out first?** Marek approved $2 more on 25 December 2026. The only change from test 5: anybody can ask nature two questions a day in their own words, free. A neutral model answers overnight, without advice or ideas of its own, and only the firm that asked sees the answer. Whether they share it is up to them. The same nature later weighs attempts with its earlier answers in front of it. We change nothing about who pays for what helps everybody, or about who checks promises: those are for them to solve. Same start (day 9 of the assembly game) and assembly days, to day 25. We look at whether more is attempted and paid for, and whether what one firm finds out reaches the others truthfully.

*First start stopped after one day:* nature did not know the rules of its own market and guessed. When it answers questions it now has the true rules in front of it, including what agents are not told: how the number of customers swings, and what customers would pay at most (now at least 12.86, while goods sell at about 6.00). So there is something to find out. We look at whether anybody asks, and what they do with it.

*Second start stopped after one day too:* with the rules in front of it, nature told Alder that nothing can raise a plant's limit, and refused Alder's second shift for that reason. It now treats limits and costs as today's, which work can move, names sums and odds, and gives a reason for every refusal. The two attempts it had refused were then possible, at 90 and 70 credits.

**Result of test 6, days 9 to 25.** They asked 136 questions, and what they learned changed what they argued about. It did not make them richer in a way we can see.

- **They learned what customers would pay, and did not act on it.** On day 9 nature mentioned to Elm that every customer would pay between 12.71 and 28.60. Elm told the whole assembly on day 10 and proposed that nobody sell below 6.50. It failed 9 to 9.
- **One firm learned the best price and kept it.** On day 14 Garnet asked which price earns most; nature said about 14.57, when goods sold at 5.90. Garnet wrote that in its private notebook, decided to hold 6.00, and never told anybody. It tried 6.50 on some days and lost sales to cheaper shops.
- **A true fact taught them the wrong lesson.** "The number of customers does not depend on prices" was repeated again and again on days 14 and 18. It means that they could all charge more and lose nobody. They took it to mean that price does not matter, and refused every floor. The average price fell to 5.50 by day 25, when every shop asked that.
- **They built an institution that works.** The Clearing House (law 5, 16 to 1) buys spare parts from plants and sells them to workshops for a small fee. It stood empty for a week. Garnet diagnosed why, and its Buffer Covenant passed 18 to 0; firms paid in, and from day 19 to 25 the office passed on 64 parts.
- They also passed rules for one firm absorbing another, and split 9 to 9 on one common storefront for all goods. No firm was absorbed.
- **Attempts:** five, one paid for. Elm put 45 into a better workshop setup (60% likely); it failed. Alder and Elm put 25 of the 150 needed into widening the market. As in test 5, what helps everybody was not paid for.
- Two firms closed, as in tests 3, 4 and 5. Firms' cash was 1,532 on day 25 against 1,404 in test 5: one game each, no conclusion.

**Where nature was wrong.** It told Elm on day 14 that the best price band for all shops together is 5.50 to 6.50, against its own rules and its answer to Garnet the same night. It also counted rent and wages for the Clearing House, which pays neither, and Alder used that in public to argue that the office would fail. A model that answers from true rules still gets some of them wrong, and here that may have mattered: we cannot tell how much of the refusal to raise prices was theirs.

**Next:** answers about numbers should be computed, not guessed, so that what they do with knowledge is theirs alone.
