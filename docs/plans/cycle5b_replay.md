# Cycle 5B · Run and inspect

[Findings](cycle5b_results.md) · [scripts and menus](../../scripts/astra/cycle5b).
From the repository root, Node 18.20.8, project Python 3.12 plus SciPy.
Use a fresh directory, keep the same path for retries. Each run.py adapts
the 4B guard's file fingerprint to the appropriate worker. Do not mix
directories. Single worker, nice +12, bounded heap, RSS and system pressure,
disk, timeout and STOP checks. See [guard details](temporal_runner.md).

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
s=scripts/astra/cycle5b
py=.venv/bin/python
d=$(mktemp -d)
mkdir "$d/tables"
"$py" "$s/power.py" > "$d/tables/power.json"
"$py" "$s/run.py" "$d/bench" "$s/bench.json"
"$py" "$s/run.py" "$d/primary" "$s/primary.json"
"$py" "$s/run.py" "$d/long" "$s/long.json"
"$py" "$s/replication.py" "$d" "$d/tables"
"$py" "$s/screen/run.py" "$d/gridbench" "$s/screen/bench.json"
node "$s/screen/check.mjs" "$d/gridbench"
"$py" "$s/screen/run.py" "$d/grid" "$s/screen/pilot.json"
node "$s/screen/check.mjs" "$d/grid"
"$py" "$s/screen/report.py" "$d/grid" "$d/tables"
"$py" "$s/screen/access.py" "$d/grid" "$d/tables"
"$py" "$s/pack.py" "$d/grid" "$d/The-Next-Supplier.html"
node --input-type=module - "$d/grid/prefix.jsonl" <<'JS'
import {simulate} from './scripts/astra/cycle5/job.mjs';
import fs from 'node:fs';
const record=process.argv[2];
if(fs.existsSync(record)) throw Error('Use a new history path');
simulate({seed:99201,T:250,mode:'pair',forget:true,arms:['remove','never','rewire','random'],record});
JS
(cd "$d/grid" && shasum -a 256 prefix.jsonl) >> "$d/tables/history.sha256"
```

The first two benchmarks used seeds 98991 and 98992, .90 s at 10k and
4.725 s at 100k. Primary block summed 69.90 worker seconds with peak
67.56 MiB. Eight long continuations summed 26.73 seconds. Screen benchmark
99199 took 2.331 seconds, 76.27 MiB including recording. The 12-block
screen summed 16.26 seconds, peak 83.47 MiB. Timings include worker
startup, exclude launcher pauses and are machine-dependent. Primary
paired.csv repeats timing per arm. Do not count it twice. No GPU work.

## The next supplier · transmediale offline edition

Copy the generated HTML alone. All data and interactions run locally.
The inspector embeds 11 of the 43 policies, 12 seeds, 8 buyers and 5
turns. Inspect a recorded state, withdraw the principal, vary reserve
and deadline, then restore the observation. Rows distinguish held
credentials from purchasable access. The immediate delivery probability
uses 1−.35^k for k remaining direct contacts, without a quality threshold.
Immediate low-skill output can coexist with zero qualifying replacements.
The control changes the hypothetical menu, without modifying a recorded
trajectory or predicting later market reorganization. The budget slider
caps manual exploration at 35. Reset restores the actual reserve.

For seed 99201, prefix.jsonl stores all 250 original turns. Continue its
remove path with 0.jsonl, which contains 1,000 turns for fixed, rotate,
parallel practice, unlimited fixed and voluntary .40. Each turn records
live suppliers, sellers, links, stocks, reserve and bills. Other seeds
save compact probes locally. Do not commit the histories or bundled
HTML. The hash list identifies both local files.
