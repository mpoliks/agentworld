# WORLD LAB replay check · 2 January 2027

[Issue 57, workstream 5](https://github.com/mpoliks/agentworld/issues/57). Checked public, completed JSON recordings against [6788969](https://github.com/mpoliks/agentworld/commit/6788969), which includes the newcomer changes after 6ded1f2. No live games or model calls.

| Record | Events | Names over history | Frames | In-world private book fields |
|---|---:|---:|---:|---:|
| [Crews 1751](https://github.com/mpoliks/agentworld/commit/cff017c) | 21,925 | 50 | 30 | 5,276 |
| [Open 2101](https://github.com/mpoliks/agentworld/commit/6788969) | 18,339 | 79 | 30 | 4,086 |

Both returned HTTP 200 in the actual WORLD LAB handler with an in-memory request. Both reconstructed known terrain. Every frame's living roster, position, wakefulness and energy matched the following dawn snapshot. This checkout uses [GET /api/recording?id=…](../../scripts/swarm/native/console.py). It has no `/api/replay/load` route. These checks cover serialization, transport and frame contents. They do not test browser rendering or an external server.

**Privacy boundary.** Neither source triggered the recursive field or text marker checks. The public [plain format](../../scripts/swarm/native/whole_record.py) intentionally includes private **in-game journal entries**. These differ from hidden model reasoning. The validator rejects reasoning fields, provider routes, usage and billing metadata, credential markers, duplicate keys and misplaced private fields. Model aliases and a numeric `think_scale` are retained. The screen cannot rule out arbitrary sensitive prose or encoded data. An innocent collision with a protected field name can also require manual review. This tool reports failures without echoing values and never rewrites a file.

**Time boundary.** Preserve log order. Overlapping actions can have decreasing displayed hours on the same day. Require nondecreasing days, consecutive dawns 2 through 31 and no substantive actions after the final dawn. Death and lock changes can precede a snapshot. The refreshed Open World snapshot already includes arrivals logged immediately afterwards. The final two arrivals in 2101 belong to dawn 31.

## Reproduce

```sh
python -m scripts.swarm.native.validate_replay \
  outputs/native/whole/crews-bare-free-live-shared-1751.json \
  outputs/native/whole/open-2101.json
python -m pytest -q engine/tests/test_native_validate_replay.py
```

41 passed, 0 failed, 0 skipped. The source digests (SHA-256) were

- 1751 · `3fb8ee172e08b62b11f901b336d1974ca1dabc8e3e0bb3cf4f00ef8d3cba479f` (byte-identical to cff017c)
- 2101 · `f773f413ca7b8ad51f426204efc4956552d63c133c9752dfbc23689fc39b0a83`

## Legacy reviews

Both remain open and unmerged. `git cherry 6788969 1e1a675` and `git cherry 6788969 f70cd4b` show three and five unmatched patches respectively. Neither is required to load these recordings.

- [32](https://github.com/mpoliks/agentworld/pull/32) · Keep for maintainer disposition. [Marek requested a merge](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8043415721). Refresh and retest against current main first.
- [33](https://github.com/mpoliks/agentworld/pull/33) · Preserve the original screen and exact bounds. Keep open pending the [requested revision](https://github.com/mpoliks/agentworld/pull/33#pullrequestreview-6497291699), or archive with the branch intact if the maintainers retire G1. The failed screen at f70cd4b did not implement that later review.

No PR state changed.
