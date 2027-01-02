"""Summarize only a complete stress grid. All results are equally weighted by map."""
import json
import sys
from pathlib import Path
from statistics import mean, stdev


def summarize(root):
    rows = []
    summary = []
    for n in (50, 150):
        group = []
        for seed in range(5401, 5417):
            r = json.loads((root / f"{seed}-{n}.json").read_text())
            assert (r["seed"], r["n"], r["days"]) == (seed, n, 60)
            assert len(r["curve"]) == 14 and all(len(day) == 5 for day in r["curve"])
            for key in ("wire give", "wire take", "retired after retrieval", "recursive", "post", "use", "sign", "make"):
                assert r["counts"].get(key, 0) > 0, (key, seed, n)
            for key in ("regional_desiccation", "regional_bloom"):
                assert r["events"].get(key) == 1
            group.append(r)
            rows.append({k: v for k, v in r.items() if k != "seconds"})
        curves = [r["curve"] for r in group]
        rifts = [r["events"].get("seismic_rift", 0) for r in group]
        print(n, "rifts", sum(rifts), "maps with rifts", sum(bool(x) for x in rifts),
              "seconds", round(sum(r["seconds"] for r in group), 1))
        summary.extend([f"### {n} founders", "", "|Dawn|Mean depth|Blocked at reach 1|1.5|2|3|",
                        "|---:|---:|---:|---:|---:|---:|"])
        for i in range(14):
            depth, *blocked = [mean(xs) for xs in zip(*(c[i] for c in curves), strict=True)]
            summary.append(f"|{i+1}|{depth:.3f}|" + "".join(f"{p:.1%}|" for p in blocked))
        summary.extend(["", "First-week blocked fractions, mean ± Monte Carlo SE across 16 maps", ""])
        for j, reach in enumerate((1, 1.5, 2, 3), 1):
            values = [mean(day[j] for day in c[:7]) for c in curves]
            summary.append(f"- Reach {reach} · {mean(values):.1%} ± {stdev(values)/4:.1%}")
        summary.append("")
    return rows, "\n".join(summary)


if __name__ == "__main__":
    data, table = summarize(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    print(table)
