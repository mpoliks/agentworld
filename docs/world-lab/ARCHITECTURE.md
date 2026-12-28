# Two views of one history

The Observatory compares distributions. The World inspects the same observations at participant level. Both use a shared selection of history, weather, policy and pair. Changing a view never advances the economy.

## Shipped adapter · A1

`expedition.py` → `build.py` → version 1 snapshot embedded in `index.html`. Edit `shell.html` and rebuild. The static file works offline. There is no backend or telemetry. Run these checks from this directory.

```sh
python3 build.py
python3 build.py --check
node check.cjs
```

The snapshot stores a study ID, evidence origin and a seed-indexed sequence of 64 independent pairs. W and L encode successful and unsuccessful voyages. S denotes rough weather and staying ashore. All-rough and work-ashore controls have deterministic settlements. The builder checks both weather regimes against all eight original measures for every history and checks the published summary byte for byte. The UI test exercises calculations and selection logic with a minimal DOM stub.

Positions are row-major indices. Signal, decision and settlement are reconstructed phases of one trial. There are no measured routes, conversations, multi-day histories or human decisions here.

## Next adapter · persistent worlds

1. **Manifest** records protocol revision, engine revision, evidence type, run ID, arm, independent seed, parent checkpoint, initial institutions, decision source by seat and observation window. Use distinct origins for hypothetical previews, scripted runs and model runs. Reject unknown versions. Never combine origins by default.
2. **Observer** reads immutable snapshots and event copies outside the engine log. It cannot consume game randomness, add log entries or reveal hidden state to players. Replay with observation enabled and disabled must give identical state hashes.
3. **Storage** indexes chunks by run, tick and ordinal. Keep periodic state checkpoints and ordered changes between them. Each event references actors, physical changes, affected assets, prior events and an optional reviewed dialogue excerpt ID. Exclude credentials, private conversations, unreviewed replies and operational accounts from exports.
4. **Projections** derive the map and statistical tables from the same events. A selected statistic links to its contributing events, then to relevant actors and reviewed text. Missing evidence is unavailable, never zero. A branch from a recorded state receives its own hypothetical run ID.
5. **Matched comparison** uses common physical laws and independently indexed shocks for Genesis and Inheritance. Record the age and provenance of inherited assets. Separate scripted human proxies from actual human choices. Within each start, compare takeover with a continuing baseline. Match elapsed time from takeover and cluster uncertainty by independent founding history.
6. **Public delivery** keeps the GitHub checkpoint and downloadable snapshot separate. Refresh the snapshot only after validating new adapters. Future live views must display their latest complete tick and connection status. Private operations require separate storage and access control.

## Measures to qualify before presenting results

Track physical production and consumption separately from nominal turnover. Measure survival, wealth distribution and mobility at the participant level. Record ongoing authority over unspecified future decisions, its revocation and subsequent output to study firm boundaries. Trace delayed obligations, actual repayments and resale of claims across distinct parties to study lift. Report verification effort and failed deals alongside successful coordination. Require two independent readings of candidate institutions and preserve disagreement. None of these classifications should appear as player actions.
