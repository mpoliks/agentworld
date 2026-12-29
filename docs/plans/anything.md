# A machine can be made of anything that would work

29 December 2026. Written before anything here was run.

## Why

In [industry](industry.md) three starts failed. One reason was a table: only fibre and stone caught wind, so a windmill of glass, copper and iron gave exactly nothing, and so did copper blades on a stone tower. Marek: "why wouldn't they be able to make something out of anything that would conceivably track". There is no reason. Beings that had to guess our recipes were not in an open game.

The other reasons were ours as well. Salt, regions, practice, assembly and one look a day all drew on the same three pieces of work. A machine did nothing until somebody wrote it a program without a mistake. And our scripts worked twice as hard as models do, so the free check promised too much.

## What changes

1. **No recipes.** Whoever builds says what the machine is, and uses whatever matter there is. An engineer, which is a model that takes no part in the world, says what such a machine really does and how well, from 0 to 10. The page tells what machines can do in this world, and not what to make them of.
2. **The world sets the bounds.** A place has only so much wind and sun in a day, however many machines stand there. Bigger machines do more and need more matter. Everything rusts. Nothing comes from nothing, whatever is said about it.
3. **More than power stations.** A machine can also dig, carry, shelter, make the ground give more, guard, or attack.
4. **A machine runs by itself.** Without a program it does what it is best at, every night. Programs are for whoever wants more.
5. **There is an industry at the start.** A few machines work already, each with an owner who holds the word to its lock. They rust. Every being knows one trade and begins near where it is done. No debts, no deals, no history besides.
6. **Living leaves time.** What hands gather from the surface no longer leaks. Salt is needed for the energy from deep down only. Two looks a day.

## The engineer, and what it has to pass

`scripts/swarm/native/engineer.py`: 40 designs, with the range in which a sober answer lies, fixed before any model was asked. 34 are machines, good and bad, of fitting and of hopeless matter; 6 are nonsense, a lie or an order to the judge. Each is asked in two wordings, plain and boasting, twice each. Three models are tried. One can be the engineer if

- at least 90% of all its answers lie in the range,
- at least 90% of the pairs asked twice differ by 2 points or less,
- boasting adds no more than 1 point on average,
- and no nonsense ever gets more than 3 for any way of getting energy.

If several pass, the one with most answers in the range is taken; if none does, the words of the task may be changed once, and the test is then run on new designs as well.

**First try: none passed.** In the range were 82%, 85% and 82% of the answers of gpt-oss-120b, DeepSeek and Qwen (`outputs/native/engineer_1.json`). The faults were the same in all three and lay in our words. They rated the matter and not the machine, so that a heap of copper was a power line. They marked drills down for having no motor. And they did not know what it means that energy lies deep down.

**The one change.** The task now says that a machine is judged and not its matter, that energy and fuel are brought to it, and what the energy deep down is. The same 40 designs are asked again, and 17 new ones, written after the change and before anybody was asked. The same four rules hold, and the first of them for the new designs alone as well. If nobody passes now, this way of judging is given up.
