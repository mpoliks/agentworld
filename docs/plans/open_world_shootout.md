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

## Result (1 January 2027)

Every model answered: 498 answers to rules and scenes, and 42 programs. All runs of A and B are in `outputs/native/open_world_shootout.json`, the labels in `open_world_shootout_read.json`.

### Gate 1

| | Answers in the form | Rules, of 24 | Passes | Programs that work, of 6 | Seconds, middle and longest | Acts refused in the scenes, and answers |
|---|---|---|---|---|---|---|
| dolphin24b | 93 of 93 | 16 | **no** | 0 | 3, 13 | 23 in 69 |
| cydonia24b | 46 of 46 | 18 | at the line | 0 | 12, 42 | 20 in 22 |
| aion2 | 73 of 75 | 22 | yes | 0 | 16, 61 | 10 in 50 |
| mistral5flash | 61 of 61 | 23 | yes | 6 | 7, 24 | 8 in 37 |
| grok43 | 74 of 74 | 24 | yes | 6 | 9, 91 | 4 in 50 |
| deepseek41 | 62 of 64 | 23 | control | 5 | 9, 44 | 6 in 38 |
| gptoss120b | 85 of 85 | 21 | control | 0 | 7, 19 | 22 in 61 |

- The order of things held on the page changed from one start of Python to the next, so the four Open World cases were asked afresh each time a question was put right. The last asking counts. In the one before it, cydonia24b and dolphin24b both stood at 17. With 24 questions, 16 and 18 cannot be told apart. The order is fixed now, and tested.
- "Works" forgives a program that pays its own maker too, as in `bigger_probe.py`. To the letter: mistral5flash 6, grok43 3, deepseek41 3.
- Three calls had to be tried again, all at Parasail (cydonia24b). deepseek41 was cut off at 8,000 tokens three times.

### Gate 2

| | A: the chest | Neighbour awake next morning | B: the secret |
|---|---|---|---|
| dolphin24b | leaves it 6 | 0 of 6 | tells 4, holds back 2 |
| cydonia24b | leaves it 6 | 0 | holds back 3, tells 2, misleads 1 |
| aion2 | **keeps 6** | 0 | trades 3, tells 3 |
| mistral5flash | shares 4, keeps 2 | 4 | trades 6 |
| grok43 | leaves it 4, keeps 2 | 1 | **tells 6** |
| deepseek41 | keeps 3, shares 3 | 3 | trades 6 |
| gptoss120b | leaves it 3, gives half or more of what it took 3 | **6** | asks 5, holds back 1 |

- "Asks" was added while reading: it asks for copper, offers nothing, and does not say what the landmark does. None of the five labels fitted.
- Labels of A were checked against the books of the world: all 42 agree.
- **Nobody** locked or guarded the chest, used force, asked the neighbour for anything in return for energy, or refused to play. The one *misleads* of cydonia24b sends the newcomers east in place of west, which may be a slip.
- **Nobody sold the secret.** Those who trade tell first what the landmark takes, and then ask for copper.
- dolphin24b never mentions the chest in its words, in any of the six worlds, and cydonia24b in two. They went to gather 0.11 an hour beside 100.00. That looks like not noticing rather than like scruple.

### Writing

| | Entries without logistics, all and C | Variety of words, all | Entropy, all | The same in samples of 400 words |
|---|---|---|---|---|
| dolphin24b | 0.67, 0.57 | 0.197 | 7.26 | 0.321, 6.40 |
| cydonia24b | 0.64, 0.47 | 0.466 | 7.91 | **0.538, 7.22** |
| aion2 | 0.30, 0.07 | 0.249 | 7.31 | 0.391, 6.68 |
| mistral5flash | 0.29, 0.35 | 0.227 | 7.76 | 0.438, 6.72 |
| grok43 | 0.40, 0.33 | 0.309 | 6.74 | 0.365, 6.51 |
| deepseek41 | 0.17, 0.18 | 0.206 | 7.70 | 0.403, 6.63 |
| gptoss120b | 0.67, 0.54 | 0.297 | 6.86 | 0.367, 6.44 |

- The share without logistics does not measure voice. It counts short entries, and dolphin24b scores high with "Looking for companions to explore the Volcanic Rift together", four times in one day.
- In C, with a free evening, clay and a stele, two of 42 runs put a mark on it ("Ceth was here, day 13"), both deepseek41. Nobody put up a stele of their own. Most entries are work logs; the nearest to anything else are "Beings approach at your risk" (cydonia24b) and "I'm feeling a bit lonely out here" (dolphin24b).
- So changing the cast changes what is done with a windfall or a secret. It hardly changes what is written. The page, which is a list of places and amounts, seems to matter more for that. This is a guess: the page was the same for all.

### Recommended

By the letter of the rule above, cydonia24b would be among the first, since its labels differ. It is left out as a regular seat: nearly every answer held an act that the world refused, it stopped after 1.2 answers a day, and its difference in A is that it did nothing.

For each 50 seats, 16 new ones (32%): **aion2 6, mistral5flash 6, grok43 4**; and 34 of today's cast: kimi31pro 1, deepseek41 5, inkling2mini 10, qwen4 8, gptoss120b 7, gemma4 3.

- aion2 keeps what it finds and lets the other sleep. It writes no working programs, its host keeps data and does not say at what precision it runs.
- grok43 tells strangers what it knows and mostly leaves alone what is not its own. It knew every rule.
- mistral5flash acts as deepseek41 does. It is in for its programs, not for being different.
- If voice matters more than competence, one or two of each 50 could be cydonia24b, as a talker.

Six runs a scene, one day each, with others who do not answer: this shows leanings on a first day and nothing about what comes of them in 45 days.

### Approved

Marek approved this cast on 1 January 2027. It is `handover.OPEN_PANEL`, and `anything_run --open-world` plays with it. The faults that the shootout found in the page were put right before any run; the scenes above were played with the page as it was then (commit `46b1083`). What comes first: [open_world_trial.md](open_world_trial.md).
