# Jev (TypeSafe) as an agent substrate

Gathered 2026-12-14 from web search and two fetched pages. This was not
checked against TypeSafe's own documentation, and Jev has not been run in the
lab yet. `lab/agentworld_lab/models/jev.py` implements what is described here.

## What Jev is

Jev is a typed-decision model. It does not write free text. Given a state and
named questions, it answers each question as one of three types:
- **choice:** a probability over named options;
- **score:** ordered levels;
- **noul:** a yes/no probability.

Marek reports that it costs orders of magnitude less per call than Claude
Haiku. No price appears on the pages read.

For the lab, this makes Jev a distinct substrate. An agent's legal moves
(pass, or a bid/ask at each price on a grid) become the options of one choice
question. The move is sampled from the returned distribution with a logged
seed, so each decision is recorded as a whole distribution, not one draw.

## Wire format (as documented by local-jev)

Source: the README of `amithgc/local-jev`, an unofficial MIT-licensed local
server. It says it is not affiliated with TypeSafe and that it implements
TypeSafe's publicly documented wire format.

- **Endpoints:** `POST /v1/systemone`, `GET /v1/models`, `GET /healthz`, `GET /docs`.
- **Local server:** default address `http://127.0.0.1:8765`.
  - No auth by default.
  - With `LOCAL_JEV_API_KEY` set, requests need `Authorization: Bearer <secret>`.
- **Request fields:**
  - `state`: a string, object or array.
  - `model`: optional.
  - `questions`: maps each name to `{type, instructions, criteria}`.
    - choice: `criteria` maps option name to description, up to 255 options.
    - score: an ordered list of up to 10 levels.
    - noul: optional `criteria.true` and `criteria.false`.
- **Response fields:**
  - `model`.
  - `answers[name]`:
    - choice: `choice`, `confidence`, `probabilities`;
    - score: `score`, `confidence`, `legend`, `probabilities`;
    - noul: `noul`.
  - `usage.input_tokens` and `usage.output_tokens`. There is no cost field.
- **Response headers:** `x-typesafe-request-id`; `x-local-jev-truncated: true` when the state was shortened.
- **Errors:** 422 (validation), 404 (unknown model), 503 `model_unavailable`.
- **Limits** (from the Atomic Chat guide): 64k tokens per request; 32k for the state plus the longest question.
- **Model names:**
  - Hosted (Atomic Chat guide): `jev-1.13.0`, with `jev-latest` and `jev-preview` resolving to it.
  - local-jev serves small local models such as `llm-qwen3.5-4b` and maps `jev-latest` to its default.
- **Sampling:** no seed or temperature field is documented. local-jev says its LLM backend is deterministic.
- **Official SDK:** `typesafe-sdk`, which reads `TYPESAFE_BASE_URL` and `TYPESAFE_API_KEY`. Call pattern: `TypeSafeClient().system_one(state=..., questions={...: Choice(...)})`. Install command not stated.
- **OpenAI-compatible endpoint:** none documented.

## Running it locally

The Atomic Chat guide (2026-09-25) found no official local download of Jev.
- **local-jev:** serves the same API, but with its own small open models, so its behaviour is not Jev's.
- **feder-cr/jev:** a Hugging Face upload whose provenance is unconfirmed. Don't treat it as TypeSafe's model until that is checked.
- **Laya:** Convai Innovations' Apache-2.0 model with a similar typed-decision interface. It is a separate model with its own SDK.

## Still to confirm before a paid run

- hosted base URL;
- hosted auth scheme (the adapter assumes a Bearer token);
- price per token;
- whether hosted Jev accepts more than 255 options or offers a seed.

## Sources

- local-jev README: https://raw.githubusercontent.com/amithgc/local-jev/HEAD/README.md
- Atomic Chat, "Jev 1.13: run locally": https://atomic.chat/blog/guides/jev-1-13-run-locally-laya
- LocalJev listing: https://www.everydev.ai/tools/localjev
- feder-cr/jev on Hugging Face: https://huggingface.co/feder-cr/jev
- TypeSafe docs, not yet read: https://docs.typesafe.ai/models and https://docs.typesafe.ai/concepts/system-one
