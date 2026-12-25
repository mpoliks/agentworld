# Which cheap models give the most for the money?

Written before any of these calls. OpenRouter lists 143 text models at up to $0.65 for a million tokens written (25 December 2026); we had tried about ten. Several ran out of
room before they answered (`native_works.md`), although they were already told to think little.

`scripts/swarm/native/model_screen.py`: 14 models, chosen for price, a listed benchmark index or our own earlier use, **all told to think little**, on the four problems of `native_works.md`, two chains of three rounds each, 24 calls a model. We look at how far each gets from a plain first try to the
best known, how many replies hold, dollars and seconds a call. Stop at $0.60.

It is a test of writing small programs, which the sandbox needs, and not of dealing with others. For the trial of the sandbox we take the **four to six models that get furthest for their price**, of at least four makers, each with at least 90% of replies that can be read.

Correction, made while the calls ran and before any result was read: the first version said that earlier runs had let the models think at their default. They had not; the setting was "low" then too. What is new here is the range of models and hosts.

## First pass, thinking a little

`outputs/native/model_screen.json`. "Way" is the mean share of the way from a plain first try to the best known.

| Model | Way | Replies unread, of 24 | Tokens a call | Dollars for 1,000 calls | Seconds a call |
|---|---|---|---|---|---|
| Inkling 2 Mini | **0.30** | 0 | 2,630 | 0.42 | 6 |
| Muse Ember 1.1 | 0.26 | 12 | 5,388 | 1.90 | 18 |
| INTELLECT-4 | 0.26 | 6 | 4,051 | 1.66 | 28 |
| gpt-oss-120b | 0.11 | 0 | 372 | **0.08** | 3 |
| GLM 5.3 Flash | 0.09 | 9 | 5,818 | 1.09 | 45 |
| Solar Mini 4.5 | 0.07 | 0 | 4,580 | 0.56 | 11 |
| DeepSeek V4.1 Flash, Qwen4 35B, Nemotron 3.5 Lightning, Mistral 5 Nano and Flash, MiniMax M3.1 Flash | 0 | 23 or 24 | about 6,000, the limit | 0.79 to 2.71 | 9 to 44 |
| Claude Haiku 5.5, GPT-6 Luna | refused with this key ("prohibited due to a violation of provider Terms Of Service"); we do not try to get around that | | | | |

Only three can be read at least 90% of the time. So, before looking further: a second pass for nine models that allow thinking to be **switched off** (`--none`), on the same problems, for at most $0.30.

## Second pass, thinking switched off

`outputs/native/model_screen_none.json`.

| Model | Way | Replies unread, of 24 | Tokens a call | Dollars for 1,000 calls | Seconds a call |
|---|---|---|---|---|---|
| Inkling 2 Mini | 0.25 | 9 | 4,805 | 0.74 | 11 |
| Particle 1 | **0.22** | 0 | 639 | 0.35 | 2 |
| Gemma 4 26B | **0.15** | 0 | 776 | 0.19 | 3 |
| Qwen4 35B | 0.08 | 0 | 422 | **0.09** | 2 |
| DeepSeek V4.1 Flash | 0.08 | 0 | 587 | **0.09** | 2 |
| Ling 3.1 Flash | 0.07 | 0 | 439 | 0.12 | 6 |
| Hy 4.1 Flash | 0.07 | 0 | 628 | 0.16 | 16 |
| Nemotron 3.5 Lightning | 0 | 1 | 524 | 0.10 | 1 |
| Solar Mini 4.5 | 0 | 0 | 340 | 0.05 | 2 |

**Switching thinking off was the lever we had missed.** Qwen4 and DeepSeek went from no readable reply to nearly all, at a tenth of the price or less. (Inkling is the exception: it is better and cheaper thinking a little.)

**For the sandbox:** Inkling 2 Mini and gpt-oss-120b thinking a little; Particle 1, Gemma 4, Qwen4 and DeepSeek V4.1 Flash with thinking off. Six makers, all read at least 90% of the time. In place of hidden thinking, each reply begins with a few sentences "for yourself", and a being has three looks a day.

Not used: free versions, whose hosts limit how many calls a day one may make; and batch prices, which take hours to answer and cannot serve a world that moves day by day. The cheaper price for text a model has read before applies by itself where a host offers it.

Small numbers: 24 calls a model, on one kind of task. A different task could change the order.
