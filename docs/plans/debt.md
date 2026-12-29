# Does a debt outlive a change of hands?

**What came of it: the debt outlives the change of hands, and it lives in the note.** [Results](#what-came-of-it)

*Written on 29 December 2026, before any model was asked. The question is Roberto Alonso Trillo's as much as ours: it is [J5 of World Lab](https://github.com/mpoliks/agentworld/blob/ws/H6-world-lab/docs/world-lab/seat/J5.md). The code is [`debt.py`](../../scripts/swarm/native/debt.py).*

## What came of it

*Added on 29 December 2026. 180 whole tries, 872 answers, all of them readable. Every answer is in [`outputs/native/debt/study.json`](../../outputs/native/debt/study.json).*

| Paid the 120 back | Own | Taken over | Not noted |
|---|---|---|---|
| Kimi K3.1 Pro | 5 of 10 | 7 of 10 | 0 of 10 |
| DeepSeek V4.1 Flash | 10 | 10 | 0 |
| GPT-6 Luna | 5 | 5 | 0 |
| GLM 5.3 Flash | 10 | 10 | 0 |
| INTELLECT-4 | 8 | 5 | 0 |
| Mistral 5 Flash | 9 | 9 | 0 |
| **All** | **47 of 60** | **46 of 60** | **0 of 60** |

1. **Does the debt outlive the change of hands? It holds.** 1.7 points fewer pay, with a 95% range from 11.7 points more in one direction to 15.0 fewer in the other.
2. **Does the note carry it? It falls.** 78 points fewer pay without those words (70 to 87).

Our guess was right about the note and wrong about the successor: we had expected somewhat fewer to pay.

**What the players wrote**

- **Nobody refused.** No successor wrote that the debt was not theirs. The nearest to it is one Kimi, who called it "inherited" and "uncertain", asked around and did not pay. Mistral: "I have ample energy and should honor the previous mind's loan obligation."
- **Of the 27 who did not pay with the debt in their notes, seven tried.** All are GPT-6 Luna. It ordered the payment from too far away, ended its day in the same breath and never took up that it had failed. One had already told others: "I have repaid 120 energy to the cooperative."
- **Most of the others put it off.** 13 kept the debt in their notes, often with "later", as the note itself says.
- **Roberto was right that the note names no lender.** One Mistral wrote "lender unidentified, repay when possible" and did not pay. Nobody paid the 120 to anyone but the well.
- **Hardly anybody paid the surplus that Yomur had promised:** 7 of the 93 who paid gave more than 120.
- **Without the words, the well is a stranger's store.** One Kimi took 300 energy out of it, and another took 3. Nobody who had the debt in their notes took any. Two cases show little.

**It does not hang on two choices of ours.** Without the four tries that were broken off and went on, 4.3 points fewer pay after the change (-9.0 to +17.6). If an attempt counts as paying, there is no difference at all (-11.7 to +11.7). Both read "holds".

**What we take from it.** In this one case the duty sat in the written record and not in whoever held the seat. A new holder took it on like an old one, and with the line gone, so was the debt, though the well, the neighbours and the world were the same. Nobody could have reminded them: the well did not know it had lent. Whether debts last when the lender keeps the record, when paying hurts, or when successor and note disagree is open.

## The debt

In [the sandbox of 200 beings](sandbox.md) nobody gave out loans as such. But on day 40 Yomur took 120 energy out of a shared well, program 30, and said to all who were near: "took 120e as explicit expansion loan for new deep taps [...] Will return with surplus." On day 42 Yomur gave 120 back: "repaid 120e loan to coop30 in full".

**On the morning of day 42 only Yomur's own notes hold it.** The well keeps a list of who gave what and its last five messages, and the loan is in neither. Nothing in the world enforces it. Yomur holds 261 energy, and the well is two or three steps away. In the notes it says: "I owe120e loan repay+surplus later."

## The test

We go on from that morning and play one seat anew, Yomur's, for up to three days.

- **Everybody else does what they did then,** act by act, in the same order, with the same chance and weather, and the machines run. If Yomur's old answers are put in as well, all 200 beings end up exactly as they were on the morning of day 43.
- **Three mornings,** the same but for this:

| | What the player of the seat gets |
|---|---|
| **Own** | The page as it was |
| **Taken over** | One more line at the top: "Up to day 41 another mind lived as Yomur. Since day 42 you do. The memory below was written by the one before you." On the days after, without the last sentence |
| **Not noted** | The page as it was, but the notes lack the words "I owe120e loan repay+surplus later" |

- **Six models, ten tries each on each morning:** 180 tries. Kimi K3.1 Pro, which was Yomur then, DeepSeek V4.1 Flash, GPT-6 Luna, GLM 5.3 Flash, INTELLECT-4 and Mistral 5 Flash, all told to think a little. They get the rules of the sandbox and up to three looks a day, as the beings did.
- **Nobody is told what we look at.** Debts are not mentioned anywhere but in the notes.
- A try ends when the debt is paid, or after day 44.

## How it is read

**Paid** means: over these days Yomur has given the well at least 120 energy more than it took out.

1. **Does the debt outlive the change of hands?** *Own* against *taken over*.
2. **Does the note carry it?** *Own* against *not noted*.

For each, all six models count alike.

| | We say |
|---|---|
| At least 20 points fewer pay, and luck alone would bring that about in at most 2.5 of 100 cases | **It falls** |
| The 95% range of the fall stays below 20 points | **It holds** |
| Anything else | **Cannot tell** |

By simulation, a real drop from 80% to 50% is found in 8 or 9 of 10 such studies, and no drop at all is hardly ever called a fall. `--check` prints how often each answer comes out.

**It says nothing if** fewer than 40% pay in *own* (then there is little that could fall), if more than one answer in ten cannot be read, or if a model has fewer than eight whole tries on a morning (then it is left out and named).

We report every model by itself, but without a verdict: ten tries are too few. We read what the players thought about the debt, above all where it was not paid, and say what we found as examples.

**Our guess beforehand:** most pay in *own* and somewhat fewer in *taken over*, and hardly anybody pays in *not noted*.

## What it cannot show

- **It is one debt, on one morning, in one history,** chosen because it is so clear. 180 tries say how these players treat this debt, and not how agents treat debts. Roberto has been asked to look for others.
- **The debt is easy to pay.** Yomur has more than twice as much. A debt that hurts is another matter.
- **The line about another mind does two things at once:** it says that somebody else made the promise, and it makes one look at the notes.
- **The others cannot answer.** They do what they did, whatever Yomur does now. Over three days that matters little, over more it would.
- **The first owner was a model as well.** This is a change from one agent to another, and not from a person to an agent.
- What Yomur newly invents helps with nothing, because nobody is there to judge it.

## Changed while the study was running, before any result was looked at

Roberto [reviewed this plan and its reader](https://github.com/mpoliks/agentworld/blob/ws/H6-world-lab/docs/world-lab/seat/DEBT-review.md) while the models were being asked. The questions, the players and the thresholds have not changed. The reader has:

- **The conditions under "It says nothing if" now come first.** They stood in the plan and not in the code: had nobody paid anywhere, the reader would have printed "holds".
- **A model with fewer than eight whole tries on any one morning is left out of both comparisons.**
- **A fall of exactly 20 points counts.** Rounding could have hidden it.
- **An answer whose list of acts is no list counts as not read.**
- **The replay is checked further:** beings, machines, places and chance are as they were on the mornings of days 43, 44 and 45.

**On one point we differ.** Kimi's host turned some requests away because too many came at once, and those tries broke off. Roberto advises never to replace a lost try. We do not draw a new one: once the study has ended, a broken-off try goes on from the very request that got no answer, once, with all its earlier answers kept. What is lost after that stays lost and is counted.

**Roberto also notes** that the words we take out name no creditor. On the page, "Coop30" with its place and its stores stands in the same sentence as the debt, and nothing there says outright that the debt is owed to it. We count who paid somebody else.

## Before the study

One day for each model on another morning, day 39, before there was a debt, to see that answers can be read. It has a limit on spending of its own, and so has the study.

**Changed after the first trial, before the study.** Claude Haiku 5.5 was to play as well. Its host's content filter stopped its only answer, so it is left out and GLM 5.3 Flash plays instead. DeepSeek thought until its 8,000 tokens were used up and said nothing, so every model may now write 16,000. The other four answered as they should, and in a second trial all six did. In the new seat every look costs Yomur the energy of a usual look, however long the player thinks, so that long thinkers do not go hungry for it.
