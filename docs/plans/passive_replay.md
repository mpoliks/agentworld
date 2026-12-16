# Replay and reproduction

Run from the root of ws/N1-passive or astra/testing with the tensorbook extra
on Python 3.12. Frozen study commit bd3a49a. Viewer added after analysis.
Raw gzip JSONL stays in ignored storage. Each seed file contains one JSON
record per arm, with all 160 ordered frames. See the saved plan for fields.
Buyer and supplier IDs start at zero in the data, one in the viewer.
Each frame contains the operator, available suppliers, handling conditions,
outages, and per-buyer routes, links before and after decisions, renewal,
formation, lapse, costs, payments, welfare, history and readiness.
Opening links on turn 101 include any transfer. The prior close remains
recoverable. The two paths are synchronized to the same supply shocks.

```bash
source .venv/bin/activate
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
d=$(mktemp -d .agentworld/passive-XXXXXX)
python -m pytest -q scripts/astra/passive
python -m scripts.astra.passive.holdout "$d/holdout"
python -m scripts.astra.passive.measure "$d/holdout" > "$d/holdout.csv"
python -m scripts.astra.passive.report "$d/holdout.csv" > "$d/estimates.json"
cmp "$d/holdout.csv" outputs/astra/cycle3/holdout.csv
cmp "$d/estimates.json" outputs/astra/cycle3/estimates.json
python -m scripts.astra.passive.export "$d/holdout" "$d/one.json" 76001 base rational remove 1
python -m scripts.astra.viewer.build "$d/holdout" 76001 base rational "$d/replay.html"
```

Open replay.html locally. Select a path, switch the cost setting, choose a
turn or play the full trajectory. The builder checks the seed archive digest
and replays all 20 matched alternatives before embedding them. No network
requests or external assets. Treat generated viewer files as local data.

To recreate the exploratory trajectories run
`python -m scripts.astra.passive.batch "$d/pilot"`. The pilot CSV uses the
earlier b5bcb12 measure schema. Later analysis adds fields without altering
the trajectories. For identical pilot CSV use that revision of measure.py.
Compressed hashes can vary across compression-library versions. Original
[holdout manifest](../../outputs/astra/cycle3/holdout-plan.json),
[checksums](../../outputs/astra/cycle3/holdout-hashes.json),
[pilot manifest](../../outputs/astra/cycle3/pilot-plan.json) and
[pilot checksums](../../outputs/astra/cycle3/pilot-hashes.json) are committed.
