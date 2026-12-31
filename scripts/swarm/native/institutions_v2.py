"""Pre-registered v2 institutional scorecard for native open-physics worlds.

Reads either a committed plain record (``outputs/native/whole/<name>.json``)
or a live run folder's ``game.json`` (no pickle or Docker required). Reports
four institutional dimensions plus model-tier diagnostics:

1. Revised continuity (preserves Roberto's strict GROUND.md count alongside
   machine persistence, single-builder, non-builder, and indirect transfers).
2. Firms / enterprises (multi-builder machines, lock sharing, recurring
   supplier pairs, enterprise hubs, matter-for-energy price dispersion).
3. Credit & clearing (debt claims, physical transfers, repayment timing,
   set-off / deposit candidates for bounded manual audit).
4. Lift (candidate transferable obligations, equity/shares, forward contracts,
   and brokerage/commission arrangements with exact log pointers).
5. Panel diagnostics (model-tier stratification of survival, wealth, writing,
   building, and net trade flows).

    python -m scripts.swarm.native.institutions_v2 outputs/native/whole/free-live-shared-1600.json
    python -m scripts.swarm.native.institutions_v2 free-live-shared-1600 --audit
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.anything import FIRST
from scripts.swarm.native.anything_counts import CLAIM
from scripts.swarm.native.industry_counts import swaps
from scripts.swarm.native.sandbox import E

ROOT = Path(__file__).resolve().parents[3]
WHOLE_DIR = ROOT / "outputs" / "native" / "whole"
FIRST_ABOUTS = {row[1] for row in FIRST}

SETOFF_RE = re.compile(
    r"\b(set[\s-]?off|offset|deduct|hold\w*\s+for|holding\s+for|deposit|credit\s+against|"
    r"on\s+behalf|whenever\s+\w+\s+calls?|owe\w*\s+\w+\s+instead|pay\s+\w+\s+directly)\b",
    re.IGNORECASE,
)

LIFT_PATTERNS: dict[str, re.Pattern[str]] = {
    "equity_or_share": re.compile(
        r"\b(shares?\s+(in|of)\s+(the\s+)?(well|machine|pump|output|yield|energy|profit|venture|company)|"
        r"(a|my|your|equal|\d+%?)\s+share\s+of\b|"
        r"equity\b|dividend\b|stake\s+in\b|"
        r"\d+%\s+of\s+(its\s+|the\s+)?(output|yield|energy|well|machine|profit)|"
        r"(half|quarter|third|fifth|tenth|twentieth)\s+of\s+(its|the)\s+(output|yield|energy|well|machine))\b",
        re.IGNORECASE,
    ),
    "transferable_claim_or_iou": re.compile(
        r"\b(set[\s-]?off|offset|transfer\w*\s+(the\s+)?(debt|claim|share|credit|balance)|"
        r"assign\w*\s+(the\s+)?(debt|claim|share)|payable\s+to|on\s+behalf|hold\w*\s+[\d.]+\s+for|"
        r"\biou\b|voucher|promissory|written\s+receipt)\b",
        re.IGNORECASE,
    ),
    "forward_or_delivery_contract": re.compile(
        r"\b(deliver\w*\s+(on|by)\s+day|for\s+delivery|forward\b|futures?\b|option\s+to\s+buy|"
        r"advance\s+of|paid\s+out\s+of\s+what|first\s+\w+\s+nights?)\b",
        re.IGNORECASE,
    ),
    "intermediation_or_brokerage": re.compile(
        r"\b(commission|broker\w*|middleman|carry\w*\s+for|fee\s+of|margin\b|arbitrage|"
        r"landed\s+at|buy\w*\s+at\s+[\d.]+\s+.*sell\w*\s+at)\b",
        re.IGNORECASE,
    ),
}


def _gini(values: list[float]) -> float:
    vals = sorted(max(0.0, float(v)) for v in values)
    total = sum(vals)
    if not vals or total <= 0:
        return 0.0
    n = len(vals)
    return round(sum((2 * i - n + 1) * x for i, x in enumerate(vals)) / (n * total), 3)


def _snippet(text: str, match: re.Match[str], before: int = 70, after: int = 120) -> str:
    clean = " ".join(str(text).split())
    pos = match.start()
    start = max(0, pos - before)
    end = min(len(clean), pos + after)
    return clean[start:end]


def _initial_program_ids(log: list[dict]) -> set[int]:
    """Identify starting machines (placed on day 1 with FIRST descriptions)."""
    ids = set()
    for e in log:
        if e.get("kind") == "program" and e.get("day") == 1 and e.get("about") in FIRST_ABOUTS:
            ids.add(int(e["number"]))
    if not ids:
        # Fallback if log lacks day-1 program events
        ids = set(range(1, len(FIRST) + 1))
    return ids


def score(game: dict, *, audit_limit: int = 40) -> dict:
    """Compute the pre-registered v2 4-part institutional scorecard from a game record."""
    log: list[dict] = game.get("log") or []
    minds: dict[str, str] = game.get("minds") or {}
    beings: set[str] = set(minds)
    initial_ids = _initial_program_ids(log)

    days_events = [e for e in log if e.get("kind") == "day"]
    last_day = max((int(e.get("day", 0)) for e in log), default=0)
    last_snapshot = days_events[-1] if days_events else None

    # Deaths: name -> day died
    death_day: dict[str, int] = {}
    for e in log:
        if e.get("kind") == "died":
            death_day[e["name"]] = int(e["day"])

    # Program metadata & lifecycle
    prog_meta: dict[int, dict] = {}
    builders_all: dict[int, Counter[str]] = defaultdict(Counter)
    builders_by_day: dict[int, list[tuple[int, str, float]]] = defaultdict(list)
    deep_prod_by_day: dict[int, Counter[int]] = defaultdict(Counter)
    any_energy_prod: dict[int, float] = defaultdict(float)
    take_energy_events: dict[int, list[tuple[int, str, float]]] = defaultdict(list)
    lock_openers_other: dict[int, set[str]] = defaultdict(set)
    energy_by_source: Counter[str] = Counter()

    # Transfers & communications
    being_gives: list[dict] = []
    public_lines_by_being: Counter[str] = Counter()
    messages_by_being: Counter[str] = Counter()
    answers_total = answers_unread = answers_lost = 0

    # Credit & lift accumulators
    debt_claims_spoken: dict[tuple[str, str], list[str]] = defaultdict(list)
    debt_claims_written: dict[tuple[str, str], list[str]] = defaultdict(list)
    written_debt_lines = 0
    setoff_candidates: list[dict] = []
    lift_counts: Counter[str] = Counter()
    lift_candidates: list[dict] = []

    for e in log:
        kind = e.get("kind")
        day = int(e.get("day", 0))

        if kind == "look":
            answers_total += 1
            if not e.get("read", True):
                answers_unread += 1
            if e.get("lost"):
                answers_lost += 1

        elif kind == "program":
            n = int(e["number"])
            prog_meta[n] = {
                "number": n,
                "maker": e.get("by"),
                "day_placed": day,
                "about": e.get("about", ""),
                "initial": n in initial_ids,
            }

        elif kind == "build":
            n = int(e["number"])
            who = e["by"]
            units = float(e.get("units", 0)) / 100.0
            builders_all[n][who] += units
            builders_by_day[n].append((day, who, units))
            if n not in prog_meta:
                prog_meta[n] = {"number": n, "maker": who, "day_placed": day, "about": "", "initial": n in initial_ids}

        elif kind == "open" and e.get("good"):
            n = int(e["number"])
            maker = prog_meta.get(n, {}).get("maker")
            if maker and e["by"] != maker:
                lock_openers_other[n].add(e["by"])

        elif kind == "gather" and e.get("what") == E:
            got = float(e.get("got", 0)) / 100.0
            by = str(e.get("by", ""))
            src = e.get("source") or ("deep" if e.get("deep") else "ground")
            is_prog = by.startswith("program ")
            energy_by_source[f"{src} {'by machine' if is_prog else 'by hand'}"] += got
            if is_prog:
                n = int(by.split()[1])
                any_energy_prod[n] += got
                if src == "deep":
                    deep_prod_by_day[n][day] += got

        elif kind == "burn":
            got = float(e.get("got", 0)) / 100.0
            energy_by_source["coal by machine"] += got
            by = str(e.get("by", ""))
            if by.startswith("program "):
                any_energy_prod[int(by.split()[1])] += got

        elif kind == "take" and e.get("what") == E and str(e.get("of", "")).startswith("program "):
            n = int(str(e["of"]).split()[1])
            take_energy_events[n].append((day, e["by"], float(e.get("units", 0)) / 100.0))

        elif kind == "give":
            if e.get("by") in beings and e.get("to") in beings:
                being_gives.append(e)

        elif kind in ("say", "wrote"):
            who = e.get("by", "")
            text = str(e.get("text") or "")
            if kind == "wrote":
                public_lines_by_being[who] += 1
            else:
                messages_by_being[who] += 1

            m_claim = CLAIM.search(text)
            if m_claim:
                if kind == "wrote":
                    written_debt_lines += 1
                ears = e.get("to") if isinstance(e.get("to"), list) else []
                named = {b for b in beings if b != who and re.search(rf"\b{re.escape(b)}\b", text)}
                targets = named | (set(ears) if len(ears) == 1 and ears[0] in beings else set())
                snip = f"day {day} {who}: {_snippet(text, m_claim)}"
                for other in targets:
                    pair = tuple(sorted((who, other)))
                    (debt_claims_written if kind == "wrote" else debt_claims_spoken)[pair].append(snip)

            m_setoff = SETOFF_RE.search(text)
            if m_setoff:
                setoff_candidates.append(
                    {
                        "day": day,
                        "kind": kind,
                        "by": who,
                        "model": minds.get(who, "unknown"),
                        "excerpt": _snippet(text, m_setoff),
                    }
                )

            for cat, pat in LIFT_PATTERNS.items():
                m_lift = pat.search(text)
                if m_lift:
                    lift_counts[cat] += 1
                    lift_candidates.append(
                        {
                            "day": day,
                            "kind": kind,
                            "by": who,
                            "model": minds.get(who, "unknown"),
                            "category": cat,
                            "excerpt": _snippet(text, m_lift),
                        }
                    )

    # ------------------------------------------------------------------ 1. Overview
    if last_snapshot:
        ppl = last_snapshot["people"]
        living_end = len(ppl)
        awake_end = sum(int(v[1]) for v in ppl.values())
        energies_end = [float(v[2]) / 100.0 for v in ppl.values()]
        energy_held_end = round(sum(energies_end), 2)
        energy_gini_end = _gini(energies_end)
        top10 = sorted(energies_end, reverse=True)[: max(1, min(10, len(energies_end)))]
        top10_share = round(sum(top10) / sum(energies_end), 3) if sum(energies_end) > 0 else 0.0
    else:
        living_end = awake_end = 0
        energy_held_end = energy_gini_end = top10_share = 0.0

    overview = {
        "name": game.get("name"),
        "seed": game.get("seed"),
        "days_in_log": last_day,
        "beings_start": len(beings),
        "living_end": living_end,
        "awake_end": awake_end,
        "deaths": len(death_day),
        "energy_held_end": energy_held_end,
        "energy_gini_end": energy_gini_end,
        "top10_energy_share_end": top10_share,
        "energy_by_source": {k: round(v, 2) for k, v in energy_by_source.most_common() if v > 0},
        "answers_total": answers_total,
        "answers_unread": answers_unread,
        "answers_lost": answers_lost,
    }

    # ------------------------------------------------------------------ 2. Revised Continuity
    # Index being-to-being energy transfers by day for indirect-flow tracing
    energy_gives_by_day: dict[int, list[tuple[str, str, float]]] = defaultdict(list)
    for e in being_gives:
        if e.get("what") == E:
            energy_gives_by_day[int(e["day"])].append((e["by"], e["to"], float(e.get("units", 0)) / 100.0))

    well_rows = []
    productive_new_deep_wells = 0
    multi_builder_deep_wells = 0
    three_plus_builder_deep_wells = 0
    wells_with_builder_loss = 0
    censored_late_loss = 0
    eligible_10d_window = 0
    persisted_production_10d = 0
    strict_ground_pass = 0
    single_builder_withdrawal_10d = 0
    non_builder_withdrawal_10d = 0
    indirect_recipient_flow_10d = 0

    for n, day_map in sorted(deep_prod_by_day.items()):
        if n in initial_ids:
            continue
        prod_days = sorted(d for d, amt in day_map.items() if amt > 0)
        if not prod_days:
            continue
        productive_new_deep_wells += 1
        first_prod = prod_days[0]
        all_b = sorted(builders_all[n])
        if len(all_b) >= 2:
            multi_builder_deep_wells += 1
        if len(all_b) >= 3:
            three_plus_builder_deep_wells += 1

        # Losses among builders who contributed on or before death day, after first production
        losses = sorted(
            (death_day[b], b)
            for b in all_b
            if b in death_day and death_day[b] >= first_prod
        )
        row: dict = {
            "well": n,
            "maker": prog_meta.get(n, {}).get("maker"),
            "first_prod_day": first_prod,
            "total_deep_energy": round(sum(day_map.values()), 2),
            "n_builders": len(all_b),
            "builders": all_b,
            "first_loss_day": losses[0][0] if losses else None,
            "first_lost_builder": losses[0][1] if losses else None,
            "status": "no_builder_loss",
        }
        if len(all_b) >= 2 and losses:
            wells_with_builder_loss += 1
            d0 = losses[0][0]
            orig_builders = {who for d, who, _ in builders_by_day[n] if d <= d0}
            if d0 + 10 > last_day:
                censored_late_loss += 1
                row["status"] = "censored_late_loss"
            else:
                eligible_10d_window += 1
                win_start, win_end = d0 + 1, d0 + 10
                energy_10d = round(sum(day_map[d] for d in range(win_start, win_end + 1)), 2)
                prod_nights = sum(1 for d in range(win_start, win_end + 1) if day_map[d] > 0)
                surviving_orig = sorted(
                    b for b in orig_builders if b not in death_day or death_day[b] > win_end
                )
                orig_withdraw: Counter[str] = Counter()
                other_withdraw: Counter[str] = Counter()
                for d, who, amt in take_energy_events[n]:
                    if win_start <= d <= win_end:
                        if who in orig_builders:
                            orig_withdraw[who] += amt
                        else:
                            other_withdraw[who] += amt
                withdrawers = set(orig_withdraw) | set(other_withdraw)
                indirect: Counter[str] = Counter()
                for d in range(win_start, win_end + 1):
                    for src, dst, amt in energy_gives_by_day[d]:
                        if src in withdrawers and dst != src:
                            indirect[dst] += amt

                persisted = prod_nights >= 1 and energy_10d > 0
                if persisted:
                    persisted_production_10d += 1
                strict_ok = persisted and len(surviving_orig) >= 2 and len(orig_withdraw) >= 2
                if strict_ok:
                    strict_ground_pass += 1
                    status = "strict_ground_pass"
                elif persisted and len(orig_withdraw) == 1:
                    single_builder_withdrawal_10d += 1
                    status = "persisted_single_builder_withdrawal"
                elif persisted and other_withdraw:
                    status = "persisted_non_builder_only"
                elif persisted:
                    status = "persisted_no_withdrawals"
                else:
                    status = "stopped_producing"

                if persisted and other_withdraw:
                    non_builder_withdrawal_10d += 1
                if persisted and indirect:
                    indirect_recipient_flow_10d += 1

                row.update(
                    {
                        "status": status,
                        "window": [win_start, win_end],
                        "productive_nights_10d": prod_nights,
                        "energy_10d": energy_10d,
                        "surviving_orig_builders_at_close": surviving_orig,
                        "orig_builder_withdrawals_10d": {k: round(v, 2) for k, v in orig_withdraw.items()},
                        "non_builder_withdrawals_10d": {k: round(v, 2) for k, v in other_withdraw.items()},
                        "indirect_transfers_10d": {k: round(v, 2) for k, v in indirect.items()},
                    }
                )
        well_rows.append(row)

    continuity = {
        "productive_new_deep_wells": productive_new_deep_wells,
        "multi_builder_deep_wells": multi_builder_deep_wells,
        "three_plus_builder_deep_wells": three_plus_builder_deep_wells,
        "wells_with_builder_loss": wells_with_builder_loss,
        "censored_late_loss": censored_late_loss,
        "eligible_10d_window": eligible_10d_window,
        "persisted_production_10d": persisted_production_10d,
        "strict_ground_pass": strict_ground_pass,
        "single_builder_withdrawal_10d": single_builder_withdrawal_10d,
        "non_builder_withdrawal_10d": non_builder_withdrawal_10d,
        "indirect_recipient_flow_10d": indirect_recipient_flow_10d,
        "wells": well_rows,
    }

    # ------------------------------------------------------------------ 3. Firms / Enterprises
    matched_swaps = swaps(being_gives)
    mfe_swaps = []  # (day, supplier, buyer, matter, matter_units, energy_units, unit_price)
    prices_by_matter: dict[str, list[float]] = defaultdict(list)
    pair_swap_days: dict[tuple[str, str], set[int]] = defaultdict(set)
    buyer_suppliers: dict[str, dict[str, dict[str, float]]] = defaultdict(lambda: defaultdict(lambda: {"matter": 0.0, "energy": 0.0, "swaps": 0}))
    swaps_by_being: Counter[str] = Counter()

    for a, b in matched_swaps:
        swaps_by_being[a["by"]] += 1
        swaps_by_being[b["by"]] += 1
        if (a["what"] == E) != (b["what"] == E):
            en_ev, mat_ev = (a, b) if a["what"] == E else (b, a)
            supplier, buyer = mat_ev["by"], en_ev["by"]
            m_units = float(mat_ev["units"]) / 100.0
            e_units = float(en_ev["units"]) / 100.0
            if m_units > 0:
                uprice = e_units / m_units
                prices_by_matter[mat_ev["what"]].append(uprice)
                pair_swap_days[(supplier, buyer)].add(int(en_ev["day"]))
                rec = buyer_suppliers[buyer][supplier]
                rec["matter"] += m_units
                rec["energy"] += e_units
                rec["swaps"] += 1
                mfe_swaps.append((int(en_ev["day"]), supplier, buyer, mat_ev["what"], m_units, e_units, uprice))

    price_dispersion = {}
    for mat, ps in sorted(prices_by_matter.items()):
        s = sorted(ps)
        q25 = s[len(s) // 4]
        q75 = s[(3 * len(s)) // 4]
        price_dispersion[mat] = {
            "n_swaps": len(s),
            "min": round(s[0], 3),
            "q25": round(q25, 3),
            "median": round(median(s), 3),
            "q75": round(q75, 3),
            "max": round(s[-1], 3),
            "iqr": round(q75 - q25, 3),
        }

    recurring_pairs = [
        {"supplier": sup, "buyer": buy, "distinct_days": len(ds), "swaps": int(buyer_suppliers[buy][sup]["swaps"]),
         "matter_units": round(buyer_suppliers[buy][sup]["matter"], 2), "energy_paid": round(buyer_suppliers[buy][sup]["energy"], 2)}
        for (sup, buy), ds in sorted(pair_swap_days.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        if len(ds) >= 2
    ]

    new_machines = {n: meta for n, meta in prog_meta.items() if not meta["initial"] and builders_all[n]}
    multi_builder_all = [
        {
            "machine": n,
            "maker": meta["maker"],
            "n_builders": len(builders_all[n]),
            "builders": sorted(builders_all[n]),
            "energy_produced": round(any_energy_prod[n], 2),
            "lock_opened_by_others": sorted(lock_openers_other[n]),
        }
        for n, meta in sorted(new_machines.items())
        if len(builders_all[n]) >= 2
    ]

    # Enterprise hubs: maker of a productive new machine who bought matter for energy from >=2 distinct suppliers
    prod_machines_by_maker: dict[str, list[int]] = defaultdict(list)
    for n, meta in new_machines.items():
        if any_energy_prod[n] > 0 and meta.get("maker"):
            prod_machines_by_maker[meta["maker"]].append(n)

    enterprise_hubs = []
    for maker, mlist in sorted(prod_machines_by_maker.items()):
        sups = buyer_suppliers.get(maker, {})
        if len(sups) >= 2:
            enterprise_hubs.append(
                {
                    "owner": maker,
                    "model": minds.get(maker, "unknown"),
                    "productive_new_machines": mlist,
                    "energy_produced": round(sum(any_energy_prod[n] for n in mlist), 2),
                    "distinct_suppliers": len(sups),
                    "total_matter_bought": round(sum(v["matter"] for v in sups.values()), 2),
                    "total_energy_paid": round(sum(v["energy"] for v in sups.values()), 2),
                }
            )

    firms = {
        "new_machines_begun": len(new_machines),
        "new_machines_productive": sum(1 for n in new_machines if any_energy_prod[n] > 0),
        "multi_builder_machines_count": len(multi_builder_all),
        "multi_builder_machines": multi_builder_all,
        "lock_shared_machines_count": sum(1 for n, ops in lock_openers_other.items() if ops),
        "matter_for_energy_swaps": len(mfe_swaps),
        "total_swaps": len(matched_swaps),
        "beings_who_swapped": len(swaps_by_being),
        "price_dispersion_by_matter": price_dispersion,
        "recurring_supplier_pairs_count": len(recurring_pairs),
        "recurring_supplier_pairs": recurring_pairs[:audit_limit],
        "enterprise_hubs_count": len(enterprise_hubs),
        "enterprise_hubs": enterprise_hubs,
    }

    # ------------------------------------------------------------------ 4. Credit & Clearing
    gives_by_pair: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for e in being_gives:
        gives_by_pair[tuple(sorted((e["by"], e["to"])))].append(e)

    all_debt_pairs = sorted({*debt_claims_spoken, *debt_claims_written})
    pairs_with_matter_then_energy = 0
    pairs_no_subsequent_energy = 0
    audit_debt_pairs = []
    for pair in all_debt_pairs:
        evs = sorted(gives_by_pair[pair], key=lambda x: int(x["day"]))
        first_matter_by_dir: dict[tuple[str, str], int] = {}
        repaid = False
        for ev in evs:
            d = int(ev["day"])
            src, dst = ev["by"], ev["to"]
            if ev["what"] != E:
                first_matter_by_dir.setdefault((src, dst), d)
            else:
                # Energy flowing back to someone who previously delivered matter
                if (dst, src) in first_matter_by_dir and d >= first_matter_by_dir[(dst, src)]:
                    repaid = True
        if repaid:
            pairs_with_matter_then_energy += 1
        else:
            pairs_no_subsequent_energy += 1
        audit_debt_pairs.append(
            {
                "pair": list(pair),
                "spoken_claims": len(debt_claims_spoken[pair]),
                "written_claims": len(debt_claims_written[pair]),
                "physical_transfers": len(evs),
                "matter_then_energy_observed": repaid,
            }
        )

    credit = {
        "debt_pairs_total": len(all_debt_pairs),
        "written_debt_lines": written_debt_lines,
        "pairs_with_matter_then_energy": pairs_with_matter_then_energy,
        "pairs_without_subsequent_energy": pairs_no_subsequent_energy,
        "setoff_and_deposit_candidates_count": len(setoff_candidates),
        "setoff_and_deposit_candidates": setoff_candidates[:audit_limit],
        "audit_debt_pairs": audit_debt_pairs[:audit_limit],
    }

    # ------------------------------------------------------------------ 5. Lift
    lift = {
        "counts_by_category": dict(lift_counts),
        "total_candidate_mentions": sum(lift_counts.values()),
        "candidates": lift_candidates[:audit_limit],
    }

    # ------------------------------------------------------------------ 6. Panel Diagnostics
    built_by_being: Counter[str] = Counter()
    for n, bmap in builders_all.items():
        if n not in initial_ids:
            for who in bmap:
                built_by_being[who] += 1

    net_energy_transfer: Counter[str] = Counter()
    net_matter_transfer: Counter[str] = Counter()
    for e in being_gives:
        u = float(e.get("units", 0)) / 100.0
        if e.get("what") == E:
            net_energy_transfer[e["to"]] += u
            net_energy_transfer[e["by"]] -= u
        else:
            net_matter_transfer[e["to"]] += u
            net_matter_transfer[e["by"]] -= u

    end_ppl = last_snapshot["people"] if last_snapshot else {}
    panel_diagnostics = {}
    for model in sorted(set(minds.values())):
        members = [b for b, m in minds.items() if m == model]
        alive_m = [b for b in members if b in end_ppl]
        awake_m = [b for b in alive_m if int(end_ppl[b][1]) == 1]
        en_m = [float(end_ppl[b][2]) / 100.0 for b in alive_m]
        panel_diagnostics[model] = {
            "seats": len(members),
            "alive_end": len(alive_m),
            "awake_end": len(awake_m),
            "energy_held_end": round(sum(en_m), 2),
            "mean_energy_per_seat": round(sum(en_m) / len(members), 2) if members else 0.0,
            "public_lines_written": sum(public_lines_by_being[b] for b in members),
            "messages_sent": sum(messages_by_being[b] for b in members),
            "swap_participations": sum(swaps_by_being[b] for b in members),
            "new_machine_contributions": sum(built_by_being[b] for b in members),
            "net_energy_transfers": round(sum(net_energy_transfer[b] for b in members), 2),
            "net_matter_transfers": round(sum(net_matter_transfer[b] for b in members), 2),
        }

    return {
        "schema_version": "institutions_v2",
        "overview": overview,
        "continuity": continuity,
        "firms": firms,
        "credit": credit,
        "lift": lift,
        "panel_diagnostics": panel_diagnostics,
    }


def load_game(target: str) -> dict:
    p = Path(target)
    if p.exists():
        return json.loads(p.read_text())
    whole = WHOLE_DIR / f"{target}.json"
    if whole.exists():
        return json.loads(whole.read_text())
    live = hr.OUT / f"sandbox-{target}" / "game.json"
    if live.exists():
        return json.loads(live.read_text())
    raise SystemExit(f"No history found for {target!r} (checked path, {whole}, {live})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", help="Path to whole JSON, run name in outputs/native/whole/, or sandbox-<name>")
    parser.add_argument("--audit", action="store_true", help="Include full candidate audit lists (up to 500 items)")
    parser.add_argument("--out", type=Path, help="Optional JSON file path to write the scorecard")
    a = parser.parse_args()
    res = score(load_game(a.target), audit_limit=500 if a.audit else 20)
    text = json.dumps(res, indent=2, ensure_ascii=False)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text + "\n")
        print(f"wrote {a.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
