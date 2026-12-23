# P1 · Parallel Factory transport for issue 17

CPU integration only. No weights, inference, rental or change to a registered study.
Run from the root with Python 3.12 and permission to bind a loopback socket.

```bash
.venv/bin/python -m pytest -q scripts/astra/parallel
.venv/bin/python -m scripts.astra.parallel.games --help
```

The test server emits seeded messages and idle actions. Two complete 51-turn
control games (816 calls) run first serially, then concurrently. A two-seed
barrier forces genuine overlap. Compare all request bodies as a multiset and
all ordered actions, memos, events, receipts and summaries per game. Elapsed
times and resulting checkpoint hashes are machine specific. This tests scheduling
and replay under deterministic replies. GPU batching may change model replies.

A STOP after turn 9 of 12 saves 72 calls. Removing it resumes with exactly
24 remaining calls, then zero on another replay. A single HTTP 503 at turn 3
leaves two complete checkpoints for that seed while the other completes 10 turns.
An explicit restart replays both and requests only the failed seed's last eight
rounds. A failed round is indivisible and can repeat successful calls from that
round. Preserve failure files and count those calls in costs. No automatic retry.

## Transport contract

The runner uses the existing Stage 3 control arm, warmup, turn order, request
seed function, Protocol2, sampling and Stage 2 checkpoint verifier. Set
`--games N` to allow at most N simultaneous games (8 requests each).
Pass --out pointing to an empty private folder outside Git, --seeds followed
by distinct integers, --port for a loopback SSH tunnel, --model for the served
name, --revision for the immutable weights revision and --configuration for
a non-secret digest of the server image, flags, quantisation and chat template.
These are operator attestations. Never expose the server publicly. No API key
or network address goes in a manifest. Local error records may include server
text and must stay private. A batch lock excludes concurrent writers. To stop
one seed between rounds create s<seed>/STOP. Use the same command after
removing STOP. Keep the same seed set and configuration. The tunnel port and
number of concurrent games can change.

The client targets [vLLM 0.20.0 structured outputs](https://docs.vllm.ai/en/v0.20.0/features/structured_outputs/).
It wraps the original schema in response_format.json_schema.schema. The
request timeout is 180 seconds and the round timeout is 300 seconds. This
pins a wire format for CPU tests. Real model, schema backend and thinking
budget compatibility still need verification on a serving image.

## Separate prospective benchmark

This runner reproduces the reasoning-off control interface only. Do not use
these fixtures as a model screen. After private coordination use one 48 GB
GPU and separate timed load tests with scripted prompts near 880 tokens.
Measure 8, 32, 64 and 128 simultaneous requests in both reasoning modes.
Verify a 2,000-token thinking cap with separate answer space. Record memory
failures, setup and warmup separately, throughput, median and p95 latency,
validity, tokens and cap hits, cost per thousand and per 408-call game.
Use observed total charges including failed calls. Report optional Qwen4
separately. Verify shutdown and storage charges. Review before screening
seeds 701–703 as explicitly requested by Marek. No training or study launch.
