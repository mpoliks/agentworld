"""Zero-cost scale benchmark & WORLD LAB replay generator for Open World v3 (150 beings x 95x95).

Usage:
    .venv/bin/python -m scripts.swarm.native.open_world_check --people 150 --days 20 --seed 2001 --save outputs/native/whole/open-world-preview-2001.json
"""

from __future__ import annotations

import argparse
import json
import random
import time
from collections import Counter
from pathlib import Path

from scripts.swarm.native.open_world import (
    BIOME_NAMES,
    COMPOUND_RECIPES,
    OpenWorld,
)
from scripts.swarm.native.sandbox import E, dist


def run_preview(seed: int = 2001, people: int = 150, days: int = 20, save_path: Path | None = None) -> dict:
    """Run a realistic scripted Open World v3 simulation exercising biomes, anomalies, synthesis, steles, signals, and relays."""
    t0 = time.time()
    w = OpenWorld(seed, people=people)
    w.engineer = lambda text, shares: (
        {"signal": 0.75} if "signal" in text.lower() else {"live": 0.70} if "shelter" in text.lower() else {"dig": 0.55, "go": 0.55},
        "offline open-world engineer",
    )
    rng = random.Random(f"{seed}:script_open")

    # Initial Day-1 morning snapshot so WORLD LAB renders frames 1..days cleanly
    w.note(
        "day",
        people={p.name: [list(p.at), int(p.awake), p.has[E], len(p.memory)] for p in w.living()},
        left=sum(s["left"] for s in w.sites.values() if s["what"] == E),
        programs={z.n: [list(z.at), {t: n for t, n in z.has.items() if n}, z.strength(), int(bool(z.lock)), z.carrier] for z in w.programs.values() if not z.gone},
    )

    known_sites = list(w.sites)
    for _ in range(days):
        living = w.awake()
        for p in living:
            # 1. Gather energy if below safe threshold
            if p.has[E] < 1600:
                e_sites = [at for at in known_sites if w.sites[at]["what"] == E and w.sites[at]["left"] > 200 and dist(at, p.at) <= 12]
                if e_sites:
                    target = min(e_sites, key=lambda a: dist(a, p.at))
                    if dist(p.at, target) > 0:
                        w.act(p.name, {"do": "move", "to": f"{target[0]} {target[1]}", "what": "", "units": 0, "text": ""})
                    if tuple(p.at) == target:
                        w.act(p.name, {"do": "gather", "to": "", "what": "", "units": 6, "text": ""})
                    continue

            # 2. Explore / inspect nearby anomaly or activate it if holding required matter
            near_anom = min(w.anomalies.values(), key=lambda a: dist(a.at, p.at), default=None)
            if near_anom and dist(p.at, near_anom.at) <= 8:
                if dist(p.at, near_anom.at) > 2:
                    w.act(p.name, {"do": "move", "to": f"{near_anom.at[0]} {near_anom.at[1]}", "what": "", "units": 0, "text": ""})
                if dist(p.at, near_anom.at) <= 2:
                    if p.name not in near_anom.inspected_by:
                        w.act(p.name, {"do": "inspect", "to": near_anom.name, "what": "", "units": 0, "text": ""})
                    for mat, need_qty in near_anom.need.items():
                        if p.has[mat] >= 100 and near_anom.has[mat] < need_qty:
                            amt = min(p.has[mat], need_qty - near_anom.has[mat]) / 100.0
                            w.act(p.name, {"do": "give", "to": near_anom.name, "what": mat, "units": amt, "text": ""})

            # 3. Gather biome-native raw matter & occasionally synthesize compounds
            m_sites = [at for at in known_sites if w.sites[at]["what"] != E and w.sites[at]["left"] > 200 and dist(at, p.at) <= 10]
            if m_sites and rng.random() < 0.55:
                target = rng.choice(m_sites)
                if dist(p.at, target) > 0:
                    w.act(p.name, {"do": "move", "to": f"{target[0]} {target[1]}", "what": "", "units": 0, "text": ""})
                if tuple(p.at) == target:
                    w.act(p.name, {"do": "gather", "to": "", "what": "", "units": 4, "text": ""})

            # Try a real synthesis when holding matching inputs
            for (ma, mb) in COMPOUND_RECIPES:
                if p.has[ma] >= 100 and p.has[mb] >= 100 and p.has[E] >= 400:
                    w.act(p.name, {"do": "combine", "to": "", "what": f"{ma} and {mb}", "units": 1, "text": ""})
                    break

            # 4. Occasionally post a physical stele or co-sign one nearby
            near_stele = next((r for r in w.writings.values() if not r.gone and getattr(r, "posted", False) and r.at and dist(r.at, p.at) <= 2), None)
            if near_stele and p.name not in {h for h, _ in near_stele.lines} and rng.random() < 0.25:
                w.act(p.name, {"do": "sign", "to": near_stele.name, "what": "", "units": 0, "text": f"Witnessed in the {w.biomes.info(p.at)['label']}."})
            elif not near_stele and rng.random() < 0.015:
                mat = next((m for m in ("pigment", "clay", "stone", "timber", "fibre") if p.has[m] >= 100), None)
                if mat:
                    w.act(p.name, {"do": "write", "to": "stele", "what": mat, "units": 0, "text": f"{p.name}'s cairn in the {w.biomes.info(p.at)['label']}."})

            # 5. Local speech to neighbors
            if rng.random() < 0.08:
                b_label = w.biomes.info(p.at)["label"]
                w.act(p.name, {"do": "say", "to": "all", "what": "", "units": 0, "text": f"Passing through the {b_label}; watching the horizon."})

        w.end_day()

    w.audit()
    elapsed = round(time.time() - t0, 2)
    counts = Counter(e["kind"] for e in w.log)
    biomes_pop = Counter(w.biomes.at(p.at) for p in w.living())
    summary = {
        "seed": seed,
        "people": people,
        "size": w.size,
        "days": days,
        "elapsed_sec": elapsed,
        "sec_per_day": round(elapsed / max(1, days), 3),
        "awake_end": len(w.awake()),
        "living_end": len(w.living()),
        "biomes_inhabited": len(biomes_pop),
        "biome_counts": {b: biomes_pop.get(b, 0) for b in BIOME_NAMES},
        "anomalies_total": len(w.anomalies),
        "anomalies_inspected": sum(bool(a.inspected_by) for a in w.anomalies.values()),
        "anomalies_activated": sum(a.activations for a in w.anomalies.values()),
        "compounds_made": sum(1 for e in w.log if e["kind"] == "combine" and e.get("outcome") != "nothing"),
        "steles_posted": counts["post"],
        "charters_signed": counts["sign"],
        "local_says": counts["say"],
        "leaked_total": round(sum((e["beings"] + e["machines"] + e.get("ground", 0)) for e in w.log if e["kind"] == "leak") / 100.0, 1),
    }

    if save_path:
        game = {
            "name": f"open-world-{seed}",
            "demo": True,
            "seed": seed,
            "size": w.size,
            "open_world": True,
            "biomes": w.biomes.grid(step=max(2, w.size // 32)),
            "minds": {p.name: "script" for p in w.people.values()},
            "sites": {
                f"{at[0]},{at[1]}": {"what": s["what"], "rich": round(s["most"] / 3000, 2), **({"deep": s["deep"]} if s.get("deep") else {})}
                for at, s in w.sites.items()
            },
            "log": w.log,
        }
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_text(json.dumps(game, separators=(",", ":")))
        summary["saved_path"] = str(save_path)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=2001)
    parser.add_argument("--people", type=int, default=150)
    parser.add_argument("--days", type=int, default=20)
    parser.add_argument("--save", type=Path, default=None)
    a = parser.parse_args()
    print(json.dumps(run_preview(seed=a.seed, people=a.people, days=a.days, save_path=a.save), indent=2))


if __name__ == "__main__":
    main()
