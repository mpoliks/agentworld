"""Zero-cost 16-seed, 50-day calibration sweep for Agentic Economy v2.

Implements the exact single-lever + combined calibration protocol recommended in
docs/research/crews-v2-review.md and docs/plans/agentic_economy_v2.md:
- Single-lever leakage sweep: 0%, 3%, 5%, 8% (buffers 10E / 5E / 0E ground)
- Single-lever spring depth sweep: SPRINGS 8 vs 6 (at FILLS 90000)
- Single-lever aquifer refill sweep: FILLS 90000 vs 75000 (at SPRINGS 8)
- Combined v2 arms: (3% / 5% leak, FILLS 90000, SPRINGS 6, 4 relays rotating every 10d)
  at payout scales 0.0, 0.5, 1.0
- Matched strategy controls: hand-only, wind-only (no deep wells), 6-owner crew,
  crews everywhere, and relay-hauling crews
- Also saves one compact 30-day scripted v2 replay for WORLD LAB visual QA when --save-replay is passed.

Usage:
    .venv/bin/python -m scripts.swarm.native.crews_v2_calibrate
    .venv/bin/python -m scripts.swarm.native.crews_v2_calibrate --maps 4 --days 30
"""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, median

from scripts.swarm.native.crews import CrewsGround
from scripts.swarm.native.crews_check import GOOD, MAPS, MASS, MOST, SOME, Player
from scripts.swarm.native.sandbox import E, dist

DAYS_DEFAULT = 50
# Map-1650-calibrated job efficiencies (slightly lower than flat 0.60 where real models built modest designs)
REALISTIC_EFF = {"dig": 0.55, "go": 0.55, "deep": 0.55, "wind": 0.55, "sun": 0.45, "fire": 0.55, "build": 0.50}


class V2Player(Player):
    """Extends scripted Player with wind-only mode and multi-region Relay delivery."""

    def __init__(self, w, name, way):
        super().__init__(w, name, way)
        self.furnace = None
        self.couriers: list = []

    def day(self):
        if self.way == "wind":
            self._wind_day()
            return
        super().day()
        if self.way == "relay" and self.w.relays:
            self._relay_step()

    def _wind_day(self):
        """Capitalized wind + surface-matter player with NO deep wells (tests whether scarcity precedes deep extraction)."""
        w, p = self.w, self.p
        if p.has[E] > 75:
            w.spend(p, 75, "thinking")
        self.home = self.home or self.best(E) or tuple(p.at)
        mine = [z for z in w.mine(p) if z.n in self.goes]
        self.direct(mine)
        if p.has[E] >= 300 and sum(self.stock().values()) >= MASS and len(mine) < MOST:
            digs = sum(w.sites[a]["what"] != E for a in self.goes.values())
            if digs < 2:
                self.another(mine)
            else:
                # Build a wind turbine on home tile instead of a deep well
                if self.go(self.home) and self.do(do="build", to="new", what=self.parts(MASS), text="wind").startswith("You put in"):
                    z = w.programs[len(w.programs)]
                    self.goes[z.n] = self.home
                    self.do(do="give", to=z.name, what=E, units=1)
        digs = sum(w.sites[a]["what"] != E for a in self.goes.values())
        if not (p.has[E] >= 600 and digs < 2 and self.work(*self.solid)):
            self.work(E)

    def _relay_step(self):
        """Supply nearby Relays only when energy is safely above buffer (never starving survival)."""
        w, p = self.w, self.p
        near_relay = min(w.relays.values(), key=lambda x: dist(p.at, x.at), default=None)
        if near_relay is None or dist(p.at, near_relay.at) > 10 or p.has[E] < 1000:
            return
        # Build a fire furnace once we have >= 3 machines + coal + (ore or sand) nearby
        has_fuel = any(w.sites[a]["what"] == "coal" for a in self.knows) and any(w.sites[a]["what"] in ("ore", "sand") for a in self.knows)
        if self.furnace is None and len(self.goes) >= 3 and sum(self.stock().values()) >= MASS and p.has[E] >= 1200 and has_fuel and self.do(do="build", to="new", what=self.parts(MASS), text="fire").startswith("You put in"):
            self.furnace = w.programs[len(w.programs)]
            self.do(do="give", to=self.furnace.name, what=E, units=1)

        # Feed furnace and harvest iron/glass when right beside it
        if self.furnace and not self.furnace.gone and dist(p.at, self.furnace.at) <= 2:
            for mat in ("coal", "ore", "sand"):
                if p.has[mat] >= 200:
                    self.do(do="give", to=self.furnace.name, what=mat, units=min(6.0, p.has[mat] / 100))
            for refined in ("iron", "glass"):
                if self.furnace.has[refined] >= 100:
                    self.do(do="take", to=self.furnace.name, what=refined, units=self.furnace.has[refined] / 100)

        # Deliver directly needed material to a nearby Relay (within 10 tiles) using walking crew or short trip
        deliverable = [(m, min(p.has[m], max(0, q - near_relay.has[m]))) for m, q in near_relay.need.items() if p.has[m] >= 100 and near_relay.has[m] < q]
        if deliverable and p.until < 12 and p.has[E] >= 1100 and self.go(near_relay.at):
            for m, amt in deliverable:
                if amt >= 100 and p.has[m] >= amt:
                    self.do(do="give", to=near_relay.name, what=m, units=amt / 100)
            return

        # Only dig extra relay feedstock when energy is high (>= 1400) so survival never drops
        if p.has[E] >= 1400:
            wants = []
            for m, q in near_relay.need.items():
                if near_relay.has[m] >= q:
                    continue
                if m == "iron":
                    wants.extend(["ore", "coal"])
                elif m == "glass":
                    wants.extend(["sand", "coal"])
                else:
                    wants.append(m)
            if wants:
                self.work(*dict.fromkeys(wants))


def _run_one(job: tuple) -> dict:
    seed, way, everybody, days, world_kwargs, realistic = job
    w = CrewsGround(seed, **world_kwargs)
    if realistic:
        w.engineer = lambda text, shares: ({k: REALISTIC_EFF.get(k, GOOD) for k in w.jobs if k in text.split()}, "")
    else:
        w.engineer = lambda text, shares: ({k: GOOD for k in w.jobs if k in text.split()}, "")

    start = {p.name: p.has[E] for p in w.living()}
    may = sorted(n for n in start if any(w.sites[a]["what"] not in (E, "salt") for a in V2Player(w, n, "crew").knows) and V2Player(w, n, "crew").best(E))
    some = may if everybody else [may[i * len(may) // SOME] for i in range(min(SOME, len(may)))]
    players = {n: V2Player(w, n, way if n in some else "hand") for n in start}

    awake_daily: list[float] = []
    dry_region_days = 0
    while w.day <= days:
        for p in w.awake():
            players[p.name].day()
        w.end_day()
        awake_daily.append(len(w.awake()) / len(start))
        for s in w.stores:
            depth = 12.0 * (1.0 - s["left"] / s["most"])
            if depth >= w.spring_depth:
                dry_region_days += 1

    # Full conservation audit (people + machines + ground + relays)
    w.audit()
    relay_events = [e for e in w.log if e["kind"] == "relay"]
    relay_created = sum(e["reward"] for e in relay_events)
    expected_relay = sum(
        round((4800 if any(m in ("iron", "glass") for m in e["need"]) else 2400) * w.relay_payout_scale)
        for e in relay_events
    )
    assert relay_created == expected_relay, (relay_created, expected_relay)

    leak_events = [e for e in w.log if e["kind"] == "leak"]
    leaked_beings = sum(e["beings"] for e in leak_events) / 100.0
    leaked_machines = sum(e["machines"] for e in leak_events) / 100.0
    leaked_ground = sum(e.get("ground", 0) for e in leak_events) / 100.0

    # End wealth (being energy + owned machine energy - start)
    end_energy = sorted(w.people[n].has[E] / 100.0 for n in start)
    wealth = {
        n: (w.people[n].has[E] + sum(z.has[E] for z in w.programs.values() if z.by == n and z.n > 6 and not z.gone) - e) / 100.0
        for n, e in start.items()
    }
    sorted_w = sorted(wealth.values())
    q25_idx = max(0, len(sorted_w) // 4)
    owner_wealth = mean(wealth[n] for n in some) if some else 0.0
    hand_wealth = mean(wealth[n] for n in start if n not in some) if len(some) < len(start) else mean(sorted_w)
    store_fill_end = sum(s["left"] for s in w.stores) / sum(s["most"] for s in w.stores)

    return {
        "seed": seed,
        "awake_d1_15": mean(awake_daily[:15]),
        "awake_d50": awake_daily[-1],
        "awake_resident_days": sum(awake_daily),
        "p25_energy": end_energy[q25_idx],
        "median_wealth": median(sorted_w),
        "p25_wealth": sorted_w[q25_idx],
        "owner_wealth": owner_wealth,
        "hand_wealth": hand_wealth,
        "machines_end": sum(not z.gone for z in w.programs.values()),
        "machine_energy_end": sum(z.has[E] for z in w.programs.values() if not z.gone) / 100.0,
        "store_fill_end": store_fill_end,
        "dry_region_days": dry_region_days,
        "leaked_total": round(leaked_beings + leaked_machines + leaked_ground, 1),
        "leaked_beings": round(leaked_beings, 1),
        "leaked_machines": round(leaked_machines, 1),
        "relay_completions": len(relay_events),
        "relay_payout": round(relay_created / 100.0, 1),
        "relay_recipients": len({e["by"] for e in relay_events}),
    }


def _summarize(rows: list[dict], baseline_d1_15: dict[int, float] | None = None) -> dict:
    early_drops = []
    if baseline_d1_15:
        early_drops = [round((r["awake_d1_15"] - baseline_d1_15[r["seed"]]) * 100, 2) for r in rows]
    flagged_10pp = sum(d < -10.0 for d in early_drops)
    return {
        "maps": len(rows),
        "awake_d1_15_mean": round(mean(r["awake_d1_15"] for r in rows), 3),
        "early_d1_15_delta_pp_min": min(early_drops) if early_drops else 0.0,
        "flagged_over_10pp_early_drop": flagged_10pp,
        "awake_end_mean": round(mean(r["awake_d50"] for r in rows), 3),
        "awake_end_min": round(min(r["awake_d50"] for r in rows), 3),
        "awake_res_days": round(mean(r["awake_resident_days"] for r in rows), 2),
        "owner_wealth": round(mean(r["owner_wealth"] for r in rows), 1),
        "hand_wealth": round(mean(r["hand_wealth"] for r in rows), 1),
        "median_wealth": round(mean(r["median_wealth"] for r in rows), 1),
        "p25_wealth": round(mean(r["p25_wealth"] for r in rows), 1),
        "machines_end": round(mean(r["machines_end"] for r in rows), 1),
        "machine_energy_end": round(mean(r["machine_energy_end"] for r in rows), 1),
        "store_fill_end": round(mean(r["store_fill_end"] for r in rows), 3),
        "dry_region_days": round(mean(r["dry_region_days"] for r in rows), 1),
        "leaked_total": round(mean(r["leaked_total"] for r in rows), 1),
        "relay_completions": round(mean(r["relay_completions"] for r in rows), 1),
        "relay_payout": round(mean(r["relay_payout"] for r in rows), 1),
    }


def build_arms() -> list[tuple[str, dict, list[tuple[str, str, bool]]]]:
    """Single-lever + combined calibration grid following docs/research/crews-v2-review.md."""
    base_strats = [
        ("hand", "hand", True),
        ("wind", "wind", True),
        ("crew6", "crew", False),
        ("crews_all", "crew", True),
    ]
    relay_strats = [*base_strats, ("relay_all", "relay", True)]
    return [
        ("v1_baseline", {"leak_rate": 0.0, "fills": 90000, "spring_depth": 8, "n_relays": 0}, base_strats),
        ("leak_3pct", {"leak_rate": 0.03, "fills": 90000, "spring_depth": 8, "n_relays": 0}, base_strats),
        ("leak_5pct", {"leak_rate": 0.05, "fills": 90000, "spring_depth": 8, "n_relays": 0}, base_strats),
        ("leak_8pct", {"leak_rate": 0.08, "fills": 90000, "spring_depth": 8, "n_relays": 0}, base_strats),
        ("springs_6", {"leak_rate": 0.0, "fills": 90000, "spring_depth": 6, "n_relays": 0}, base_strats),
        ("fills_75k", {"leak_rate": 0.0, "fills": 75000, "spring_depth": 8, "n_relays": 0}, base_strats),
        ("v2_3pct_s6_r0", {"leak_rate": 0.03, "fills": 90000, "spring_depth": 6, "n_relays": 4, "relay_payout_scale": 0.0}, relay_strats),
        ("v2_3pct_s6_r05", {"leak_rate": 0.03, "fills": 90000, "spring_depth": 6, "n_relays": 4, "relay_payout_scale": 0.5}, relay_strats),
        ("v2_3pct_s6_r10", {"leak_rate": 0.03, "fills": 90000, "spring_depth": 6, "n_relays": 4, "relay_payout_scale": 1.0}, relay_strats),
        ("v2_5pct_s6_r10", {"leak_rate": 0.05, "fills": 90000, "spring_depth": 6, "n_relays": 4, "relay_payout_scale": 1.0}, relay_strats),
    ]


def save_sample_replay(out_path: Path, seed: int = 5101, days: int = 30) -> dict:
    """Run one scripted v2 world and write a WORLD LAB-compatible game.json for live visual QA."""
    w = CrewsGround(seed, v2=True)
    w.engineer = lambda text, shares: ({k: REALISTIC_EFF.get(k, GOOD) for k in w.jobs if k in text.split()}, "")
    # Seed initial day-1 morning snapshot matching console.py's format
    w.note(
        "day",
        people={p.name: [list(p.at), int(p.awake), p.has[E], len(p.memory)] for p in w.living()},
        left=sum(s["left"] for s in w.sites.values() if s["what"] == E),
        programs={z.n: [list(z.at), {t: n for t, n in z.has.items() if n}, z.strength(), int(bool(z.lock)), z.carrier] for z in w.programs.values() if not z.gone},
        relays=[r.snapshot() for r in w.relays.values()],
    )
    players = {p.name: V2Player(w, p.name, "relay") for p in w.living()}
    while w.day <= days:
        for p in w.awake():
            players[p.name].day()
        w.end_day()
    w.audit()
    game = {
        "name": f"v2-scripted-cal-{seed}",
        "demo": True,
        "seed": seed,
        "size": w.size,
        "minds": {p.name: "script" for p in w.people.values()},
        "sites": {f"{a[0]},{a[1]}": {"what": s["what"], "rich": round(s["most"] / 3000, 2), **({"deep": s["deep"]} if s.get("deep") else {})} for a, s in w.sites.items()},
        "log": w.log,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(game, separators=(",", ":")))
    return {
        "path": str(out_path),
        "days": days,
        "relays_completed": sum(e["kind"] == "relay" for e in w.log),
        "leaked_total": round(sum((e["beings"] + e["machines"] + e.get("ground", 0)) for e in w.log if e["kind"] == "leak") / 100.0, 1),
        "awake_end": len(w.awake()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--maps", type=int, default=16, help="number of calibration seeds from MAPS (default 16)")
    parser.add_argument("--days", type=int, default=DAYS_DEFAULT, help="days per run (default 50)")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--out", type=Path, default=Path("outputs/native/crews_v2_calibration.json"))
    parser.add_argument("--save-replay", type=Path, default=None, help="optional path to write a 30-day scripted v2 replay")
    a = parser.parse_args()

    t0 = time.time()
    seeds = list(MAPS)[: a.maps]
    arms = build_arms()
    jobs = []
    index = []
    for arm_name, wkw, strats in arms:
        for s_name, way, everybody in strats:
            for seed in seeds:
                jobs.append((seed, way, everybody, a.days, wkw, True))
                index.append((arm_name, s_name, seed))

    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        raw_results = list(pool.map(_run_one, jobs))

    grouped: dict[tuple[str, str], list[dict]] = {}
    for (arm_name, s_name, _), res in zip(index, raw_results, strict=True):
        grouped.setdefault((arm_name, s_name), []).append(res)

    baseline_early: dict[str, dict[int, float]] = {}
    for s_name in ("hand", "wind", "crew6", "crews_all"):
        baseline_early[s_name] = {r["seed"]: r["awake_d1_15"] for r in grouped[("v1_baseline", s_name)]}
    baseline_early["relay_all"] = baseline_early["crews_all"]

    summary: dict[str, dict[str, dict]] = {}
    for arm_name, _, strats in arms:
        summary[arm_name] = {}
        for s_name, _, _ in strats:
            summary[arm_name][s_name] = _summarize(grouped[(arm_name, s_name)], baseline_early.get(s_name))

    report = {
        "maps": len(seeds),
        "seeds": seeds,
        "days": a.days,
        "realistic_eff": REALISTIC_EFF,
        "elapsed_sec": round(time.time() - t0, 1),
        "arms": summary,
    }
    if a.save_replay:
        report["sample_replay"] = save_sample_replay(a.save_replay, seed=seeds[0], days=30)

    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Calibration complete in {report['elapsed_sec']}s ({len(jobs)} runs, 100% audit-verified) -> {a.out}")
    for arm_name, strat_map in summary.items():
        h = strat_map["hand"]
        c = strat_map["crews_all"]
        r = strat_map.get("relay_all")
        extra = f" | relay_all: awake={r['awake_end_mean']} rel={r['relay_completions']} ({r['relay_payout']}E)" if r else ""
        print(
            f"{arm_name:16s} | hand: awake={h['awake_end_mean']:.3f} (min {h['awake_end_min']:.2f}, d1-15Δ={h['early_d1_15_delta_pp_min']:+.1f}pp, flag={h['flagged_over_10pp_early_drop']}) dry={h['dry_region_days']:4.1f} "
            f"| crews_all: awake={c['awake_end_mean']:.3f} machE={c['machine_energy_end']:5.1f} leak={c['leaked_total']:6.1f} store={c['store_fill_end']:.2f}{extra}"
        )


if __name__ == "__main__":
    main()
