# Full records of the hosted games

Everything the agents said, thought, wrote and did, for every game run on hosted models: 157 game records of the first round, later ones, and 466 pilot
games, in compressed archives (about 60 MB; much larger once open). Short results are in the other `outputs/` folders,
and what they mean is in `docs/plans/`.

To open one: `tar xJf outputs/records/native.tar.xz -C some-new-folder`

| Archive | What it holds | Written up in |
|---|---|---|
| `native` | The agents' own world, 12 agents, 30 days | `docs/plans/native_world.md` |
| `native-things` | Needs made of composed things (`things2`), the harder world (`harsh2`), and their first starts | `docs/plans/native_things.md`, `native_harsh.md` |
| `native-hive` | The world of swarms: many minds and one mind, 30 days each | `docs/plans/native_hive.md` |
| `commons` | The valley with an assembly, offices, undertakings and Nature, with stopped games | `docs/plans/firm_commons.md` |
| `state`, `pacts`, `lasting` | Long-running firms: a bank and a state, shared pages and agreements, paid desk space | `docs/plans/firm_state.md`, `firm_pacts.md`, `firm_lasting.md` |
| `teams`, `crews` | The staff test (36 games) and its trials; a trial with larger crews | `docs/plans/firm_teams.md`, `firm_crews.md` |
| `bidding`, `costly` | Paid thinking, by bidding and at a set price, with earlier versions that were replaced | `docs/plans/firm_bidding.md`, `firm_thinking.md` |
| `economy`, `economy-both`, `society` | The first firm economies, up to 60 agents | `docs/plans/firm_scale.md`, `firm_society.md` |
| `hosted-pilots` | The firm-takeover pilots. DeepSeek was stopped at 31 of 80 games and Nemotron played practice only | `docs/plans/firm_hosted.md` |
| `native-homes-games` | Swarms with homes: the pilot, and 24 games on six maps, all at once or in turns, offered goods set aside or not | `docs/plans/native_offers.md`, `native_turns.md` |
| `native-sandbox` | The sandbox: a first trial, 100 beings for 100 days, and the trial of machines (14 beings, 11 days). Costs were taken out | `docs/plans/sandbox.md` |
| `native-sandbox-200` | The sandbox with machines: 200 beings, 84 days. Costs were taken out | `docs/plans/sandbox.md` |
| `native-sandbox-200-events.jsonl.xz` | The same world as a plain list of its events, one JSON line each in their order, 108,392 in all, for looking up who gave what to whom. Without thoughts, programs' code and costs. SHA-256 when unpacked: `4677f8db973d2f5f4f4b4df54bd0599b0eeb68cf268d759e1551eff01aa6439` | `docs/plans/sandbox.md` |
| `mornings-*` | The open worlds as they stood each morning: the sandbox of 200 (days 2 to 85) and of 100, and six workshops of the deep world. Any of them can be loaded, split and carried on: `scripts/swarm/native/mornings.py` | `docs/plans/sandbox.md`, `docs/plans/deep_physics.md` |
| `mornings-sandbox-grown-1201*.tar.xz` | The first of the eight worlds of 50 for the study of what survives when every mind is replaced: mornings 2 to 41, and 41 to 61 in each of its four versions, played at 89755a9. Its events, without thoughts and costs, are in `outputs/native/whole/grown-1201.json` (SHA-256 `4a77c1f043fe4bbc46bb85f3aa75e56b69666d24b03fea183fc22da0e7ded186`) | `docs/plans/handover.md` |
| `native-sandbox-replies` | Every reply in full for the four sandbox worlds, with its day, look, being and model: whole thoughts, every act as it was written, and every memory a being wrote for itself, which the event logs leave out | `docs/plans/sandbox.md` |
| `native-deep` | The workshops of the deep world: event logs, and every reply in full as above | `docs/plans/deep_physics.md` |
| `native-small-tests` | What models wrote in the tests before the games (trade, homes, joint works, the two model screens, bigger models), and the first homes trials that were stopped | `docs/plans/native_offers.md`, `sandbox.md` and others |

Folders ending in `-first`, `-second`, `-trial` or `-stopped` are earlier or broken versions, kept for completeness and not
part of any result. The names people have in these games were invented by the models. The model provider's request ids were
taken out of the pilots; nothing else was changed. In the event logs of the sandbox and deep worlds a thought is cut at 600
characters, so the full replies are in archives of their own. In those, a reply without a day is a ruling on an invention, or
belongs to a last day that was not finished. For the other games the raw reply caches are not here.

Animated replays, to open in a browser: `outputs/native/replay.html` and `outputs/firms/commons/replay-ventures2.html`.
