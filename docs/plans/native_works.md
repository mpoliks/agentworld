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
