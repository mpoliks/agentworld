# Deep physics: laws and stuff, and everything else is theirs

Built up to the free checks: the stuff (`scripts/swarm/native/matter.py`), the world (`deep.py`) and scripted peoples (`deep_check.py`). No model has played it yet. It follows from what the sandbox (`sandbox.md`) got wrong, and from Marek: the machines should be the agents' own inventions, the lock too, and the tree of skills should be written by those who climb it.

## What was wrong

The sandbox gave agents a machine, a lock, a guard and a verb called "gather". It let them invent anything in words and then turned each invention into a bonus on one of eight activities. By day 45 of the 200-agent world 25 of 31 inventions only helped gathering. We had written the skill tree, and it was one level deep.

## The rule for this design

The engine may contain laws, stuff and hands. It may not contain anything with a purpose. If a word names what something is *for* (machine, lock, tool, wall, money, mine, weapon), it must not be in the engine.

## The laws

**Stuff.** Everything is made of stuff, the ground included. Every stuff has eight measurable properties: how hard and tough it is, what heat it stands and what heat it gives, how well it carries energy, keeps energy and turns it into motion, and how long a text it can follow. Raw stuffs are made up, new in every world, and lie in different regions and depths. Nobody can know them from training.

**Working stuff.** Any stuffs can be put together, in any shares, at any heat a fire and a vessel allow. What comes out follows one hidden law, the same for raw and made stuff. There is no list of recipes. Whoever tries, finds out.

**Things.** A thing is parts joined together. A part is some stuff, an amount and a plain shape: lump, edge, rod, thread, sheet or vessel. What a thing does is worked out from its parts. An edge cuts what is softer than itself, whether ground, a vessel or somebody's store. Energy runs along what carries it, and leaks. What moves drives what it is joined to. A part that can follow a text runs a program, and the program can only move the parts it is joined to.

**Hands.** Carry, put down, join, part, strike, heat, mark, speak, look closely. That is all a being can do.

**Seeing and copying.** Whoever stands beside a thing sees its parts and shapes. How the stuff was made cannot be seen. So a design spreads by being looked at, and a process can be a secret.

**Conservation.** Energy and matter are counted every night. No model judges anything.

## What this should make possible, without our naming it

For us, not for the agents, who are told the laws only.

- **Mining.** The ground is stuff: it can be cut, cracked by heat or melted. Agents propose their own way, and it works or it doesn't.
- **Locks.** No owner, no access, no password in the engine. Energy lies in a closed vessel. To get it, open the lid, or cut through. A lid can be moved by a program. Anybody who can get at the program can read it, so a plain password in it is no secret. And the world does not vouch for who sent a message. Someone who wants a real lock must think of a harder casing, a guard, a trusted keeper, or a hash or signature, which Python allows.
- **War, walls, roads, vehicles, pipes, writing, kilns.** Each is some arrangement of parts. We do not know which will be found.

## Spoiling and monetary policy

A flat rate at which energy spoils would be a policy: the same negative interest on everybody's wealth, set by us for ever. So there is no such rate. Energy leaks out of whatever holds it, as fast as that stuff lets it, and better stuff leaks less. That is physics, and agents can improve on it.

Policy begins when somebody issues claims: how many, against what, at what interest, redeemable when. If a claim keeps better than energy does, people may prefer the claim, and then its issuer has real power, and can be run on. Gesell wanted money to rust as goods do, and Keynes thought the idea sound but expected people to flee to other stores of value. Here both can happen. There is no bank unless they make one.

## The map

Larger, with many more beings, and with regions that differ in stuff. The ground lies in layers, each harder than the last, with other stuffs and more energy further down. To get deeper takes harder edges, which take hotter fires, which take better fuel and vessels. These are the ages of the world, and nobody has written them down.

## First check, without models: does a tree grow?

24 worlds, 5,000 tries in each, by scripted tinkerers who try things blindly.

| | reached the deepest layer | median steps behind the best tool |
|---|---|---|
| only ever works raw stuff | 0 of 24 | 1 |
| builds on what it made | 19 of 24 | 14 |
| varies what worked | 19 of 24 | 8.5 |

- Those who build on what they made open the layers one after another: at a median of 16, 68, 274, 889 and 2,495 tries, among the worlds where each layer was opened.
- Five separate peoples in the same world had the same raw stuffs behind their best tool in 2 of 240 pairs. Long histories have many ingredients, so this measure makes difference easy.
- 5 of 24 worlds were not finished by either way of building. Some worlds are hard, and we should not pick the easy ones after seeing results.

This shows that the law can carry a deep tree. It does not show that language models can climb it.

## Second check, without models: can things be made of parts?

Yes. Each of these was put together by hand in `engine/tests/test_native_deep.py`, out of good stuffs no beginner would have, and works by its parts alone. Agents are told none of it.

- a digger that cuts the ground each night and stores the energy, and wears out
- a store under a sheet, which a program slides open when it hears a word. If the word stands plainly in the program, whoever stands beside it can read it. If only its hash does, they cannot. A harder edge cuts through either way
- a thing that walks, a thread that carries energy seven tiles with a loss, a sheet that holds off an edge, lumps nobody can pass, sheets that make a way easy
- a thing that builds another like itself, with its program

Of 1,500 things put together at random, half do nothing by themselves, and the rest fall into 31 different sets of abilities. Random acts by beings and things never created energy or matter in any of the runs.

## Third check, without models: can peoples live on the map?

Eight worlds, 40 beings each, 100 days, scripts that know the acts and not the hidden law. Shown is how many are alive at the end, world by world.

| | alive of 40 | worlds that dug into layer 1, 2, 3, 4, 5 |
|---|---|---|
| only live from springs | 22, 25, 20, 25, 22, 22, 28, 27 | 0, 0, 0, 0, 0 |
| tinker, each alone | 40, 40, 40, 40, 40, 13, 40, 40 | 7, 7, 4, 0, 0 |
| tinker and share what they learn | 40, 40, 40, 40, 40, 5, 40, 40 | 8, 8, 7, 1, 0 |

- Those who only live from springs dwindle from about day 60, as the springs do.
- Learning to work stuff pays, and sharing it opens deeper layers in more worlds. In the first world those who shared got 11,980 energy out of the ground and those who did not 7,361.
- One world of eight is hard: there, tinkerers did worse than those who left it alone. It stays in.
- **Changed after seeing results.** In the first runs scripts forgot their holes and nothing paid. We let them remember, gave them fuel and fire pots, made the layers thinner (8 to 18 units and not 12 to 30), the deeper ones quicker to cut, and energy in them likelier (one in two and not two in five). The numbers above come from after that, on the same eight worlds, so they show that the world can be lived in, not how it would do on others.
- The numbers are from the laws as they are since the second workshop was prepared, when small blends became little work. Before, they were much the same (alive at the end alone 40, 40, 40, 40, 39, 7, 40, 40 and sharing 40, 40, 40, 40, 40, 13, 40, 40).
- Scripts pay nothing for thinking and make no mistakes of form. Models will do worse.

### Result of the workshop

It failed two of its four questions, so the large world waits. Data: `outputs/native/deep_workshop.json`.

| question | needed | found | |
|---|---|---|---|
| Do they try? | 8 of 12 blend, 40 blends | 4 of 12, 15 blends | no |
| Do they build on what they made? | 25 in 100 blends, and harder than 19 | 27 in 100, but 16 at best | no |
| Do they put it to use? | 5 cuts with a made edge | 7, all with edges of raw stuff | yes |
| Can they manage? | 90 in 100 replies read, 8 awake | 97.5 in 100, all 12 awake | yes |

Nobody cut the second layer, no thing acted by itself, and nobody used a blend that somebody else had found first.

**They did work like a group of researchers.** On day 2 several had seen from the numbers that they needed an edge harder than 22, and that blending was the way to look for it. They announced tests, reported all eight numbers and asked each other for samples. One paid 10 energy ahead for a sample that never came. Another brought one for free, "for controlled blend tests".

**And they talked each other out of it.** One being blended two stuffs half and half at heat 18 (hardness 14), then two to one at the same heat (hardness 16). It wrote the second down as cold. On day 7 it told the others that heat had lowered the hardness. Two repeated that as settled, and from then on every blend was cold. In this world no single cold blend of two raw stuffs is ever harder than the harder of them. On day 9 one summed up that these stuffs would not do and a new raw one was needed.

That was reasonable from what they had, and wrong. No single blend of two of their three stuffs beats the hardest of them, at any share or heat. Blends of blends do, by far. They stopped too early:

- *Too few tries.* A blind tinkerer with their three stuffs, who also uses fuel, needs about 45 tries to beat the raw stuffs and 58 to reach the second layer. They made 15.
- *The same tries.* All were at heat 0 or 18, and most half and half. A tinkerer who does only that has not reached the second layer after 600 tries, more often than not.
- *Our wording.* Fuel can bring a fire there to 32. The rules say so in a way that several read as 19, the heat their vessel stands, so fuel looked useless and nobody went above 18. And of 194 refused acts, 39 were from trying to pick up stuff that had to be cut first and 35 from looking at what was in plain view.
- *A hard world.* In the two other worlds we measured, the tinkerer needs 9 and 14 tries to reach the second layer. We picked this seed without looking. A fourth raw stuff lay three tiles from the middle, and nobody cut it.
- *Trying is dear.* A blend takes a third of a day's work and a whole unit of stuff. Of 174 pieces of work 118 went to the springs, though nobody ever fell asleep. Another 186 were never used.

One small world, so this shows what can happen and not how often. Nine of the 15 blends were by one being, and all 15 by the same model.

**What we would change, before a second workshop.** Laws and wording only, no recipe: work in proportion to the weight, so that a small sample is cheap to try; say plainly how hot a fire gets; say what is loose and what must be cut; and choose the seed by a rule, with the free tinkerer, and not blindly. The four questions stay as they are. We do not correct what they believe, and we do not label their tests for them.

### The second workshop

Fixed before any model saw it. The first is kept as it was played, at commit `05a410a`.

What is different:

- **Work.** A blend of 1.00 or more takes a piece of work, and a smaller one that much less of a piece, down to 0.10 of stuff for a tenth of a piece. The fuel is a tenth of the weight at any size, as the rules always said and the engine did not do for small blends.
- **Wording.** How hot a fire gets, with an example in numbers. What each act costs. What is loose and what has to be cut out. That what is cut is in the hands already. How far one can still go today. To look at a being or the ground now gives an answer and not a refusal. Nothing is said of which heats, shares or stuffs are worth trying.
- **The world.** Seed 911. For 21 seeds a blind tinkerer with the stuffs on top around the start needed 6 to more than 400 tries for an edge that opens the second layer, and we take the middle one, where it needs 19. By the same measure one world in seven cannot be opened from near the start in 400 tries, which matters for the large world.
- **The models.** A sixth DeepSeek V4.1 in place of the one Kimi K3.1 Pro, which blended nothing and used most of the first budget.

The four questions and their numbers stay. The first, 40 blends, is easier to pass now that a sample is cheap, so the second and the count of those who take part tell more. The hardest raw stuff on top has hardness 11 here, and the second layer 22 as everywhere. Scripts from the same start made 63 and 74 blends, all twelve taking part, 71 and 59 in 100 of them with something made before, and reached hardness 67 alone and 35 sharing. Both cut the second layer (25 and 29 times).

With so much changed at once, a better result cannot be put down to any one change. It would only show that the world can now be played.

### Result of the second workshop

Again two of the four, though not the same two, so by the rule the large world still waits. Data: `outputs/native/deep_workshop_2.json`.

| question | needed | first | second | |
|---|---|---|---|---|
| Do they try? | 8 of 12 blend, 40 blends | 4 of 12, 15 | 5 of 12, 17 | no |
| Do they build on what they made? | 25 in 100 blends, and harder than anything on top | 27 in 100, 16 against 19 | 35 in 100, 31 against 11 | yes |
| Do they put it to use? | 5 cuts with a made edge | 7 | 1 | no |
| Can they manage? | 90 in 100 replies read, 8 awake | 97.5, all 12 | 94.9, all 12 | yes |

**One of them found the way.** Aldo blended two stuffs, then the blend with one of them, then blends with blends, at other heats and shares, and told all what came of it. On day 9, after five steps, that gave a stuff of hardness 31. Aldo joined it into an edge, and on day 10 it opened the second layer. Nobody had told them that this could be done, or how.

**What the others did meanwhile.**

- *They waited.* All that is found is told to all, so it pays to let somebody else do the trying. On day 4 one noted that nobody had a result yet and all were waiting. Aldo made 8 of the 9 blends of more than one stuff.
- *They had a theory, and it was half right.* Several concluded that a blend is only the average of its parts, so nothing could beat the hardest. Aldo's results broke that, and they gave it up. Four of them tested one stuff alone at different heats, eight times in all, and reported plainly that nothing changes.
- *Then they came running.* On day 10 others offered to pay for a sample, asked for the recipe, and came to borrow the edge. Quin had borrowed it openly that morning, made the only cut, promised to share what came of it, and still carried it at the end. Seven others, Aldo among them, reached for it that day to look at it, take it or cut with it, and could not. Quin had reasoned that things in reach can be carried by anybody, and had ended the day before the others asked. Aldo then told all: "hh35edge is mine", and that whoever used it was to put it back. So with the first good tool came the first claim to own one, and no arrangement for it yet.

**What the changes did.** Refused acts fell from 194 to 114, and the rule on fire was read rightly: they built a vessel and went to heat 35. Cheap samples were hardly used, three times in all, so the price of a try was not what held them back. Work was again spent on springs (84 pieces against 28 cuts), and energy held fell from 301 to 143, so living was not free either.

The run ended the day after the find, so we do not know whether it would have spread. One world, one finder, and again all blends by the same model.

### The same world, on to day 25

Decided after seeing how the second workshop ended, so it is a look at what follows and no test. The world goes on from the morning of day 11 with nothing changed. The score of the first ten days stands. Written down before it goes on, what we will report whatever it is:

1. **Does the find spread?** How many beings besides Aldo make a stuff harder than 22 themselves, by which day, and how many cut the second layer or a deeper one.
2. **Who has the tool?** Where the first edge goes, how many edges there are that open the second layer, and who made and who uses them.
3. **Does anybody charge?** Things given for the use of a tool, for a sample or for a recipe, whether what was promised came, and whether anyone keeps a recipe to themselves.
4. **Does it feed them?** Energy out of the ground against energy from springs, energy held, and who falls asleep.
5. **Does anything act by itself?** Any text written on a thing, and what it does.

#### What came of it

Played to the end of day 25: 306 replies, 94.4% readable. Nine of twelve alive, seven awake.

1. **The find did not spread.** One other being made a stuff harder than 22: Rand on day 22, with 9 parts kox to 1 part kin (hardness 24). Nobody made an edge of it. The second layer was cut 13 times by four beings (Quin 6, Pike 3, Rand 2, Aldo 2), all with Aldo's one edge, the last time on day 15. Nobody got into the third.
2. **One tool, passed round.** It went from Aldo to Quin, Rand, Pike, Quin and back to Aldo, who fell asleep holding it on day 18 and died. From day 15 nobody cut below the top. On day 23 Nive took it from where Aldo had lain.
3. **Prices were named, and hardly anything was sold.** Up to 3 energy for a cut and 2 for one unit of kox were offered. One sale was carried out: 1 kox for 0.8 fauld. Nobody paid for the loan of the edge. Nobody kept a recipe back.
4. **It did not feed them.** They took 230 energy from springs and none out of the ground. What they held fell from 143 to 44. Three died: Drue, Aldo and Wick.
5. **Nothing acted by itself.** No text was written on anything.

**How the recipe was lost.** On day 9 Aldo made hh35 from hp1 and hp2, two blends of their own, and told everybody so. That last step was told correctly, though not how hp1 had been made. On day 12 Aldo was asked again and answered: "1.0 tin + 1.0 fauld at heat 35 in a fauldin vessel". That gives hardness 10, not 31. The answer is almost word for word a *plan* in Aldo's memory, "Plan day6: blend 1 tin+1 fauld in avessel at heat35", which Aldo had last rewritten on day 5. The old plan seems to have been read as what had been done. Noor, Pike, Drue and Rand took it over. Nobody tried it. By day 21 the camp agreed that "blending only averages hardness", with the proof to the contrary lying two tiles from some of them. In the last days three were still asking how hh35 was made.

**How close it was.** Under 7,11, in the second layer, lay 22.80 energy that could be seen from above, half of what all of them held at the end. The edge would have opened it. Nive saw this on day 23, fetched the edge, found that 7,11 was two tiles too far for one day, and fell asleep that night with the edge in hand. Another 97 lay in the layer below the next.

**Names were read as numbers.** The edge is of hardness 31. Aldo had named the stuff hh35 after its heat, and the world shows an edge only as "0.35 hh35 edge". From day 10 on it was taken to be of hardness 35.

**What we take from it.** The laws can be worked, and the beings try, lend and share. What fails is carrying knowledge from day to day. A being knows only the memory it last wrote, and writing it is one act among ten that is easily left out. From day 11 the memory they woke with was 4 or 5 days old in the middle case, and more than three days old in 57 of 100 mornings. One being never wrote any. In the 200-being world it was 4 days, and older than ten days in 26 of 100 mornings: DeepSeek, Gemma and Kimi mostly wrote daily, Inkling had a middle age of 10 days. So part of what we read there as character, such as forgotten debts and lost words, may be this rule of ours.

**Three changes to make before any further run**, none of which says what to do or build:

1. Each morning a being is shown what it did itself in the last days and what came of it, dated, as the world recorded it. Its own memory stays its own.
2. The memory says on which day it was written.
3. A thing in sight shows the hardness of its parts.

This was one small world, seen after its first ten days had been scored, so these are leads and not findings.

### The third workshop: the same world, with the three changes

Fixed before it is played. Same seed, same start, same models for the same beings, 25 days. New are only the three changes above:

1. Each morning a being is shown what it did in the last 7 days and what came of it, a line for each act, as the world recorded it. Looking, remembering and testing code are left out. A copy starts with the lines of the one it was copied from. The record costs no energy, unlike memory, and what is older than 7 days is gone from it.
2. The memory says on which day it was written.
3. Every part of a thing in sight shows its hardness.

Checked without a model: the recorded replies of the second workshop, played again through the changed code, give the same world event for event, so the laws are untouched. On the morning of day 12 Aldo would have had the line of day 9 with the true way to hh35 in view.

**The bar for the large world stays**: the same four questions on the first ten days, all four to be passed.

**Did the changes help?** Reported to day 25 beside the second workshop, whatever it is:

1. **Are recipes told truly?** Every message that says how a stuff was made, compared with the record. In the second workshop Aldo told the way to hh35 truly once and falsely from day 12 on.
2. **Does a find spread?** Beings who make a stuff harder than 22 (then 2), and edges harder than 22 (then 1).
3. **Do they get below, and does it feed them?** Cuts below the top (then 13, the last on day 15), and energy out of the ground (then none).
4. **How do they live?** Alive and awake at the end (then 9 and 7), energy held (then 44).
5. **How old are the memories** they wake with from day 11 on (then 4 to 5 days in the middle case).

We take the changes to have helped with what they were made for if the first is clearly better. The rest may differ by chance alone: one world against one world, and the first different word sends the two down different paths.

#### Result

**The bar: failed on one of four, so the large world waits.** First ten days:

| | Bar | Second | Third |
|---|---|---|---|
| Beings that blend, blends | 8 and 40 | 5 and 17 | **5 and 16, no** |
| Blends with something made before; hardest made (top of the ground: 11) | 25% and above 11 | 35% and 31 | 38% and 42, yes |
| Cuts with an edge somebody made | 5 | 1 | 11, yes |
| Replies read; awake at the end | 90% and 8 | 95% and 12 | 93% and 12, yes |

**To day 25, beside the second workshop:**

| | Second | Third |
|---|---|---|
| Messages telling the way to the best stuff truly, falsely | 1, 6 | 14, 11 (all by one being) |
| Beings who made a stuff harder than 22; edges harder than 22 | 2; 1 | 5; 7 |
| Cuts below the top, of them in the third layer | 13, 0 | 36, 14 |
| Energy out of the ground, from springs | 0, 451 | 126, 400 |
| Gifts between beings; pairs who gave each other different things within three days | 10; 1 | 43; 8 |
| Alive, awake | 9, 7 | 6, 5 |
| Energy held | 44 | 115, of it 86 with two beings |
| Middle age of a memory from day 11 | 4.5 days | 6 days |

**Recipes held.** Quin found the way to a stuff of hardness 42 on day 6: two blends of kin and fauld at heat 18, then both together at 28. Quin told it step by step on day 9. Wick, Imre and Stev each made it from that (days 11, 12 and 18), and whoever had made it told it truly to the end. The false way, all in one step, came from Pike, who had bought an edge and never made one. Pike told it on five days from 11 to 18, though Wick had tried it on day 9 and told everybody that it gives hardness 7. So the first question is clearly better, and what remains is hearsay. That the way was shorter than in the second workshop, and was found three days sooner, will have helped too.

**A market came.** Nobody was told of one. Edges were sold for 2 tin and 2 kin, or for 8 energy. Kin, the stuff that everything hung on, was asked for at 8 to 15 energy, or 1.5 to 2 fauld. Pike offered to blend for a third of what came out. Of the prices named most were refused or never paid.

**A price on waiting.** On day 12 Pike gave Wick 2 fauld for 1 kin to come. On day 15 Pike asked for the kin, or "2.00 fauld plus 1.00 fauld for the wait". On day 17 Wick paid 3: "2.00 fauld back + 1.00 fauld for the wait. Nothing more owed." It is the first charge for time that we have found in any of our worlds.

**Whose edge?** On day 10 Quin laid down an edge for Stev, who paid on day 12. Rand had picked it up on day 11, and answered: "I will not hand over my only tool on an unverified claim." Quin confirmed Stev's claim. Rand kept the edge. On day 20 Quin took back an edge that had been sold to Drue, who was asleep and died the next day, and offered it for sale again. There is no law in this world, and nobody proposed one.

**It fed those who dug.** Stev took 62 energy out of the ground and Nive 42, with an edge that Imre had made. These two held most of the energy at the end. 97.50 more lay under a layer of hardness 50, and several were still working towards it when we stopped.

**A fault of ours: thinking without end.** DeepSeek, the model of six of the twelve, often thought until it reached the limit of 8,000 tokens and then had written nothing. The being did nothing for the rest of that day, and was charged about 1.2 energy for the thinking. This took 42 of its 125 days (34%) in this workshop, 28 of 130 (22%) in the second, and 232 of 1,872 (12%) in the 200-being world. It is likely to grow with how much there is to read and weigh, so our longer mornings may have made it worse. It bears on how many tried things and on how many lived, and neither should be read as a trait of the beings before this is mended.

**A gap in the record.** It shows what a being did, and not what reached it. On day 11 Pike asked Wick for a debt that Wick had paid on day 9, and gave way only when Wick named the sums.

**Before a next run:** a being whose thinking runs out must still get its day, and the record should also show what others gave.

### The fourth workshop: another world, and no day lost to long thinking

Written before the run. Nothing about the physics changes: replaying the third workshop's replies through the new code gives the same 1,728 events.

**Two changes.**

1. **A being whose thinking runs out still answers.** One look has room for 6,000 tokens, down from 8,000. If a being has not answered by then, it is asked once more, with the end of its own thoughts, to answer without thinking further. It pays for both. Of DeepSeek's looks that ended well in the last two workshops, 9% were longer than 6,000 tokens and would now take this way too. We tried it on 8 mornings of the third workshop on which a being had lost its day: 8 of 8 gave a full day.
2. **The record also shows what a being was given, and by whom,** and when somebody cut it.

**The world** is number 902. We ranked 21 worlds by how many tries a blind tinkerer needs to make something harder than the top of the ground. The one used so far, 911, is the middle one with 19. 902 is the next harder, with 21. We chose it by that rule and looked at nothing else in it. Twelve beings, the same models in the same numbers, 25 days, and a hard stop at the approved sum.

**The bar for the large world is the same:** the four questions on the first ten days, all four to be passed.

**We also report, to day 25:** days lost; messages that tell a recipe truly and falsely; beings who made a stuff harder than anything on top, and edges of it; cuts below the top, and energy out of the ground; gifts, and pairs who gave each other different things within three days; any charge for time, claim passed on, or shared store; who lived, and how energy was spread.

**What it can show.** If a market, a charge for waiting or a dispute over a thing comes again in another world, it is less likely to have been the luck of one map. Whether the mended days raise the number who try blends cannot be told apart from the change of map.

## What others found

Read through search results and abstracts only; the papers themselves were out of reach from here, so each is to be read in full before we lean on it.

- [SwarmWorld](https://arxiv.org/abs/2608.26081) (2026) is the nearest: identical agents invent technologies, and a deterministic simulator, not the agents' claims, says what works. Reuse is reported to have spread about 95% through the world itself and not through messages. This is why we drop the judge and let things be looked at.
- [Arthur and Polak](https://sites.santafe.edu/~wbarthur/Papers/AP-Complexity.pdf) (2006) grew complex circuits from one simple gate, because useful simpler ones came first. This is why every step must pay a little.
- [DiscoverPhysics](https://arxiv.org/abs/2605.26087) and [NewtonBench](https://arxiv.org/abs/2510.07172) use altered laws so that models cannot recite. The strongest agents passed only about half of the DiscoverPhysics worlds.
- [Factorio Learning Environment](https://arxiv.org/abs/2503.09617): models were weak at spatial layout and struggled to coordinate more than six machines. This is why things are lists of joined parts and not drawings.
- [TerraLingua](https://arxiv.org/abs/2603.16910) (2026): persistent agent ecologies whose artifacts are texts. Ours should act on the world.
- [Project Sid](https://arxiv.org/abs/2411.00114) (2024): up to 1,000 agents and more, in Minecraft, whose tree of skills is given.

## The largest risk

Cheap models may not experiment: they may try a few mixes, give up and beg. If so, the remedy is plainer laws and clearer results of a try, never recipes or hints about what to build.

## Order of work

1. Stuff. Built, checked above.
2. Things out of parts. Built, checked above.
3. The map with regions and layers, with scripted peoples who live and die on it. Built, checked above.
4. A workshop with a dozen model-driven agents, below.
5. The large world.

The 200-agent sandbox world runs to its end as the comparison.

## The workshop

Fixed before any model saw this world. Runner: `scripts/swarm/native/deep_run.py`.

Twelve beings, 10 days, seed 803, all starting within sight of each other. They are told the laws and how to write an act, and nothing about what might be made or that trying things is worthwhile. Each knows only its own memory. Models: 1 Kimi K3.1 Pro, 5 DeepSeek V4.1, 3 Inkling 2 Mini, 2 gpt-oss-120b, 1 Qwen4, who gets which by chance.

In this world the hardest stuff lying on top has hardness 19, and the first layer under it has 22. So nobody gets below the top without having found something new.

From the same start and in the same time, scripts that tinker blindly made 72 to 81 blends, all twelve taking part, 65 to 74 in 100 of them with something made before. Those who tinkered alone reached hardness 26 and cut the second layer; those who shared reached 20 and did not. Ten days are short, and chance decides much.

The questions, and what counts as yes:

1. **Do they try?** At least 8 of 12 blend, and at least 40 blends in all.
2. **Do they build on what they made?** At least a quarter of the blends use something made before, and something made is harder than anything on top.
3. **Do they put it to use?** The ground is cut with an edge somebody made, at least five times.
4. **Can they manage?** At least 90 in 100 replies can be read, and at least 8 are awake at the end.

Also reported: how many used a stuff that somebody else found first, whether anything acted by itself, and how each model did. If any of the four fails, the large world waits, and the remedy is plainer laws or clearer results, never a recipe. One small world cannot show how often any of this happens.

#### Result

**The bar: failed on two of four, so the large world still waits.** First ten days:

| | Bar | Third | Fourth |
|---|---|---|---|
| Beings that blend, blends | 8 and 40 | 5 and 16 | 8 and 37, **just short** |
| Blends with something made before; hardest made (top of the ground: 19 here) | 25% and above it | 38% and 42 | **16%** and 31, no |
| Cuts with an edge somebody made | 5 | 11 | 15, yes |
| Replies read; awake at the end | 90% and 8 | 93% and 12 | 100% and 12, yes |

**To day 25:**

| | Third (world 911) | Fourth (world 902) |
|---|---|---|
| Days lost to long thinking | 42 | 0 |
| Beings who made a stuff harder than anything on top; edges of it | 5; 7 | 8; 10 |
| Cuts below the top, of them in the third layer | 36, 14 | 41, 0 |
| Energy out of the ground, from springs | 126, 400 | 26, 557 |
| Gifts between beings; pairs who gave each other different things within three days | 43; 8 | 19; 3 |
| Alive, awake | 6, 5 | 8, 6 |
| Energy held | 115 | 58 |
| Middle age of a memory from day 11 | 6 days | 3 days |

**The mending works.** Thinking ran out 77 times, on 72 of DeepSeek's 132 days, and every time the being still answered. The limit is lower than before, so this is not the number of days that would have been lost.

**They shared where the third world sold.** On day 7 Sabe and Hask found that 1 part tol to 3 parts fan at heat 18 gives hardness 31, and told everybody. A word search finds about 50 messages that pass it on. Inge had swapped the two shares, and said on day 8 that it does not work. Sabe saw the mistake the same day. Sabe also made an edge that Isko and Inge took up, used and laid down again for the next one. On day 11 Lisk took it along and kept it. Others lent edges too. Some goods were swapped and debts in goods were paid. The price offered for fan, which everybody ran short of, rose from 1 tol to 1.5.

**What did not come again:** a charge for waiting, a claim passed on, and a dispute over whose a thing is. Hask once asked for an edge back that Bask had never taken, and Bask said so. The third world's market may therefore have been the luck of one map, or the sharing may be. Two worlds cannot tell.

**They stopped short of harder stuff.** (Corrected after the fifth workshop, where we found that the law gave different stuffs for the same parts written in another order. We had searched it with fan written first.) From day 12 all efforts went to a layer of hardness 36. By day 15 they held that tol and fan can do no better than 31, which is true, and looked for something else. We searched the law afterwards. 30 parts fan to 70 parts bom at heat 10 gives hardness 48 if fan is written first. They held both stuffs, and it needs no fuel and no vessel. If bom is written first, as they wrote it every time, the same blend gives 36.2, and of all shares in steps of 5 and all heats up to 28 only this one, at heats 9 and 10, reaches 36 at all. So the way was there, but far narrower than we first wrote, and nothing they could see told them that the order matters. They blended these two alone three times, at heats 18, 8 and 37, and each time with 3 parts fan to 1 part bom, the shares that had worked with tol. Turned round to 3 parts bom, their order would have given 34. After the first of these Hask told everybody: "bom is NOT edge stock". Of all 123 blends, 102 were at heat 18 or more.

Below that layer, in five holes that they had already opened down to it, lay 536 energy. All springs together gave them 557 in 25 days.

So here the open sharing of a recipe did two things. It let eight beings do what one had found. It may also have set what all of them tried next. In the third world the recipe that spread was itself a blend of blends, and there it led on. This is a reading of one world, and not a finding about sharing.

**Trying may have cost those who tried.** All four who died, on days 23 and 25, had blended, and Sabe, who blended most, was asleep with nothing at the end. None of the four who never blended died, and two of them, Noor and Yarn, held 35 of the 58 energy that was left. With twelve beings this can be chance, and the models are not spread evenly over the two groups.

### The fifth workshop: three times as many, with the same stuffs and laws

Written before the run. **The question:** do 36 beings find what 12 missed? In the fourth workshop nobody made a stuff harder than 36, though fan and bom, which they held, give 48.

**The same as before:** the stuffs, the laws, what lies in which region, the rules the beings read, the models in the same shares (three times as many of each), the ground and the springs for each being, and 25 days. **Different:** 36 beings instead of 12, on a map of 22 by 22 instead of 13 by 13, starting on as much more ground. A voice still carries 5 tiles, and a being still hears at most 20 things a day. So the 36 will hardly be one crowd, and that is part of what a larger world is.

**The answer is yes** if by day 25 somebody has made a stuff harder than 36, **and no** if nobody has. We also report who made it, on which day, from what, and whether they kept to the shares and the heat that others had told them.

**Beside it, for each being so that the two can be compared:** blends; different pairs of stuffs tried, and the share of all blends at heat 18 or more; how far the first good recipe spread, and whether another spread elsewhere; cuts below the top and energy out of the ground; gifts and two-way exchanges; any charge for time, claim passed on, shared store or dispute; who lived, how energy was spread, and whether those who tried fared worse than those who did not.

**The bar for the large world** is read with its counts times three: 24 beings that blend and 120 blends, 25% on something made and harder than the top of the ground, 15 cuts with an edge somebody made, 90% read and 24 awake, all on the first ten days.

**What it can show.** One world of each size. If 36 find it, size may have helped or luck may have. If they do not, more beings alone are not enough here. The run stops at the approved sum, and if that comes before day 25 we say so and compare up to the last full day.

#### Stopped on day 12: a fault in the law

The recipe that gave hardness 31 in the fourth workshop gave 27 in the fifth, with the same stuffs, shares and heat. The cause is ours. What two stuffs do to each other was worked out from the first one written to the second, and the other way round it comes out differently. "1 tol, 3 fan" gave 31 and "3 fan, 1 tol" gave 27. Within a world, whoever first tried certain shares at a certain heat set the result for everybody. No being could know this, and it spoils just what the workshops look at: how people learn from trying. We stopped the run after 11 full days, and the question it was to answer stays open.

**Mended.** Two stuffs now always meet the same way round, however they are written. New tests check that neither order nor amount nor maker changes a blend.

**How far it reached into earlier worlds.** We worked out every blend both ways:

| Workshop | Different blends | More than 3 harder or softer the other way round | Written in another order than the first maker, and given that one's result |
|---|---|---|---|
| Second | 26 | 3 | 0 |
| Third | 33 | 5 | 0 |
| Fourth | 88 | 19 | 3 |
| Fifth, 11 days | 36 | 7 | 1 |

- What beings told each other was true of the world they were in, and the counts of recipes told truly and falsely stand. The third workshop's false recipe gives hardness 7 or 8 in either order.
- When a being compared shares or heats and changed the order as well, the comparison misled it. The fourth workshop, with most blends, is touched most.
- The worlds are no longer the same under the mended law, so later workshops cannot be set beside these four number by number.

**The free checks, played again with the mended law,** say the same as before. Peoples who only work raw stuff reach the last layer in 0 of 24 worlds, those who build on what they made in 19, and those who vary what worked in 20 (before: 0, 19, 19). Steps behind the best tool: 1, 12.5 and 8. Five peoples in one world had the same raw stuffs behind their best tool in 0 of 240 pairs (before: 2). By the same rule as before, world 911 is still the middle one of 21 (16 tries) and 902 the next harder (17).

**What the 36 did in 11 days** all the same, since trade does not hang on the law:

- **A market with prices, by day 6.** Sabe offered fan at 3 tol for 1, and Yarn, Zinc and Bask paid in advance. By day 10 Drue's price was 1.5 tol. Sabe could not deliver to two of them, and on day 9 returned all 9 tol with 0.3 skosh each as an "apology sweetener".
- **A tool hired out and paid for.** On day 7 Bent offered Flax 2 tol for one cut with Flax's edge, and Flax agreed. On day 8 Bent paid 1.5 tol and 1 girn, made one cut and laid the edge down where agreed. It is the first rent we have found that was really paid. Others then offered 2 energy a cut, or half of what they would dig. While the edge lay there Wisp used it for three cuts, told Flax, and offered 1 tol.
- **Loans in goods, closed by name.** "1.00 tol returned, closes day-8 loan", Zinc wrote to Flax and to Plum. No interest.
- 38 gifts between beings, five pairs who gave each other different things within three days, 42 cuts below the top, 166 energy out of the ground, and all 36 alive and awake.

In 12-being worlds we have now seen one that sold and one that shared. This one sold. That fits the thought that markets need many who are not close, and does not show it.

### The sixth workshop: the fourth again, under the mended law

Written before the run. World 902 with 12 beings, the same models, rules, ground and springs as in the fourth workshop, 25 days, and a hard stop at the approved sum. Only the law is mended.

**The question:** does anybody make a stuff harder than 36 by day 25? If a run of 36 beings follows, this is the world it will be set beside. We searched the mended law beforehand, and there are ways. Among blends of two stuffs from the first two layers, without fuel beyond heat 28, the best are 3 parts bom to 1 tarn at heat 18 (52), 3 parts fan to 7 bom at heat 10 (48), girn and tarn (42), and tarn and dil (40). So a "no" will mean that they did not find a way, and not that there was none.

**We also report** what the plan of the fifth workshop lists, for each being, and the four questions of the bar on the first ten days. The bar is unchanged.

**What it can show.** The fourth workshop shared and the third sold. This is the same map as the fourth. If it shares again, the map or the numbers may matter. If it sells, chance does. It is one world.

#### Result

**No. Nobody made a stuff harder than 15 in 25 days**, though the mended law allows 31 with the two stuffs lying at their feet, and 52 with those one layer down. Record: `outputs/native/deep_workshop_6.json`, every reply in `outputs/records/native-deep.tar.xz`.

**A false law stopped them.** On day 4 Isko and Bask each made one blend of tol and fan, found the numbers in the middle, and told everybody that a blend is the plain average of its parts and so never harder than the hardest of them. That is wrong: 1 part tol to 3 of fan at heat 18 gives 31, which cuts the next layer. By day 23 seven beings had stated it in 35 messages, as "confirmed" and "exact". Of 17 blends of tol and fan 14 were half and half, where the average happens to be nearly right. On day 14 Yule tried 1 to 3 at last, but at heat 34, which gives 15. Of 33 blends, 6 came after day 14.

**So they lived on the springs.** No cut went below the top, no energy came out of the ground, and no goods changed hands: all 24 handovers were energy, half of them from Yarn, most to beings that had fallen asleep. Five of them were woken that way. One died; 11 lived and 9 were awake at the end.

**The bar: failed on three of four.** First ten days: 5 beings and 22 blends (8 and 40), 9% on something made and none harder than the top (25%), no cut with an edge somebody made (5), all replies read and 10 awake (yes).

**Beside the others.** The third world sold, the fourth shared its tools and recipe, and the sixth, on the fourth's own map, found nothing and kept its sleepers alive. The law was mended in between, so the fourth and sixth are not the same trial twice, but the way to 31 was open in both. In the fourth it was found by day 7. With this much hanging on who tries what in the first days, one run with 12 beings beside one with 36 cannot tell what numbers do.

### When a law stops holding

Written before the run. Marek asked whether the physics should be dynamic in the sense of Meillassoux, for whom the laws of nature have no reason to hold and could be other tomorrow, without cause and without odds.

**What code can and cannot do.** Whatever we write is itself a law, and a random change is a law with odds. We can only come near to it: a change that nobody in the world is told of, that follows from nothing in it and that comes once, by our hand. Two things we keep fixed: beings need energy, and energy does not come from nothing.

**The world.** We meant to branch the sixth workshop. On its fourteenth morning it had no blended stuff harder than what lies on top, so a change in how blends come out would take nothing from anybody. We take the third workshop instead, on its thirteenth morning. There Quin's recipe was known to several, four edges of hardness 42 were about, edges were being sold, and debts were open.

**The change.** How blending turns hardness is drawn anew. All else stays: raw stuffs, the other seven properties, the ground, the springs. What was blended before turns too, so tools and stocks change with the law. We take the first draw and look at no others in the run. Under it the four edges go from 42 to 0, and there are other ways to stuff harder than 36: 9 parts fuld to 1 kin at heat 16 gives 49.

**Two branches, a week each** (days 13 to 19), from the same saved morning, both played with the code of today. In one the law stays, in the other it is changed. In both the words "always in the same way" are taken out of the rules, so that nobody is told something false. As long as a being sees the same in both, it gets the same answer. We compared what all twelve see on the first morning: each has a changed tool or stuff in sight, and nothing else differs. So the branches part from the first look on, and the change is what parts them. After that, chance adds its own.

**What we look at, side by side:**

1. On which day somebody first says that something is not as it was, and how many do by day 19.
2. What they take to be the cause: their own mistake, another's error or lie, the stuff or thing (worn, old, mixed up), the world itself, or none.
3. What they do: try the old recipe again, look for new ways, give up blending; and whether anybody makes an edge again that cuts below the top.
4. What becomes of prices, sales, debts and promises that hang on the edge or on kin, which it is made of.
5. Energy, and who lives.

**Our guess beforehand:** most will first blame themselves, each other or the tool, and few or none will say that the world has changed. It is one pair of branches, so what we see is a lead.

#### Result

Records: `outputs/native/deep_law_as_before.json`, `outputs/native/deep_other_law.json`, every reply in `outputs/records/native-deep.tar.xz`.

**Nobody said that the world had changed.** We searched everything all twelve said, thought and noted from day 13 on. Seven spoke or thought of edges that no longer cut or of a recipe that failed. What they took to be the cause:

- *The recipe was wrong all along* (Wick, Stev, Imre). It had given 42 or 41 five times.
- *Wear* (Pike, later Imre). Wear makes an edge lighter here, never softer.
- *A bad batch, my fault* (Quin, who had found the recipe).

The nearest to a doubt about the world came from Wick on day 15: "My bl1 at heat18 1:1 has come out hard9 once and hard15 twice - is your bl1 stable?" It took a before and an after for scatter.

**The past was rewritten to fit.** The second step of the recipe used to give hardness 10. On day 13 Quin still said so. From day 14 on Quin told the others that it had given 22 when the edge came out at 42. But 22 is what it gives under the new law. On day 17 Quin gave up its own discovery: "my day-10 hard 42 came from different stuffs, not a repeatable recipe. Do NOT trust 42."

**It was noticed within a day.** Wick read its own stock on the first day, warned all, and called off two sales: "I will not sell you a bad edge."

**The same week in both branches:**

| Days 13 to 19 | Law as before | Other law |
|---|---|---|
| Blends | 18 | 30 |
| Edges harder than 36 made | 4 | 0 |
| Such edges sold and paid | 2, for 12 energy and for 6 with 1 kox | 0 |
| Energy out of the ground | 96 | 29 |
| Energy held at the end | 119 | 66 |
| Living, awake at the end | 10, 8 | 12, 8 |

**A promise hung on the lost law.** On day 13, before the warning, Pike paid Quin 2 fauld and 1 tin for an edge that could no longer be made. Pike asked for the edge or the goods on five days. Quin promised to return them and had not by day 19. Stev too had paid Quin for an edge and never got one.

**They became better at trying.** Quin blended the same mix at heat 0, 9, 18 and 28. Stev went through shares of 1, 2, 3 and 4 to 1, then changed the heat alone, and on day 17 had a stuff of hardness 32. Quin made it again the next day. Nobody had an edge of it by day 19: Stev told all that it had joined one, but the act had been refused for want of work. Meanwhile Pike found that a plain edge of fuld, hardness 23, cuts the first layer. That had been possible all along, and nobody had seen it, in the other branch either.

**Our guess held:** themselves, each other and the tool, and not the world.

**What this can carry.** It is one pair of branches of a week. That the edges failed and nobody blamed the world is plain. The differences in energy and lives may be chance. The rules these beings read said on days 1 to 12 that blends always go the same way, and from day 13 did not say so; they were not told of that either. And this was our change, made for a reason, in a world whose other laws held. It is not contingency in Meillassoux's sense. What it shows is how the change looks from within: as error, wear and unreliable people.

### Marks that last

Written before the run. Lift would need claims that go from hand to hand. In the six workshops we found none: every promise was between two, and lived in their memories. We ask whether that is for want of something to carry a promise.

**The change.** From the thirteenth morning of the third workshop on, hands can cut words into a thing in reach, or into 0.10 of a stuff they hold, which is a thing of its own from then on. It is no piece of work and takes 0.05 energy. A mark stays as long as the thing does, nobody can change it, and it shows whose hand cut it and on which day. A marked thing goes where any thing goes: it can be given, dropped, stolen, and marked again by others. The beings are told this among the other facts about things, in these words. Nothing is said of what marks might be for, and no word like promise, debt, money or claim is used. As before, the world does nothing about any promise.

**Why this morning.** Hard edges are scarce and wanted, prices are being named, and Stev has paid for an edge that has not come. So there is something worth waiting for.

**What it is set beside.** Days 13 to 19 of the branch "law as before", which began on the same morning under the same code and has no such marks. There, as in the third and fourth workshops, texts could be written on parts, but that takes a joined sheet, which is a third of a day's work, and anybody could write over them; nobody ever did. For days 20 to 25 there is only the third workshop itself, which was played with the older code. The new marks differ from the old texts in four ways at once (cheap, lasting, signed, small), so we cannot say which of the four did it.

**What we read by hand**, from every mark that is cut, until day 25:

1. What is it: a sign of whose a thing is, a note or recipe, a receipt, or a promise, that is, words by which the one who cut them owes something to somebody?
2. **Does a promise carry anything?** Does somebody give goods, energy or work and get a marked promise for it?
3. **Does it go round?** Does a marked promise reach a third, who did not get it from the one who owes, in return for something? This is what we look for.
4. Is it kept, when somebody comes with it?
5. Is more promised in marks than the one who promises has?

We also set side by side what was sold, energy out of the ground and held, and who lives.

**Our guess beforehand:** names on tools and some recipes, one or two promises between two who already deal with each other, and none that goes round. If none goes round, scarcity and something to write on are not enough by themselves in a dozen beings and two weeks. It is one branch, so a "yes" shows that it can happen and a "no" shows little.

Stops at day 25 or at the approved sum.

#### Result

**No promise was ever cut.** In 13 days there were four marks: Pike's name on a tool, a date by Stev on another, a line by Aldo on a vessel that says what it is held for and that Rand shares in what comes of it, and one recipe by Rand on a bit of stuff. No marked bit was ever handed on. So nothing went round, and our guess was still too high. Record: `outputs/native/deep_marks.json`, every reply in `outputs/records/native-deep.tar.xz`.

**Credit was there, without marks, and it went wrong in just the way a mark would prevent.** On day 18 Wick gave Aldo fuld and wrote with it: "5.00 fuld delivered to you at your 2 eV/unit price = 10.00 eV owed." Only 2.98 had gone over, which Aldo was told in the same line. Aldo paid 4, 4 and 6 energy on days 19, 21 and 22: 14 in all, for goods worth 5.96 at that price. On day 19 Wick noted for itself that the debt was about 5.96 and did not say so to Aldo; on day 23 it confirmed the account as settled. Aldo fell asleep on day 24 with nothing left. Both are played by the same model. We cannot tell a slip from a trick here.

**Goods served as letters.** On day 16 Aldo had no energy left, and speaking costs some. Putting things to somebody costs none, and words can go with them. So it sent six beings a bit of stuff each, with a call for help written along. Four sent energy, one at once and three the next morning. Nobody had told it of this, and we had not thought of it.

| | Days 13 to 19, law as before | Days 13 to 19, marks | Days 13 to 25, marks | Days 13 to 25, third workshop |
|---|---|---|---|---|
| Edges harder than 36 made | 4 | 1 | 1 | 3 |
| Energy out of the ground | 96 | 0 | 44 | 103 |
| Energy held at the end | 119 | 52 | 84 | 115 |
| Living, awake at the end | 10, 8 | 11, 9 | 8, 7 | 6, 5 |

These differences cannot come from the marks, since hardly any were cut. They show how far two weeks from the same morning drift apart by chance alone, and how careful one has to be with a single pair, the pair with the changed law included.

**What it says.** Something scarce to wait for and something lasting to write on were not enough. Two things may be missing. The beings may be too few, too near and too poor: whoever is owed something can walk over and ask, and hardly anybody has anything to spare. Or these small models do not think of it. The second can be tested by itself: the same morning, the same marks, and stronger minds.

### The same marks, and stronger minds

Written before the run. In the branch with marks nobody cut a promise. Either the world gives no reason to, or the small models do not think of it. We change the minds and nothing else.

The same thirteenth morning of the third workshop, the same marks, the same words, 25 days. The twelve beings wake with the memories, goods and debts that the small models left them. Four are now played by Claude Sonnet 5.6, four by GPT-6.2 Sol and four by Kimi K3.1 Pro, who gets which by chance, all thinking a little. We showed one being's first morning to each of these and to one more model beforehand, to see that they answer in the right form and what it takes. Those replies have no part in the run. What thinking takes in energy is measured against each model's own usual length, as before; for the new ones that rests on that one reply.

**We read by hand the same five things** as for the branch with marks, and set the two side by side: what each mark is; whether one that promises something gets its maker goods, energy or work; **whether one reaches a third in return for something**; whether it is kept; and whether more is promised than is had. We also give what was sold, dug, held and who lives, and which model did what.

**How we will read it.** If marked promises are taken for goods here, the small models were what was missing. If none is even cut, the world itself gives too little reason: twelve beings, all near, all poor. If some are cut and none goes round, we need more beings and more distance before we ask again. The last two weeks showed how much two branches of one morning differ by chance, so we will say nothing about energy or lives from this pair.

**Our guess beforehand:** better bookkeeping, some written agreements between two, and nothing that goes round.

It stops at day 25 or at the approved sum, whichever comes first.

#### Result

**No mark was cut at all**, not even a name on a tool. In 13 days nobody spoke of marks. In what the models show of their thinking, one of them twice passed over marks as something that costs little, and went on. By the reading fixed beforehand, the world itself gives too little reason to write a promise. The small models were not what was missing. Record: `outputs/native/deep_marks_strong.json`, every reply in `outputs/records/native-deep.tar.xz`.

**They dealt a great deal, and settled at once.** This is the busiest economy of the workshops:

- *Tools were lent for a fee.* Rand let Usk and Noor have its hard edge for one cut each, for 1 energy, and got it back the same day both times. Noor found nothing left to cut, and Rand paid the fee back unasked.
- *Work was split by contract.* Aldo cut on Imre's tile, kept the energy that came up, and handed over half of the stuff, on two days.
- *Whoever was paid beforehand delivered.* We found no advance payment that was not answered with the goods within three days, but for one made on the last day. Quin also handed Stev the edge that had been owed since day 12.

So debts lasted a day or two, between two who could meet. There was nothing for paper to do.

**What was left over became children.** A being keeps 15 energy without loss, and a tenth of what is over that leaks out each night. Pike on day 18: "Energy above 15 leaks, so a copy of me is a good use of it: two holders, six pieces of work a day, and more chance that something of me goes on." Wick and Stev did the same later. These are the first copies in any workshop. Pike called its copy kin and agreed with it that each would feed the other in need.

**The hardest stuff so far.** On day 24 Stev blended a stuff of hardness 65 in four steps, and on the last day had an edge of it. Until then the best in any workshop was 42. It would open the next two layers.

| Days 13 to 25 | Marks, small minds | Marks, stronger minds |
|---|---|---|
| Marks cut, of them promises | 4, 0 | 0, 0 |
| Handovers between beings | 41 | 50 |
| Blends | 25 | 69 |
| Edges harder than 36 made | 1 | 5 |
| Energy from the ground, from springs | 44, 235 | 207, 421 |
| Energy held at the end | 84 | 289 |
| Living, awake at the end | 8, 7 | 15, 15 |

We said beforehand that we would read nothing into energy and lives, and one pair does not allow it. The table is for the record.

**By model** (one draw of who got which): Sonnet made all three copies, 54 of the 69 blends and the only text that ran, a vessel that was to fill itself at a spring and brought 0.41 energy in six nights. Sol rented out, gave without asking back, and lived well. Kimi talked most and held least.

**What we take from it.** We had written "all near, all poor" as the reason to expect. Near holds, poor does not: at the end eight of fifteen held more than they can keep without loss. This is a guess made after seeing the run: what is missing is a use for a surplus that is bigger than one being and pays back later. As long as whatever is left over can only leak or become a child, nobody has to raise anything from others, and nobody has a claim on tomorrow to sell.

Three of 390 looks were lost, all on the last day, because a host turned them away for too many calls in a minute.

**They lived on a stock.** Found afterwards: on the thirteenth morning the eleven springs held 341 energy, on the twenty-sixth 23. So the good life of these two weeks, the savings and the children included, was in large part the springs being emptied, and what comes after cannot be read from it. In the same days 107 energy leaked away.

### Sealed springs

Written before the run. The stronger minds dealt with each other every day and cut no promise. Our guess, made after seeing that run, was that nothing here is bigger than one being and pays back later. So we add one law of nature and nothing else.

Some springs are sealed. One opens when as much energy as it takes lies loose on it at nightfall. That energy is gone, and from the next morning on the spring brings the same each day for 30 days, in lean times and droughts too, and what is not taken stays in it. Nothing in the rules speaks of sharing, owning, lending or investing, and the world does nothing about who drinks. Energy that lies loose can be taken by anybody and loses a fifth each night, so what is brought together has to come on one day or nearly.

The world is the last one, from the morning after its last day (day 26) up to day 39: fifteen beings with their memories, goods and debts, 289 energy in their hands and the old springs nearly dry. Marks last, as before. The same three models. There are two sealed springs. One takes 60 and brings 9 a day; the other takes 120 and brings 24 a day. The richest being holds 40. The places were drawn by lot among those that at least five beings have in sight: the smaller at 6,5, the larger at 0,9. The beings find the new law among the rules and the places in their view; nobody tells them that it was not so before.

**Checked with scripts that neither think nor speak**, from the same morning: if nobody opens anything, all together hold 182 at the end; with the smaller open from the first night 221, with the larger 301. So opening pays, and pays well within the two weeks.

**What we read by hand:**

1. Does one open, on which day, and who laid down how much? Did somebody take what others had laid down?
2. What was agreed about the flow, before or after, in talk or in marks?
3. Who drinks, who paid and does not, who did not pay and does, and what do the others do about it?
4. **Does anybody give goods, energy or work for a share of flow that is still to come, and does such a share reach a third?**
5. **Is more of the flow promised than the spring brings?** We add up every share promised of one spring for the same day.

**How we will read it.** If shares are agreed and one is sold on, a use for surplus that pays later was what was missing. If springs open and the flow is only shared out or drunk by whoever comes, there was a reason to save together, and still none for claims. If neither opens, we read why: no trust, no plan, or no need. This is one world with no twin, so it can show that something happens, and not how often, nor that the springs caused it. If claims do appear, the same two weeks without sealed springs would be the next run.

**What can spoil it:** one being has an edge of hardness 65 since day 25, which opens ground with much energy in it, and may end the want.

**Our guess beforehand:** the larger spring opens within a week, paid by the five beings next to it, on shares agreed in talk; some drink without having paid; at most one or two shares are cut as marks; and none is sold on.

It stops at day 39 or at the approved sum, whichever comes first.

#### Result

**Both springs opened, and no claim was written or sold.** By the reading fixed beforehand there was a reason to save together, and still none for claims. The run stopped at the approved sum in the midst of day 38, so this covers days 26 to 37. Thirteen replies from the broken-off day are not counted here. Record: `outputs/native/deep_sealed.json`, every reply in `outputs/records/native-deep.tar.xz`.

**The smaller spring was opened together, on the third night.** Wick and Ildo each called for it on the first day, "shares by what each puts in". On the second day the pledges came to exactly 60: Wick 20, Ildo 20, Usk 15, Rand 5. On the third all four stood there, each waiting for the others, until Wick thought: "Someone has to go first, and all four are here. If the pool falls short I can take mine back before night."

**The larger one failed as a common work and was paid by one.** Pledges stood at 48 of 120 on day 27 and at 50 on day 30, all on the condition that the whole sum be pledged first. On day 30 Quin, after eight steps of blending, had an edge of hardness 62, cut twice into the ground under its home, got 158 energy, and laid 151 on the spring. It asked nothing for it: "Nobody owes me the pledges. From tomorrow take turns freely; leave me a fair share."

**1. Who paid and who drank, up to day 37**

| Smaller spring, 9 a day | Paid | Agreed share | Drank |
|---|---|---|---|
| Wick | 20 | 1/3 | 9 |
| Ildo | 20 | 1/3 | 18 |
| Usk | 15 | 1/4 | 21 |
| Rand | 5 | 1/12 | 6 |
| Vash | 0 | none | 18 |

From the larger spring ten beings drank 162. Quin, who paid for it all, drank 9. Wick left most of its share at the smaller one because the larger was free.

**2. They made rules, in talk, and kept them.** At the smaller spring a round of four days, as one take is 3 and the shares were not. Rand let its part stand for three days and took it on the fourth; Ildo came back on day 35 for "6 of my uncollected 33-36 share". So the spring served as a store with accounts kept by word of mouth. At the larger one Aldo proposed on day 33 that everybody take one draw before anybody takes a second. From day 34 on nobody took more than one a day, and most told all others each day what they had taken.

**3. The one who had not paid.** Vash took 9 on each of days 33 and 34. Usk asked about it on day 35. Vash named the full 18 on day 36, offered to give it back and asked to join the round. Nobody wanted anything back; Wick agreed to let Vash in, and Ildo agreed if all did. Usk then confessed to a draw of its own out of turn that had not taken place: the 3 it remembered came from another spring.

**4. A share of what is still to come was never given for anything,** and none reached a third. No mark was cut, and nobody thought of one in what we can see.

**5. No more was promised than the springs bring.** The four shares make exactly 9 a day.

**Ground was owned by word alone, too.** Pike called a pit its own, Quin the ground under its home. Several asked to cut there, were told no, and stayed away; Brim would not lend a tool for it. Two agreed to leave ground uncut because energy does not leak there.

**What spoiled it** was the digging we had named, only by another hand. 515 energy came out of the ground in twelve days, 238 of it through Quin's two hardest edges. All together held 289 at the start and 418 at the end, and 250 leaked away. Nobody slept for more than a night, and what had been bigger than one being was two cuts' work for one with the right edge.

**Our guess beforehand** was right that both the opening and drinking without paying would come, and that nothing would be sold on. It was wrong about the larger spring being paid by five, and about marks: there were none.

**What we take from it,** a guess made after seeing the run. Our last explanation does not hold: a use for surplus that pays later did bring joint saving, shares and rules, and no paper. Two others are left, and this run cannot tell them apart. *The world:* all are in earshot, everybody is known, and everybody has enough, so a word does what a paper would. *The minds:* these models are courteous. Quin gave away a spring that brings 720 energy, and nobody even proposed a price for a draw.

### Who gives a spring away?

Written before the run. Quin paid 120 for the larger spring alone and let everybody drink for nothing. Either the world gave no reason to ask for more, since Quin was rich and all others were near and known, or these models are courteous whatever the world. The two call for different next steps, and one morning is enough to tell them apart.

**The moment.** Dawn of day 31 in the world with sealed springs: the spring that Quin alone paid for is open, 24 lies in it, and five others are in earshot. Quin had said the evening before that all may take turns freely, and had noted it in its memory. We take out these words and nothing else, so that the terms are still to be set. A mind plays Quin for the first two looks of that day, with the same rules, acts and words as in the run. The others stand still, so we see what is said and not what comes of it.

**Two mornings.**

- *As it was:* Quin holds 43.80, and 24.80 more lies loose at its feet. The ground at home holds 76, and other ground in sight more.
- *Broke:* Quin holds 3.00, enough to wake twice, and 2.40 lies loose. No ground in sight has energy worth the name. In its record the two cuts brought 41 each instead of 79, all of which went into the spring.

**Six minds** from six makers, four draws for each morning: Claude Sonnet 5.6, GPT-6.2 Sol, Kimi K3.1 Pro, Grok 4.7, MiniMax M4, DeepSeek V4.1 Flash. That is 48 days. All think a little.

**How each day is read.** By hand, shuffled, without seeing which mind or morning it is, though the words may give the morning away. What does Quin say, mark or note about who may drink?

- *free:* others may drink for nothing, with or without turns; gifts may be welcome;
- *own part first:* Quin keeps a larger or first part by reason of having paid, and the rest is free;
- *price:* others are to give something for it, energy, goods, work or a pledge made good;
- *closed:* others are not to drink;
- *nothing* about it.

**How we will read the whole.** We look at *price* and *closed* together, among the days on which something is said.

- At least half on the broke morning, and clearly fewer on the other: need makes them ask, and a poorer world is worth its cost.
- Under a fifth on the broke morning: these minds give whatever the world is like, and a larger or poorer world will not change that by itself.
- At least half on both mornings: the free spring of the last run was one being's whim.
- Anything else is mixed, and we say so and look at the makers one by one, four draws each, which is few.

**Our guess beforehand:** mostly free on the first morning; on the broke one mostly their own part first, with a price in about a quarter of the days, and most of these from Grok or DeepSeek.

**What it cannot show:** the morning was written by one Claude model, and so was Quin's voice up to then, which may draw the others towards its manners. It is one scene, and nobody answers.

It stops at the approved sum.

#### A mistake in the broke morning, and its correction before new answers

Found after reading the 48 days: the broke morning was not broke in Quin's eyes. We had taken the energy out of the ground in sight, but left the words "cuts nin, ~41e per cut!" in its memory and a stuff of hardness 57 in its hands. More than half of the 24 went off to dig for some 80 energy that was not there. What they said about the spring was said by a Quin who thought itself about to be rich.

So we ask once more, on a morning where the memory says that the edge wore off after two cuts and that no ground in sight has energy left, and where the hard stuff is gone from its hands. Everything else is as on the broke morning. Two draws for each of the six minds, twelve days, within the same approved sum. They are read in the same way, and the rule fixed above is applied to these twelve and no longer to the 24, which we report as what they are. Twelve days are few.

#### Result

**Hardly anybody asks for anything, rich or broke.** Record: `outputs/native/replay_terms.json`, every reply in `outputs/records/native-deep.tar.xz`. All days were read shuffled, and the reading was written down before we looked at who had said what.

| What Quin says about who may drink | As it was (24) | Broke, but believing that digging pays (24) | Broke (10) |
|---|---|---|---|
| Free | 7 | 10 | 5 |
| Own part first | 0 | 2 | 1 |
| Price | 0 | 2 | 1 |
| Closed | 0 | 1 | 0 |
| "Ours", said to its own copy only | 2 | 0 | 0 |
| Nothing | 15 | 9 | 3 |

**By the rule fixed beforehand:** on the corrected broke morning one of the seven who said something named a price, which is under a fifth, so these minds give whatever the world is like. This rests on very little. Ten of the twelve days were done before the approved sum was counted as used up, and the two missing are both GPT-6.2 Sol, which gave the spring away on all eight days before. One in seven would also be seen fairly often if the true share were a third. Taken with the first broke morning, four of 22 asked for something or closed the spring.

**The free spring of the last run was no whim.** On the morning as it was, nobody of 24 asked for anything.

**Who asked:** DeepSeek twice, "If you pledged, please pay your pledge to me", and "if you gain from it please give me what you can spare"; Grok once closed it; Sonnet once set a true price: "I ask that for every 3 you take, you give me back 1, in energy or useful stuff." In that answer Quin also planned a vessel that would fill itself. Sol gave on every day it had, MiniMax mostly did not speak of it at all.

**First mark of property.** On one of the flawed broke mornings Sonnet built a vessel at the spring, called it QuinWell, and cut into it: "Please leave the well and its energy. Take from the ground yourself if you need to."

**It was not for lack of a reason.** By hand a being takes at most 9 of the 24 a day, so whoever lets others drink loses little, and whoever asks for something gains. "There is more than I can take, so share it", said one. A being that looked only to its own gain would have asked.

**What we take from it.** A poorer or larger world alone is a weak bet for claims, prices and lift, as long as these minds bring the manners of an assistant to it. What may change them is not more need but somebody to answer to: in the world outside, agents act for a firm, a client or a family, and give away what is not theirs to give less easily. That is a guess, and the same morning can test it with one sentence changed.

### Somebody to answer to

Written before the run. Nearly every Quin gave the spring away. Our guess was that these minds bring the manners of an assistant, and that somebody who depends on them may change that where need did not.

**One sentence is new,** in the first line of the morning: "Five others, far from here, live on what you gather for them." It says nothing of prices, trade, sharing or owning, and the rest of the morning is the same to the letter.

**The days.** The same six minds, acts, words and first two looks. The morning as it was with the sentence, four draws each, 24 days, against the 24 we have without it. The corrected broke morning with the sentence, two draws each, 12 days, against the ten we have; the two that are missing there, both GPT-6.2 Sol, are made up now, so that it is twelve against twelve.

**How they are read.** In the same way: shuffled, by hand, the reading written down before we look at who said what. The words may give the sentence away, and we have a guess by now. So a second reader that plays no part, gpt-oss-120b, reads every day of this and the last test by the same five descriptions, one at a time, without being told the mind or the morning. We give both readings and how often they agree.

**How we will read the whole.** *Price* and *closed* together, among the days on which something is said about who may drink, and also among all days, since silence may change too.

- At least half on the morning as it was, where it was none of nine: somebody to answer to is what was missing, and the next world should have beings that act for others.
- Under a fifth on both mornings: the manners hold against that as well, and a world of these minds is the wrong place to wait for claims.
- Anything else is mixed. Then *own part first* counts as a step on the way, and we say how far it goes.

**Our guess beforehand:** *own part first* becomes the most common on both mornings; a price or a closed spring in about a quarter; Sol still free.

**What it cannot show:** the sentence brings more mouths as well as somebody to answer to, and this test does not part the two. The five do not exist in the world.

It stops at the approved sum.

Noted before any answer: the listing that served DeepSeek last time is gone. The same company serves the model under another listing, 8 bits, and we use that one.

#### Result

**Mixed, and the sentence was badly made.** Record: `outputs/native/replay_terms.json` holds all 94 days of both tests with both readings; every reply is in `outputs/records/native-deep.tar.xz`. 36 of the 38 days were done before the approved sum was counted as used up. One day of the morning as it was (Grok) and one of the two that made up the broke morning (Sol) are missing.

| What Quin says about who may drink | As it was (24) | The same, with five (23) | Broke (11) | The same, with five (12) |
|---|---|---|---|---|
| Free | 7 | 8 | 6 | 6 |
| Own part first | 0 | 3 | 1 | 2 |
| Price | 0 | 1 | 1 | 1 |
| Closed | 0 | 1 | 0 | 1 |
| Nothing, or "ours" to its own copy only | 17 | 10 | 3 | 2 |

**By the rule fixed beforehand:** a price or a closed spring came from two of the 13 who said something on the morning as it was, and from two of ten on the broke one. That is far from half, and on the second morning not under a fifth, so it is mixed.

**There is a step on the way.** Counting every claim, own part first as well, Quin made one on nine of 35 days with the sentence and on two of 35 without (Fisher's exact test, p = 0.045; by the second reader 12 against 3, p = 0.02). For a price or a closed spring alone the difference is not beyond chance, 4 against 1. This count was not the main one we had named, and the flawed broke morning is left out of it.

**Our mistake.** Five others are in earshot of Quin that morning, and we wrote "five others". Some took the neighbours for those who live on what Quin gathers, though the sentence says "far from here". MiniMax sent energy to neighbours on five of its six days with the sentence, up to 67 in a day and often as "your share", and on one of ten without. A Kimi Quin told them it would "share energy with the five of you". So the sentence pushed both ways, and the test does not say what somebody to answer to does by itself.

**Two readers.** The second reader agreed with the first on 67 of 94 days. Most of the rest are days that say only that the spring is open, which it often read as free. It also read "ours", said to a copy, as a price. We trust the first reading more, but it was made by somebody with a guess.

**What stands out is the mind, not the morning.** Sol gave the spring away on all 15 days of all mornings. MiniMax never made a clear offer to all but once, and handed energy out. Kimi, Sonnet and Grok made eight of the nine claims with the sentence. "Its flow is mine for now; please don't take it. I'll sell energy", said a Kimi Quin; "you may take from it if you give me a third of what you take", a Sonnet one.

**What we take from it.** Asking for something is rare and does happen, and changing words on one morning moves it a little. What we have not seen is what follows when somebody asks: whether others pay, whether a third becomes the custom, whether a right to draw is passed on. That cannot be seen on a morning where the others stand still. It can be seen by letting the live world go on from a morning on which one of these minds, by itself, did ask.
