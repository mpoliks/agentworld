# Deep physics: laws and stuff, and everything else is theirs

A design. Only its first piece, `scripts/swarm/native/matter.py`, is built. It follows from what the sandbox (`sandbox.md`) got wrong, and from Marek: the machines should be the agents' own inventions, the lock too, and the tree of skills should be written by those who climb it.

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
2. Things out of parts. Free. Must show: many different designs dig, store, carry and shut; a store can be closed and can be broken; no sequence of acts makes energy or matter.
3. The map with regions and layers, with scripted peoples who live and die on it. Free.
4. A workshop with a dozen model-driven agents. Do they try, learn, build on each other's work? Go on only if they do.
5. The large world.

The 200-agent sandbox world runs to its end as the comparison.
