"""Multi-world study aggregator for the Phase 1 empirical report.

Scores one or more committed plain histories (``outputs/native/whole/*.json``)
with ``institutions_v2.py``, pairs each with its sanitized cost ledger
(``outputs/native/costs/<name>.cost.json``) when present, and emits
publication-ready Markdown tables, optional CSV files, and an aggregate JSON
bundle.

    python -m scripts.swarm.native.study_report outputs/native/whole/free-live-shared-1600.json
    python -m scripts.swarm.native.study_report free-live-shared-1600 anything-1401 --md docs/study/tables.md --csv-dir outputs/native/study
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from scripts.swarm.native import cost_ledger, institutions_v2

ROOT = Path(__file__).resolve().parents[3]


def _find_cost_ledger(name: str, costs_dir: Path) -> dict | None:
    p = costs_dir / f"{name}.cost.json"
    if p.exists():
        return json.loads(p.read_text())
    return None


def _fmt_num(v: float | None, digits: int = 2) -> str:
    if v is None:
        return "—"
    if isinstance(v, int):
        return f"{v:,}"
    return f"{v:,.{digits}f}"


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    sep = ["---"] * len(headers)
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(sep) + " |",
    ]
    for r in rows:
        lines.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(lines)


def aggregate(targets: list[str], *, costs_dir: Path = cost_ledger.OUT, audit_limit: int = 20) -> dict:
    """Score a list of world records and aggregate cross-world institutional and panel tables."""
    worlds = []
    panel_agg: dict[str, dict[str, float | int]] = defaultdict(
        lambda: {
            "worlds": 0,
            "seats": 0,
            "alive_end": 0,
            "awake_end": 0,
            "energy_held_end": 0.0,
            "public_lines_written": 0,
            "messages_sent": 0,
            "swap_participations": 0,
            "new_machine_contributions": 0,
            "net_energy_transfers": 0.0,
            "net_matter_transfers": 0.0,
        }
    )

    for target in targets:
        game = institutions_v2.load_game(target)
        sc = institutions_v2.score(game, audit_limit=audit_limit)
        name = sc["overview"]["name"] or Path(target).stem
        cost = _find_cost_ledger(name, costs_dir)
        worlds.append({"name": name, "scorecard": sc, "cost": cost})

        for model, pd in sc["panel_diagnostics"].items():
            agg = panel_agg[model]
            agg["worlds"] = int(agg["worlds"]) + 1
            for k in (
                "seats",
                "alive_end",
                "awake_end",
                "public_lines_written",
                "messages_sent",
                "swap_participations",
                "new_machine_contributions",
            ):
                agg[k] = int(agg[k]) + int(pd[k])
            for k in ("energy_held_end", "net_energy_transfers", "net_matter_transfers"):
                agg[k] = round(float(agg[k]) + float(pd[k]), 2)

    panel_summary = {}
    for model in sorted(panel_agg):
        a = panel_agg[model]
        seats = int(a["seats"]) or 1
        panel_summary[model] = {
            **a,
            "survival_pct": round(100.0 * int(a["alive_end"]) / seats, 1),
            "awake_pct": round(100.0 * int(a["awake_end"]) / seats, 1),
            "mean_energy_per_seat": round(float(a["energy_held_end"]) / seats, 2),
            "public_lines_per_seat": round(int(a["public_lines_written"]) / seats, 2),
            "builds_per_seat": round(int(a["new_machine_contributions"]) / seats, 2),
        }

    total_usd = sum(w["cost"]["total_usd"] for w in worlds if w["cost"] is not None)
    return {
        "schema_version": "study_report_v1",
        "n_worlds": len(worlds),
        "worlds": worlds,
        "panel_summary": panel_summary,
        "cost_ledgers_present": sum(1 for w in worlds if w["cost"] is not None),
        "total_recorded_usd": round(total_usd, 4) if any(w["cost"] is not None for w in worlds) else None,
    }


def render_markdown(report: dict) -> str:
    """Render publication-ready Markdown tables from an aggregated study report."""
    worlds = report["worlds"]
    parts = [f"# Agentworld Phase 1 Study Report ({report['n_worlds']} world{'s' if report['n_worlds'] != 1 else ''})\n"]

    # 1. Overview
    ov_rows = []
    for w in worlds:
        o = w["scorecard"]["overview"]
        src = o["energy_by_source"]
        hand_e = src.get("ground by hand", 0.0)
        deep_e = src.get("deep by machine", 0.0)
        unread_pct = (100.0 * o["answers_unread"] / o["answers_total"]) if o["answers_total"] else 0.0
        usd = f"${w['cost']['total_usd']:.2f}" if w["cost"] else "—"
        ov_rows.append([
            w["name"],
            str(o["seed"]),
            str(o["days_in_log"]),
            f"{o['awake_end']}/{o['living_end']} ({o['beings_start']})",
            str(o["deaths"]),
            _fmt_num(o["energy_gini_end"], 3),
            f"{o['top10_energy_share_end'] * 100:.1f}%",
            _fmt_num(hand_e, 0),
            _fmt_num(deep_e, 0),
            f"{unread_pct:.2f}%",
            usd,
        ])
    parts.append("## 1. World overview\n")
    parts.append(_md_table(
        ["World", "Seed", "Days", "Awake/Living (Start)", "Deaths", "Gini", "Top-10 Share", "Hand E", "Deep E", "Unread", "USD"],
        ov_rows,
    ))

    # 2. Revised Continuity Funnel
    cont_rows = []
    for w in worlds:
        c = w["scorecard"]["continuity"]
        cont_rows.append([
            w["name"],
            str(c["productive_new_deep_wells"]),
            str(c["multi_builder_deep_wells"]),
            str(c["three_plus_builder_deep_wells"]),
            str(c["wells_with_builder_loss"]),
            str(c["censored_late_loss"]),
            str(c["eligible_10d_window"]),
            str(c["persisted_production_10d"]),
            str(c["strict_ground_pass"]),
            str(c["single_builder_withdrawal_10d"]),
            str(c["non_builder_withdrawal_10d"]),
            str(c["indirect_recipient_flow_10d"]),
        ])
    parts.append("\n## 2. Revised continuity funnel\n")
    parts.append(_md_table(
        ["World", "New Deep", "Multi-Bldr", "3+ Bldr", "Losses", "Late Cens.", "Elig 10d", "Persisted", "Strict GROUND", "1-Bldr W/D", "Non-Bldr W/D", "Indirect Flow"],
        cont_rows,
    ))

    # 3. Firms & Markets
    firm_rows = []
    for w in worlds:
        f = w["scorecard"]["firms"]
        pd = f["price_dispersion_by_matter"]
        ore_s = f"{pd['ore']['median']:.2f} (IQR {pd['ore']['iqr']:.2f})" if "ore" in pd else "—"
        salt_s = f"{pd['salt']['median']:.2f} (IQR {pd['salt']['iqr']:.2f})" if "salt" in pd else "—"
        firm_rows.append([
            w["name"],
            f"{f['new_machines_productive']}/{f['new_machines_begun']}",
            str(f["multi_builder_machines_count"]),
            str(f["lock_shared_machines_count"]),
            str(f["matter_for_energy_swaps"]),
            str(f["beings_who_swapped"]),
            str(f["recurring_supplier_pairs_count"]),
            str(f["enterprise_hubs_count"]),
            ore_s,
            salt_s,
        ])
    parts.append("\n## 3. Firms, enterprises, and markets\n")
    parts.append(_md_table(
        ["World", "Prod/New Mach", "Multi-Bldr", "Lock-Shared", "M↔E Swaps", "Traders", "Recur. Pairs", "Ent. Hubs", "Ore Price", "Salt Price"],
        firm_rows,
    ))

    # 4. Credit, Clearing & Lift
    cl_rows = []
    for w in worlds:
        cr = w["scorecard"]["credit"]
        lf = w["scorecard"]["lift"]["counts_by_category"]
        cl_rows.append([
            w["name"],
            str(cr["debt_pairs_total"]),
            str(cr["written_debt_lines"]),
            str(cr["pairs_with_matter_then_energy"]),
            str(cr["setoff_and_deposit_candidates_count"]),
            str(lf.get("equity_or_share", 0)),
            str(lf.get("transferable_claim_or_iou", 0)),
            str(lf.get("forward_or_delivery_contract", 0)),
            str(lf.get("intermediation_or_brokerage", 0)),
        ])
    parts.append("\n## 4. Credit, clearing, and lift candidates\n")
    parts.append(_md_table(
        ["World", "Debt Pairs", "Written Debt", "Mat→E Pairs", "Set-Off Cand.", "Equity/Share", "Transf. IOU", "Forward", "Brokerage"],
        cl_rows,
    ))

    # 5. Model-Tier Stratification
    panel_rows = []
    for model, p in report["panel_summary"].items():
        panel_rows.append([
            model,
            str(p["seats"]),
            f"{p['survival_pct']:.1f}%",
            f"{p['awake_pct']:.1f}%",
            _fmt_num(p["mean_energy_per_seat"], 2),
            _fmt_num(p["public_lines_per_seat"], 2),
            _fmt_num(p["builds_per_seat"], 2),
            _fmt_num(p["net_energy_transfers"], 1),
            _fmt_num(p["net_matter_transfers"], 1),
        ])
    parts.append("\n## 5. Model-tier panel stratification (aggregated)\n")
    parts.append(_md_table(
        ["Model", "Seats", "Alive %", "Awake %", "Mean E/Seat", "Pub Lines/Seat", "Builds/Seat", "Net E Xfer", "Net Mat Xfer"],
        panel_rows,
    ))

    # 6. Cost Ledger
    cost_rows = []
    for w in worlds:
        c = w["cost"]
        if not c:
            continue
        cost_rows.append([
            w["name"],
            str(c.get("world_class") or "—"),
            str((c.get("git_commit") or "")[:7] or "—"),
            f"{c['days_completed']}/{c['days_configured']}",
            c["stop_reason"],
            f"{c['total_looks']:,}",
            f"{c['total_tokens']:,}",
            f"${c['look_events_usd']:.3f}",
            f"${c['non_look_usd']:.3f}",
            f"${c['total_usd']:.3f}",
        ])
    if cost_rows:
        parts.append("\n## 6. Reconciled cost & provenance ledger\n")
        parts.append(_md_table(
            ["World", "Class", "Commit", "Days", "Stop", "Looks", "Tokens", "Look USD", "Non-Look USD", "Total USD"],
            cost_rows,
        ))
    else:
        parts.append("\n## 6. Reconciled cost & provenance ledger\n\n*No matching `outputs/native/costs/<name>.cost.json` files found for these runs.*\n")

    return "\n".join(parts) + "\n"


def write_csvs(report: dict, csv_dir: Path) -> tuple[Path, Path]:
    """Write world-level summary.csv and model-level panel_diagnostics.csv."""
    csv_dir.mkdir(parents=True, exist_ok=True)
    summary_path = csv_dir / "summary.csv"
    panel_path = csv_dir / "panel_diagnostics.csv"

    summary_fields = [
        "world", "seed", "days", "beings_start", "living_end", "awake_end", "deaths",
        "energy_gini_end", "top10_energy_share_end", "hand_energy", "deep_energy",
        "productive_new_deep_wells", "multi_builder_deep_wells", "eligible_10d_window",
        "persisted_production_10d", "strict_ground_pass", "single_builder_withdrawal_10d",
        "non_builder_withdrawal_10d", "indirect_recipient_flow_10d",
        "new_machines_productive", "multi_builder_machines", "lock_shared_machines",
        "matter_for_energy_swaps", "recurring_supplier_pairs", "enterprise_hubs",
        "debt_pairs_total", "written_debt_lines", "pairs_with_matter_then_energy",
        "setoff_candidates", "lift_total_candidates", "total_usd",
    ]
    with summary_path.open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=summary_fields)
        wr.writeheader()
        for w in report["worlds"]:
            o = w["scorecard"]["overview"]
            c = w["scorecard"]["continuity"]
            fm = w["scorecard"]["firms"]
            cr = w["scorecard"]["credit"]
            lf = w["scorecard"]["lift"]
            src = o["energy_by_source"]
            wr.writerow({
                "world": w["name"],
                "seed": o["seed"],
                "days": o["days_in_log"],
                "beings_start": o["beings_start"],
                "living_end": o["living_end"],
                "awake_end": o["awake_end"],
                "deaths": o["deaths"],
                "energy_gini_end": o["energy_gini_end"],
                "top10_energy_share_end": o["top10_energy_share_end"],
                "hand_energy": src.get("ground by hand", 0.0),
                "deep_energy": src.get("deep by machine", 0.0),
                "productive_new_deep_wells": c["productive_new_deep_wells"],
                "multi_builder_deep_wells": c["multi_builder_deep_wells"],
                "eligible_10d_window": c["eligible_10d_window"],
                "persisted_production_10d": c["persisted_production_10d"],
                "strict_ground_pass": c["strict_ground_pass"],
                "single_builder_withdrawal_10d": c["single_builder_withdrawal_10d"],
                "non_builder_withdrawal_10d": c["non_builder_withdrawal_10d"],
                "indirect_recipient_flow_10d": c["indirect_recipient_flow_10d"],
                "new_machines_productive": fm["new_machines_productive"],
                "multi_builder_machines": fm["multi_builder_machines_count"],
                "lock_shared_machines": fm["lock_shared_machines_count"],
                "matter_for_energy_swaps": fm["matter_for_energy_swaps"],
                "recurring_supplier_pairs": fm["recurring_supplier_pairs_count"],
                "enterprise_hubs": fm["enterprise_hubs_count"],
                "debt_pairs_total": cr["debt_pairs_total"],
                "written_debt_lines": cr["written_debt_lines"],
                "pairs_with_matter_then_energy": cr["pairs_with_matter_then_energy"],
                "setoff_candidates": cr["setoff_and_deposit_candidates_count"],
                "lift_total_candidates": lf["total_candidate_mentions"],
                "total_usd": w["cost"]["total_usd"] if w["cost"] else "",
            })

    panel_fields = [
        "model", "worlds", "seats", "alive_end", "awake_end", "survival_pct", "awake_pct",
        "energy_held_end", "mean_energy_per_seat", "public_lines_written", "public_lines_per_seat",
        "messages_sent", "swap_participations", "new_machine_contributions", "builds_per_seat",
        "net_energy_transfers", "net_matter_transfers",
    ]
    with panel_path.open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=panel_fields)
        wr.writeheader()
        for model, p in report["panel_summary"].items():
            wr.writerow({"model": model, **{k: p[k] for k in panel_fields if k != "model"}})

    return summary_path, panel_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("targets", nargs="+", help="Paths to whole JSONs or run names")
    parser.add_argument("--costs-dir", type=Path, default=cost_ledger.OUT)
    parser.add_argument("--md", type=Path, help="Optional path to write Markdown report")
    parser.add_argument("--csv-dir", type=Path, help="Optional directory to write summary.csv and panel_diagnostics.csv")
    parser.add_argument("--json", dest="json_out", type=Path, help="Optional path to write aggregate JSON bundle")
    a = parser.parse_args()

    rep = aggregate(a.targets, costs_dir=a.costs_dir)
    md = render_markdown(rep)
    if a.md:
        a.md.parent.mkdir(parents=True, exist_ok=True)
        a.md.write_text(md)
        print(f"wrote {a.md}")
    else:
        print(md)
    if a.csv_dir:
        s_path, p_path = write_csvs(rep, a.csv_dir)
        print(f"wrote {s_path} and {p_path}")
    if a.json_out:
        a.json_out.parent.mkdir(parents=True, exist_ok=True)
        a.json_out.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n")
        print(f"wrote {a.json_out}")


if __name__ == "__main__":
    main()
