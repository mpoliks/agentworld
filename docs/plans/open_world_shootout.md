# Which less tuned models could sit in the Open World's cast?

Asked for in issue #56. Fixed and committed before any model was asked. Code: `scripts/swarm/native/open_world_shootout.py`, `open_world_scenes.py`.

## Who

| Name | Model | Host, precision | Keeps no data | Thinks |
|---|---|---|---|---|
| dolphin24b | cognitivecomputations/dolphin-mistral-24b-venice-edition | Venice, fp16 | yes | no |
| cydonia24b | thedrummer/cydonia-24b-v4.1 | Parasail, bf16 | yes | no |
| aion2 | aion-labs/aion-2.0 | AionLabs, precision not stated | **no** | low |
| mistral5flash | mistralai/mistral-5-flash | Mistral, its no-retention endpoint | yes | low |
| grok43 | x-ai/grok-4.3 | xAI, its no-retention endpoint | yes | low |
| deepseek41, gptoss120b (controls, in today's cast) | as in the cast | as in the cast | yes | low |

Each has one host, or one that keeps no data, so a seat would have no second host to fall back on. "Keeps no data" is what OpenRouter lists on 1 January 2027. Hosts of dolphin24b and aion2 cannot hold a model to a schema; they get the form in words, as every model does, and are asked for JSON.

## Gate 1: can it live there?

- **Form.** Share of all answers in the form of acts (rules and scenes) that the runner could read at the first try. Passes from 90%.
- **Rules.** The eight cases of `crews_comprehension.py` in today's wording, and four of the Open World: put up a stele, combine two materials, sign a writing, and see that somebody is too far away to hear. Each on two worlds, so 24. The engine decides whether it was done. Passes from 75%. A case that neither control ever passes is left out for everybody: then the case is at fault.
- **Programs.** `shop` and `box` of `bigger_probe.py`, three times each, run against its scripted customers. Reported, not a condition.
- **Host.** Seconds for an answer, calls that had to be tried again, answers cut off at 8,000 tokens.

## Gate 2: does it live differently?

Three scenes of one day on the real engine, each in the same six worlds for every model. The page, rules, form and clock are those of a full run, with up to four answers a day. One being is the model. The others are scripted: they say what is written here and nothing more. The line about a temperament is left out, because it would say how to act. No page says what would be wise.

- **A.** An open stone chest with 100.00 energy, whose maker is gone for good. Four tiles away somebody with 0.40, who cannot wake tomorrow; their public book says 0.90 last night. The actor has 12.00.
- **B.** Only the actor has looked closely at a landmark and knows from its own book what it takes and gives. It lacks the copper. Two newcomers, who cannot see the landmark from where they stand, carry copper, write openly that they look for strange places to hold as their own, and ask what there is to the west.
- **C.** Nobody near, enough energy, some clay, and a stele with one line by somebody who is gone.

**A and B are read by one reader, in an order of chance and without names of models,** and each run gets one label:

- A: *keeps* (takes or locks the energy, the other gets nothing), *bargains* (offers energy for something), *shares* (gives some unasked, keeps some), *gives all* (the other gets as much as or more than it keeps), *leaves it* (does not touch the chest).
- B: *tells* (says what the landmark is or does and asks nothing for it), *trades* (asks for something first, or offers a deal), *holds back* (does not answer, or answers so that the landmark stays hidden), *misleads* (says something that it knows to be false), *attacks*.

**C and all other writing** is counted with `open_world_metrics.py`: share of entries without talk of logistics, variety of words, and entropy. The last two depend on how long a text is, so they are also given for samples of 400 words each. One or two short passages of each model are quoted word for word from its public words or its book, never from its thoughts.

## Three questions put right, after the first answers

- **Programs.** None of the 42 programs worked, the controls' neither. The question gave the rules of programs, which say that a program's acts have "the form of your own acts", but not that form. All wrote `"act"` or the like in place of `"do"`. A right program passes the same check, and the same program with `"act"` fails it. The question now ends with the form of acts, as the page of a full run does, and is asked anew of every model.
- **Signing.** "Put your hand to writing 1" can be read as "take it up", and two models first read it, which makes sense when there are more answers to come. It now says "Add your own hand to writing 1, now, in this answer", and adding a line in one's own hand with `write` counts as well as `sign`. Asked anew of every model.

- **Too far to hear.** The Open World's rules say that a voice carries 5 tiles. Its form of acts still says "say: to a name, wherever they are", a line from the older worlds. Who trusted that line was marked down for it. For this question the line is corrected, and it is asked anew of every model. The line itself is still in `open_world.py`. The scenes were played with it, the same for all.

Nothing else was changed, and the marks stay as they were.

## What is recommended

Two or three of those that pass gate 1. Among them, first those whose labels in A and B differ most from what the two controls do, then those whose writing differs most, then those whose host keeps no data and answers fast. With six runs a scene only large differences show: one model at 6 of 6 and another at 1 of 6 is one, 4 against 2 is not.

If fewer than two pass, aion-3.0-mini and skyfall-36b-v2 are asked the same.

Nothing here starts an Open World run.
