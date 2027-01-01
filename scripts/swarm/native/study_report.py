"""Multi-world study aggregator for the Phase 1 empirical report.

Scores one or more committed plain histories (``outputs/native/whole/*.json``)
with ``institutions_v2.py``, pairs each with its sanitized cost ledger
(``outputs/native/costs/<name>.cost.json``) when present, and emits Markdown
tables, optional CSV files, and an aggregate JSON bundle.

Lines on shared pages, entries in public books and entries in private books are
three different things and always stand in three columns. Word counts are called
mentions. Numbers of builders and suppliers are shown as distributions.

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
COUNTS = (
    "seats",
    "alive_end",
    "awake_end",
    "lines_on_shared_pages",
    "entries_in_public_books",
    "entries_in_private_books",
    "words_on_shared_pages",
    "words_in_public_books",
    "words_in_private_books",
    "messages_sent",
    "swap_participations",
    "new_machine_contributions",
)
AMOUNTS = ("energy_held_end", "net_energy_transfers", "net_matter_transfers")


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
        lambda: {"worlds": 0, **dict.fromkeys(COUNTS, 0), **dict.fromkeys(AMOUNTS, 0.0)}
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
            for k in COUNTS:
                agg[k] = int(agg[k]) + int(pd[k])
            for k in AMOUNTS:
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
            "shared_page_lines_per_seat": round(int(a["lines_on_shared_pages"]) / seats, 2),
            "public_book_entries_per_seat": round(int(a["entries_in_public_books"]) / seats, 2),
            "private_book_entries_per_seat": round(int(a["entries_in_private_books"]) / seats, 2),
            "public_book_words_per_seat": round(int(a["words_in_public_books"]) / seats, 1),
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


def _spread(d: dict) -> str:
    """A distribution in one cell: "1: 11, 2: 3" means eleven with one and three with two."""
    return ", ".join(f"{k}: {v}" for k, v in d.items()) or "none"


def _strict(c: dict) -> str:
    """Passes of Roberto's rule, never a bare zero where nothing could be tested."""
    rule = c["strict_rule"]
    if not rule["losses_with_full_window"]:
        return "undefined (0 testable)"
    return f"{rule['passes']} of {rule['losses_with_full_window']}" + ("" if rule["final"] else " (not final)")


def _said(entry: dict | None) -> str:
    return f"{entry['entries']} ({entry['distinct']})" if entry else "—"


def render_markdown(report: dict) -> str:
    """Render Markdown tables from an aggregated study report."""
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
            f"{o['days_completed']}/{o['days_planned'] or '?'}",
            f"{o['awake_end']}/{o['living_end']} ({o['beings_start']})",
            str(o["deaths"]),
            f"{o['founder_mornings_awake']:,}/{o['founder_mornings_possible']:,}",
            _fmt_num(o["energy_gini_end"], 3),
            f"{o['top10_energy_share_end'] * 100:.1f}%",
            f"{o['richest_tenth_energy_share_end'] * 100:.1f}%",
            _fmt_num(hand_e, 0),
            _fmt_num(deep_e, 0),
            f"{unread_pct:.2f}%",
            usd,
        ])
    parts.append("## 1. World overview\n")
    parts.append(_md_table(
        ["World", "Seed", "Days played/planned", "Awake/Living (Start)", "Deaths", "Founder mornings awake", "Gini", "Top-10 Share", "Richest-tenth Share", "Hand E", "Deep E", "Unread", "USD"],
        ov_rows,
    ))

    # 2. Continuity
    after_rows, strict_rows = [], []
    for w in worlds:
        c = w["scorecard"]["continuity"]
        al, rule = c["after_loss"], c["strict_rule"]
        after_rows.append([
            w["name"],
            str(al["machines_that_lost_a_hand"]),
            str(al["lost_their_maker"]),
            str(al["went_on_producing"]),
            str(al["went_on_after_maker_was_gone"]),
            str(al["produced_in_last_five_days"]),
            str(al["drawn_from_by_old_hands"]),
            str(al["drawn_from_by_others"]),
            str(al["taken_over_by_somebody_new"]),
            str(al["followed_less_than_ten_days"]),
            _spread({k: f"{v['went_on']} of {v['lost_a_hand']}" for k, v in al["by_number_of_contributors"].items()}),
        ])
        strict_rows.append([
            w["name"],
            _spread(c["deep_wells_by_number_of_contributors"]),
            str(rule["productive_shared_wells"]),
            str(rule["with_three_or_more_contributors"]),
            str(rule["first_losses"]),
            str(rule["late_losses_censored"]),
            str(rule["losses_with_full_window"]),
            str(rule["two_builders_alive_at_close"]),
            str(rule["production_goes_on"]),
            str(rule["two_builders_with_net_energy"]),
            _strict(c),
            f"{rule['two_builder_wells_with_one_receiving_survivor']} of {rule['two_builder_wells_that_cannot_pass']}",
            str(c["non_builder_withdrawal_10d"]),
            str(c["indirect_recipient_flow_10d"]),
        ])
    parts.append("\n## 2. Revised continuity funnel\n")
    parts.append("### Every new machine that worked and lost its maker or a contributor (one contributor is enough)\n")
    parts.append(_md_table(
        ["World", "Lost a hand", "Lost the maker", "Went on", "Went on without the maker", "Worked in last 5 days", "Old hands drew", "Others drew", "Somebody new took over", "Followed < 10 days", "Went on, by contributors"],
        after_rows,
    ))
    parts.append("\n### Roberto's strict rule (GROUND.md; it asks for two or more builders, the table above does not)\n")
    parts.append(_md_table(
        ["World", "New deep wells by contributors", "Shared", "3+ contributors", "First losses", "Too late", "Full 10 days", "2 alive at close", "Production goes on", "2 with net energy", "Strict passes", "2-builder wells, 1 receiving", "Others drew", "Passed on"],
        strict_rows,
    ))

    # 3. Firms & Markets
    firm_rows = []
    for w in worlds:
        f = w["scorecard"]["firms"]
        pd = f["plain_deal_prices_by_matter"]
        price = lambda good, pd=pd: f"{pd[good]['median']:.2f} ({pd[good]['n_swaps']})" if good in pd else "—"
        ho = f["goods_handed_on"]
        firm_rows.append([
            w["name"],
            f"{f['new_machines_productive']}/{f['new_machines_begun']}",
            _spread({k: v["begun"] for k, v in f["machines_by_number_of_contributors"].items()}),
            _spread({k: v["productive"] for k, v in f["machines_by_number_of_contributors"].items()}),
            str(f["lock_shared_machines_count"]),
            f"{f['matter_for_energy_swaps']} ({f['swaps_that_woke_a_sleeper']})",
            str(f["beings_who_swapped"]),
            str(f["recurring_supplier_pairs_count"]),
            str(f["enterprise_hubs_count"]),
            _spread(f["enterprise_hubs_by_number_of_suppliers"]),
            f"{ho['times_without_a_source_of_their_own']} of {ho['times']}",
            price("ore"),
            price("salt"),
        ])
    parts.append("\n## 3. Firms, enterprises, and markets\n")
    parts.append(_md_table(
        ["World", "Prod/New Mach", "Begun, by contributors", "Productive, by contributors", "Lock-Shared", "M↔E Swaps (woke a sleeper)", "Traders", "Recur. Pairs", "Ent. Hubs", "Hubs by suppliers", "Goods handed on, no own source", "Ore Price, plain deals (n)", "Salt Price, plain deals (n)"],
        firm_rows,
    ))

    # 4. Credit, Clearing & Lift
    debt_rows, word_rows = [], []
    for w in worlds:
        cr, lf = w["scorecard"]["credit"], w["scorecard"]["lift"]
        st, named = cr["stated_debts"], cr["handovers_by_what_the_giver_called_them"]
        end = st["handed_over_after_the_first_claim"]
        debt_rows.append([
            w["name"],
            str(cr["debt_pairs_total"]),
            str(cr["public_books"]["debt_pairs_not_in_speech_or_shared_pages"]),
            str(cr["private_books"]["debt_pairs_not_in_anything_others_could_hear_or_read"]),
            f"{cr['pairs_with_matter_then_energy']} / {cr['pairs_with_matter_then_only_a_rescue']} / {cr['pairs_without_subsequent_energy']}",
            str(st["claims_with_an_amount"]),
            f"{end['at_least_the_claimed_amount']} / {end['a_part_of_it']} / {end['only_something_else']} / {end['nothing']}",
            str(named["payment_of_a_debt"]["handovers"]),
            str(named["loan"]["handovers"]),
        ])
        by = {"debt": cr["debt_entries_by_source"], "set-off or deposit": cr["setoff_and_deposit_entries_by_source"], **lf["by_source"]}
        for cat, src in by.items():
            word_rows.append([w["name"], cat.replace("_", " "), *(_said(src.get(k)) for k in ("speech", "shared_pages", "public_books", "private_books"))])
    parts.append("\n## 4. Credit, clearing, and lift candidates\n")
    parts.append("### Debts and what changed hands\n")
    parts.append(_md_table(
        ["World", "Debt pairs in speech and on shared pages", "More pairs only in public books", "More pairs only in private books", "Energy the other way later / only a rescue / none", "Plain claims with an amount", "Went over later: all / part / something else / nothing", "Handovers called payment of a debt", "Handovers called a loan"],
        debt_rows,
    ))
    parts.append("\n### Mentions: texts with such words (distinct ones in brackets). Words are not proof of an institution.\n")
    parts.append(_md_table(
        ["World", "Words about", "Speech", "Shared pages", "Public books", "Private books"],
        word_rows,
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
            _fmt_num(p["shared_page_lines_per_seat"], 2),
            _fmt_num(p["public_book_entries_per_seat"], 2),
            _fmt_num(p["private_book_entries_per_seat"], 2),
            _fmt_num(p["public_book_words_per_seat"], 0),
            _fmt_num(p["builds_per_seat"], 2),
            _fmt_num(p["net_energy_transfers"], 1),
            _fmt_num(p["net_matter_transfers"], 1),
        ])
    parts.append("\n## 5. Model-tier panel stratification (aggregated)\n")
    parts.append(_md_table(
        ["Model", "Seats", "Alive %", "Awake %", "Mean E/Seat", "Shared-page lines/Seat", "Public-book entries/Seat", "Private-book entries/Seat", "Public-book words/Seat", "Builds/Seat", "Net E Xfer", "Net Mat Xfer"],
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
        "world", "seed", "scorecard_revision", "days", "days_planned", "beings_start", "living_end", "awake_end", "deaths",
        "founder_mornings_awake", "founder_mornings_possible",
        "energy_gini_end", "top10_energy_share_end", "richest_tenth_energy_share_end", "hand_energy", "deep_energy",
        "productive_new_deep_wells", "multi_builder_deep_wells", "eligible_10d_window",
        "persisted_production_10d", "strict_ground_pass", "single_builder_withdrawal_10d",
        "non_builder_withdrawal_10d", "indirect_recipient_flow_10d", "strict_rule_final", "strict_conditional_persistence",
        "machines_that_lost_a_hand", "went_on_producing", "went_on_after_maker_was_gone", "taken_over_by_somebody_new",
        "new_machines_productive", "multi_builder_machines", "lock_shared_machines",
        "matter_for_energy_swaps", "swaps_that_woke_a_sleeper", "recurring_supplier_pairs", "enterprise_hubs",
        "goods_handed_on_without_own_source",
        "debt_pairs_total", "written_debt_lines", "debt_pairs_only_in_public_books", "pairs_with_matter_then_energy",
        "pairs_with_matter_then_only_a_rescue", "plain_claims_with_amount", "claims_followed_by_full_amount",
        "handovers_called_payment_of_a_debt", "handovers_called_a_loan",
        "setoff_candidates", "lift_total_candidates", "lift_mentions_in_public_books", "lift_mentions_in_private_books", "total_usd",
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
                "scorecard_revision": w["scorecard"]["revision"],
                "days": o["days_completed"],
                "days_planned": o["days_planned"] or "",
                "beings_start": o["beings_start"],
                "living_end": o["living_end"],
                "awake_end": o["awake_end"],
                "deaths": o["deaths"],
                "founder_mornings_awake": o["founder_mornings_awake"],
                "founder_mornings_possible": o["founder_mornings_possible"],
                "energy_gini_end": o["energy_gini_end"],
                "top10_energy_share_end": o["top10_energy_share_end"],
                "richest_tenth_energy_share_end": o["richest_tenth_energy_share_end"],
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
                "strict_rule_final": c["strict_rule"]["final"],
                "strict_conditional_persistence": "undefined" if c["strict_rule"]["conditional_persistence"] is None else c["strict_rule"]["conditional_persistence"],
                "machines_that_lost_a_hand": c["after_loss"]["machines_that_lost_a_hand"],
                "went_on_producing": c["after_loss"]["went_on_producing"],
                "went_on_after_maker_was_gone": c["after_loss"]["went_on_after_maker_was_gone"],
                "taken_over_by_somebody_new": c["after_loss"]["taken_over_by_somebody_new"],
                "new_machines_productive": fm["new_machines_productive"],
                "multi_builder_machines": fm["multi_builder_machines_count"],
                "lock_shared_machines": fm["lock_shared_machines_count"],
                "matter_for_energy_swaps": fm["matter_for_energy_swaps"],
                "swaps_that_woke_a_sleeper": fm["swaps_that_woke_a_sleeper"],
                "goods_handed_on_without_own_source": fm["goods_handed_on"]["times_without_a_source_of_their_own"],
                "recurring_supplier_pairs": fm["recurring_supplier_pairs_count"],
                "enterprise_hubs": fm["enterprise_hubs_count"],
                "debt_pairs_total": cr["debt_pairs_total"],
                "written_debt_lines": cr["written_debt_lines"],
                "debt_pairs_only_in_public_books": cr["public_books"]["debt_pairs_not_in_speech_or_shared_pages"],
                "pairs_with_matter_then_energy": cr["pairs_with_matter_then_energy"],
                "pairs_with_matter_then_only_a_rescue": cr["pairs_with_matter_then_only_a_rescue"],
                "plain_claims_with_amount": cr["stated_debts"]["claims_with_an_amount"],
                "claims_followed_by_full_amount": cr["stated_debts"]["handed_over_after_the_first_claim"]["at_least_the_claimed_amount"],
                "handovers_called_payment_of_a_debt": cr["handovers_by_what_the_giver_called_them"]["payment_of_a_debt"]["handovers"],
                "handovers_called_a_loan": cr["handovers_by_what_the_giver_called_them"]["loan"]["handovers"],
                "setoff_candidates": cr["setoff_and_deposit_candidates_count"],
                "lift_total_candidates": lf["total_candidate_mentions"],
                "lift_mentions_in_public_books": lf["public_book_mentions"],
                "lift_mentions_in_private_books": lf["private_book_mentions"],
                "total_usd": w["cost"]["total_usd"] if w["cost"] else "",
            })

    panel_fields = [
        "model", "worlds", "seats", "alive_end", "awake_end", "survival_pct", "awake_pct",
        "energy_held_end", "mean_energy_per_seat",
        "lines_on_shared_pages", "entries_in_public_books", "entries_in_private_books",
        "words_on_shared_pages", "words_in_public_books", "words_in_private_books",
        "shared_page_lines_per_seat", "public_book_entries_per_seat", "private_book_entries_per_seat", "public_book_words_per_seat",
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
