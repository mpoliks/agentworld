# Swarms that live on solving real problems

## Why

Swarms built to get a job done (many helpers, one goal, somebody who hands out the work) are firms: inside them nobody needs a price. Our swarms are a population that has to stay
alive. This world joins the two: **what keeps members awake can be earned by solving real problems.** Then we can ask what no such team of helpers can show: do those who find
something hide it, give it away, sell it, or pool their search? And which of these finds more?

## The world

`scripts/swarm/native/works.py`, on top of the world with homes (`native_homes.md`).

- **Four problems** (`problems.py`), all from real combinatorics, each with an answer checked exactly by our own code: large sets of points in 8 dimensions over three values with no three adding up to zero (cap sets),
  points on a 30 by 30 grid with no three in line, numbers up to 500 with all differences unlike (Golomb rulers), numbers up to 200 with no three evenly spaced.
- A member may use its one piece of work a day to **run a program** it has written. If its answer holds, the program becomes a **work** its swarm holds. The best work for each problem yields one of the four raw things every
  morning, in proportion to how far its answer lies between a plain first try and the best known: up to 12.00 a day, and more for more. A swarm of 12 needs 3.60 of each nature a day.
- **A work is not used up**, and whoever gives or sells it keeps it too. Nobody sees what works other swarms hold. The rules say these facts and nothing about sharing, selling or hiding.
- Thinking is paid for as before, so a long search has to pay for itself.

| Problem | Plain first try, yields nothing | A better program of ours | Best we know of |
|---|---|---|---|
| caps | 256 | 400 | 512 |
| lines | 41 | 48 | 60 |
| gaps | 20 | 23 | 26 |
| steps | 32 | 38 | 41 |

The last column is from memory of the literature and only sets the scale; a higher answer would count as more, and would have to be checked against the literature before anybody called it new. It is unlikely: this is
a world about how knowledge is owned, not a serious attempt at records.

## The box

Programs are written by models, so they run closed off: no network, none of our files or keys in sight, as nobody, 2 seconds of computing, 500 MB, nothing written. If the box cannot be
closed, nothing is run. Only the printed list leaves it. Tested against endless loops, floods, forks, memory, files, network and ignored signals.

## First look (written before any model was asked)

`works_probe.py`, exploratory. Can cheap models climb at all? Qwen4, MiniMax M3.1 Flash and Inkling 2 Mini each get every problem twice, five rounds each, and see their own best program
and what the last one found. 120 calls, stop at $0.50. **To go on to games, at least two of the three models must beat the plain first try on at least three of the four problems** in either chain. If not, the problems are made easier or the
models changed first.

### Result of the first look

**Not passed: one model of three.** `outputs/native/works_probe.json`. Best answer in either chain (in bold: beats the plain first try):

| Model | caps (256) | lines (41) | gaps (20) | steps (32) | Programs that held | Tokens a call |
|---|---|---|---|---|---|---|
| Inkling 2 Mini | **274** | **53** | **21** | **38** | 31 of 40 | 2,703 |
| Qwen4 35B | none | **51** | none | **40** | 2 of 40 | 9,684 |
| MiniMax M3.1 Flash | none | **47** | 6 | none | 2 of 40 | 9,824 |

The other two did not mostly write bad programs: 70 of their 80 replies ran into the limit of 10,000 tokens before an answer came. So this says little about how good they are, and a lot about their use here, where each thought has to be paid for.
By the rule above, the models are changed first: the same test, with the same rule for each model, on gpt-oss-120b, DeepSeek V4.1 Flash, Nemotron 3.5 Lightning and Mistral 5 Nano (`--out works_probe_2`, again at most $0.50).
We go on to games when, with Inkling, at least two models have passed.

### The second four

**Passed, with gpt-oss-120b as the second model.** `outputs/native/works_probe_2.json`.

| Model | caps (256) | lines (41) | gaps (20) | steps (32) | Programs that held | Tokens a call |
|---|---|---|---|---|---|---|
| gpt-oss-120b | **265** | **47** | **21** | **38** | 16 of 40 | 456 |
| Nemotron 3.5 Lightning | none | **47** | none | none | 1 of 40 | 9,633 |
| Mistral 5 Nano | none | none | none | none | 0 of 40 | 10,000 |
| DeepSeek V4.1 Flash | not asked: its host refused every call | | | | | |

Nemotron and Mistral nearly always ran out of room before they answered. The games will be played by Inkling 2 Mini and gpt-oss-120b. But this world stands on the world with homes, where swarms use up what they live on within days
(`native_offers.md`), so that has to be mended first.
