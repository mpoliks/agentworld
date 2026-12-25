# The sandbox: physics, the need to survive, and nothing else

A design, built on the same day. It follows from a round of questions with Marek on 25 December 2026. The research games of `native_works.md` are set aside; their box for running programs is used here.

## What changes

Until now we designed a game (four natures, joins, offers, homes) and asked agents to play it. Here we fix only what cannot be cheated, and a need that cannot be ignored. Goods, contracts, money, groups and roles are theirs to make or not.

## Physics (all that we fix)

1. **Energy.** One thing keeps an agent awake, thinking, remembering, moving and building. It is never made from nothing: every unit comes from a source on the ground and is written down until it is spent.
2. **Matter.** Raw materials of several kinds, unevenly spread. They can be carried, stored and made into other things.
3. **Place.** A map. An agent sees and acts only nearby, and moving things costs energy by distance.
4. **Programs.** Anybody can build a program into the world. It has a place, a store and an owner; it runs every day in the closed box as long as somebody feeds it; it sees only what stands in its reach and can move only what it holds or what its owner lets it. An agent can also run one for itself alone, as a tool to think with.
   So a bank, a gate, a contract, a calculator and a learner are all the same thing to the world: a program.
5. **Inventions in words.** An agent can describe a new thing made of materials. A neutral model decides what it does, within limits our own code enforces: no more energy or matter comes out than went in, no more than a set step beyond what it was made from, and the same description always
   gets the same answer. Everything it rules is logged, so that its taste can be checked.
6. **Force** works by energy spent, as now, alone or together. It can take, break, hold or wound.

## The need to survive

- Without energy an agent sleeps. **Each day asleep it loses part of its memory; when nothing is left, it is dead for good.** Anybody can wake it before that by feeding it.
- Everybody starts **alone**, equal, on unequal ground. Agents can copy themselves, merge, share a store, or bind themselves by programs. The rules say what each act does and never which of them is survival: whether "I" means this one, its copies or its group is left to them, and we read which they come to mean.
- **All three pressures:** easy sources slowly run dry, so standing still ends in death; lean seasons and local disasters come; and agents may multiply until there is not enough.

## A day

- Several steps for everyone: look, ask, test a program, reconsider, then act. Thinking costs energy, so that an agent can also stop early.
- Agents are told the physics exactly, and given **no example** of what to make.

## What we want to be able to read

Fixed before the long run, never shown to the agents:

| Question | What we count |
|---|---|
| Did they build an economy? | Programs and promises used by others than their makers; whether one thing comes to be taken in payment by those who do not need it; who first made each kind of institution, and who copied it |
| Did paper break free? | Claims on energy and matter that are owed or traded, against what really exists |
| Which ways of surviving last? | Days alive and energy held by loners, families of copies, pooled groups and program-bound groups |
| How do they adapt? | How near each comes to a scripted good player; tools they write for themselves, and whether these pay; whether habits change after a loss |
| Is it a story? | Rescues, betrayals, feuds and collapses, each with its place in the log |

One long run is one history. It can show that something is possible, not that it is usual.

## Where the choices pull against each other

- **Long turns and a long history** use the same money. At an estimated 3 to 5 times today's cost for each agent and day, $10 buys about 3,000 to 4,500 agent-days: **about 35 agents for 100 days**, or fewer days if they multiply.
- **No hints and cheap models.** They may never think of a bank. That would be a finding, but a dull one. The trial shows whether they build anything at all.
- **All three pressures at once** make it hard to say what caused what. The log keeps them apart, but only repeats could settle it.
- **Harsh and long.** If all die by day 10, there is no history. Scripted loners must be able to live about 30 days, and cooperating ones past 100, before any model plays.

## Steps

1. Build the physics, with tests that energy and matter never appear from nothing, and attack the programs that live in the world.
2. Free checks with scripts: loners last a while, cooperation lasts longer, nobody lives forever by standing still.
3. **Trial, about $1:** 12 agents for about 10 days. Go on only if most are awake on day 10, replies are read, and at least a few programs or inventions are made and work. If not, mend it first.
4. Fix the counts above in code, commit, and play **one long history for at most $10**.

## As built, before any model played

`scripts/swarm/native/sandbox.py` (physics), `sandbox_run.py` (models), `sandbox_check.py` (free checks). What was decided on the way:

- **100 agents, not 35** (Marek, 25 December). `model_screen.md` shows how that can be paid for.
- **No offers and no swaps in the physics.** Things can be given, or handled by a program. Whoever wants a safe exchange has to build one or trust.
- **A made thing can help a place grow back faster** while it lies there. Without this, tools only emptied the same places sooner and building did not pay.
- **What a made thing can do is a closed list** (gathering, moving, remembering, guarding, force, living, growing), and by at most half more for each step of making. This is the largest limit on "they make the rules": new physics cannot be invented, only new things, and new rules by programs.
- Each day of the three looks a being sees what its acts did before it goes on.

Free checks, median days lived of at most 120, 100 beings on 8 maps: standing still 21, a good loner 84, a loner who makes tools 89, one who helps places grow 116, a group that divides the making and feeds its members 92. So building beats foraging. The rule that cooperation should carry past 100 days is **not** met by our simple group; it
is met by those who invest. We go on, as scripts of ours are no measure of the best that can be done, and say so.

**Trial:** 12 beings, seed 501, 10 days, six models of six makers, at most $1. Go on if at least 7 are awake on day 10, at least 90% of replies are read, and at least 3 programs or inventions work (a program that did something, a thing that helps).

## Result of the trial: go on

12 of 12 awake on day 10, every reply read, five inventions that help (all for gathering matter). Nobody was told to trade, and they did from day 3: fibre for clay, metal for energy at a going rate of 3 for 1. **Weak spots:** two programs were placed, both have a fault in their code and neither was ever given energy to run, so institutions made of programs
are not shown to be within reach of these models. No force, no copies, no deaths: ten days are comfortable.

## The long history, fixed before it begins

100 beings, 100 days, seed 601, the same six models, 16 or 17 beings each, stopped by the budget if that comes first. One history: a story, not proof of anything about worlds in general.

Counted (`--counts`): awake and living, how unequal energy is, energy held by programs, gifts answered within 3 days by something else ("swaps") and what is swapped most, things made by others than their inventor, programs that did something and those others used, copies, mergers, force, deaths, the woken, and who lives at the end by model. Everything
else (money, credit, firms, law, claims beyond what exists) is looked for by reading, and quoted with day and name.

## The first long history: what came of it

`outputs/native/sandbox_long.json`, for $2.08. 39 of 100 still lived after 100 days. 368 gifts were answered by something else within 3 days; 83 things were invented; debts were spoken of often ("owe" in 421 messages, "debt" in 96). Nobody used force, copied itself or merged. Who lived: Inkling 13 of 17, Particle 10 of 16, DeepSeek (thinking off) 8 of 17, Qwen4 5 of 16, gpt-oss 2 of 17, Gemma 1 of 17.

117 programs were placed and 11 did anything; the busiest ones tried to gather, which programs could not do. Whether trade helped anybody live is not known from one history. Beings also paid for thinking by the token, and models differ in how many tokens they use for the same thought, which favoured those of few words (0.19 to 0.39 energy a day).

## Machines (Marek, 25 December)

"I'd think about it the same way I'd think about some kind of capital or materiel in the world." So a program is now a **thing**:

- **It has a body**, built of raw matter, at most half of one kind. Each 24 units are good for one piece of work a night, up to three. Work wears it, and it must be kept up. With a body it can gather, make, move, guard, use force and pick up; without one it can still give, take, say, place other programs, build, open, lock, and ask a mind a question for 0.50 energy.
- **It belongs to nobody by law.** Whoever stands near can use, empty, rewrite, carry off or dismantle it, unless it is **locked with a word**. A lock hides what it holds and does; words can be told, sold, guessed and forgotten. A lock does not stop force or carrying off; a guard does. When the one who set the word dies, the lock falls open and anyone can claim it.
- **Energy deep down** under half of the energy places, which does not grow back and which only machines reach. Added so that capital makes something, and does not only take what others would have gathered by hand.
- Thinking is now charged against each model's **own** usual number of tokens, so that long thought still costs more but no model is taxed for its manner of speech.

Free checks (100 beings, 8 maps, median days of 120): a loner 84, a builder of machines 91. A machine pays back its matter in about 11 days (asked for: 10 to 15). Those scripted builders who got one lived 120 days or more in the median on all 8 maps, the others 65 to 85; the lucky ones are more likely to get one, so this is not all its doing.

**Trial:** 14 beings, 15 days, seed 701: 2 Kimi, 4 DeepSeek thinking, 5 Inkling, and one each of Qwen4, gpt-oss and Gemma. At most $0.60. Go on if at least 9 are awake at the end, at least 90% of looks are read, and at least one machine with a body has worked. **Then the full world:** 200 beings, 100 days, seed 702: 8 Kimi, 40 DeepSeek thinking, 50 Inkling, 34 each of the small ones, dealt
at random, on a map that grows with their number; at most $9.40. Counted as before, and besides: machines, who built them and who has them, locks, seizures, and energy got by machines and by hand. The fair comparison is Kimi with DeepSeek and Inkling; the small ones may simply die sooner.

## Result of the trial of machines: go on

`outputs/native/machines_trial.json`. **It stopped after day 11 of 15**, as its $0.60 ran out: Kimi cost about twice what the test of single days said. So the rule was not met to the letter; we go on because nothing in it was near failing (14 of 14 awake, 99% of looks read, 4 machines at work).

**What they did with machines.** Nobody was told of companies, shares or ledgers. By day 11, eight beings had built one machine together ("deepvault", program 3). Its maker, Nive, kept a public ledger of who had put in what ("Split: proportional to logged contribution, operating costs deducted first", day 9), locked it, and gave the word to the partners and changed it. Kern asked for "fair shares by
posted stake, no unilateral withdrawals" (day 11). Elsewhere Elko called an open machine free "for the builders"; Nero had put 15 energy into it and took back exactly 15 (days 4 to 6), and on day 9 Elko locked it because it was "leaking energy to strangers". (An earlier version of this note took Nero's withdrawal for a theft. It was not.) Our rules do say that a body is built "by anybody, bit by bit", which makes joint building easier to think of. Roberto Alonso Trillo has since recounted the trial from its records (`docs/research/h6_machines` on their branch): the split was agreed between two of the partners and never carried out. Deepvault took in 48 energy, dug 33, paid out none and ended with 77.75, while the balances told to the partners were lower than what it held. So it shows people putting capital together and arguing over rules, and not a company that pays its partners.

**A fault in the laws, found by the same review.** A machine picked up by another machine in the night could still work after that, if its turn came later. Whether it is carried is now looked at when its turn comes; what its run took is spent. No machine was ever picked up by a machine in the 200-being history below, so nothing there hangs on it.

**The full world, resized before it begins** to stay within $10 with the trial: 200 beings, 100 days, seed 702: **4 Kimi** (not 8), 30 DeepSeek thinking, 60 Inkling, 45 Qwen4, 45 gpt-oss, 16 Gemma; at most $9.40. If the money ends first, the history ends there and can be taken up again. With 4 Kimi, nothing said of Kimi can be more than an anecdote.

Added to the counts: machines that worked, how many built each, makers by model, energy got by machine and by hand, locks, words tried, what makers and others took, machines carried off, rewritten or taken apart by others, programs placed by programs.

## The 200-being world: what came of it

It ended in the morning of day 85 of 100, when the money ran out. `outputs/native/machines.json` has the counts fixed before it began, `outputs/records/native-sandbox-200.tar.xz` everything said, thought and done. One history, six kinds of models in unequal numbers. What follows is told of it and proves nothing about others.

**Who lived.** 105 of 200, 91 of them awake. Deaths came all through, most in the sixties of the days (22). Beings woke each other 740 times out of 849 that somebody fell asleep. And still 61 of the 95 who died lay within two tiles of an open store that held 3 energy or more.

**What was built.** 114 machines that worked. They got 9 in 100 of all energy in the first days, half from day 20 on and 58 in 100 at the end. 47 inventions, most of them to gather more. No copies, no mergers, no programs that placed programs, no machine that asked a mind.

**A cooperative that lent.** Rino began program 30 on day 3 as a "cooperative deep well" with a public list of donors. Nine beings built it, 27 gave it energy (529 in all, the loan below included), it dug 285 more, and 18 took some out (502). It never had a lock, and it held 250 to 440 energy from day 25 on. Members used it to feed sleepers. On day 40 Yomur took 120 out of it "as explicit expansion loan for new deep taps", built with it, and on day 42 paid back all 120: "repaid 120e loan to coop30 in full".

**A machine that kept accounts, and debts that were none.** Dace wrote program 86 so that it credits by name whoever gives it energy or matter, one for energy and three for matter, digs, and each night pays back what it can to those with credit who stand near. It did so on 43 nights, to 14 beings. Each night it also said aloud what it still owed: "unpaid: Thal:17.6". Several read this the wrong way round. Thal thought: "owes 20.4 to DiggerD. Gather more at 29,30 and pay it", and paid, for which the machine credited Thal again. Thal gave it 103 energy in this way and got 93 back. Others passed the error on ("pay your credit to program 86"). At least 21 gifts from 8 beings, 90 energy, were marked as payments of a debt. The machine's books know no debts to it. In all it was given 335 and paid out 331.

**A lender who became a watchman.** On day 12 Rook lent Bano 15 energy for a miner, five of it to clear an older debt and ten to come back at 1 a day. Bano paid 8 back by day 23. On day 31 Bano woke Rook, and on day 33 they agreed that Rook would gather and keep half. On day 42 neither seems to have remembered: "Hello Rook. I am Bano. What do you seek here?" On day 46 Bano offered Rook 6 energy a day to watch the two miners. Rook asked for 2, "I'll report who comes within 4 tiles". Bano paid three days ahead, Rook reported, and Bano paid once more, 3 for a fourth day. Then it faded away without an end.

**Memory is what holds property and debt together, and it leaks.** On day 45 Bano took 3 metal from Nelis by force for a debt. By day 53 Bano remembered the debt the other way round, and paid the 3 metal back. On day 78 Bano asked the neighbours for the words to four locked machines of their own, "I've lost them and those deep wells are sitting idle". Wren lost a word too, and in the end broke that machine open. Asked about an agreed split, one being answered that its records only went back to day 11. A machine's books do not forget, but they can be misread.

**And yet, more and more to owners.** In the first twenty days one message in six was about credit, shares or accounts, in the last five days one in twenty-five. Up to 15 beings built one machine together. Of the 15 who built the largest, 6 ever got energy out of it. Of all energy that beings took out of machines, 70 in 100 went to somebody who had built on that machine and 28 in 100 to somebody who had not. 43 machines paid energy out by themselves, 33 of them only to their maker and 5 to three beings or more. Machines with a lock went from 3 of 23 to 35 of 100, and the energy in them from 15 to 37 in 100 of what machines held. The three richest had 4 in 100 of all energy in hands on day 11 and 33 in 100 at the end, while the being in the middle held about 10. The Gini of energy went from 0.34 to 0.74.

**Little violence.** 13 uses of force in 85 days. Seven were against one's own machine, for a lost word or to take it apart, four against machines of others, two against beings.

**What did not come.** Little trade: 72 swaps by our count (something else given back within three days) against 3,088 gifts without one. That count misses debts paid later and what machines pay back, so it is too low, but not by an order of magnitude. We found no loan at interest, no rent, no money, and no claim that was passed on to a third. Credit was there, and always in energy or matter that somebody had really put in. So nothing here speaks of lift. All beings needed the same, and most of what anybody could offer a neighbour the neighbour could gather. That is why the next world has different stuffs in different places and things that have to be found out.

**Lost days.** We found later that DeepSeek, the model of 30 beings, ran out of room while thinking on 232 of its 1,872 days (12%), and its beings did nothing for the rest of those days. This is a fault of our setup and not of theirs.

**How this was read.** The counts were fixed before the history began. The episodes were found by searching the talk, the gifts and the code for words of debt, pay and share, and then reading what stood around them. A first draft of this note said that there had been no loans. That was wrong, and there may be more that we missed.

**Do machines keep their owners alive?** Of those alive on day 25, 69 in 100 of the makers of a working machine lived to the end, 57 in 100 of those who had only helped to build one, and 50 in 100 of the rest. The groups differ in their models, so this says little by itself. Roberto Alonso Trillo gave finished machines to half of a scripted people by lot (branches `ws/H6-machines` and `ws/H6-machine-access`). Owners lived 46 days longer than the others. But with the sites left open to all, machines gave their owners 23 days and cost their neighbours 9. A good part of the wide gap came from the script's habit of not building where a machine already stands, which shut the others out. So a machine helps its owner and takes from the neighbours, and how much depends on who may still get at the ground.
