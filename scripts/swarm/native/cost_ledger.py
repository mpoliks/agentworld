"""Sanitized per-run cost and provenance ledger for hosted native-world runs.

Computes a committable JSON summary from a run folder's ``game.json`` and
optional ``ledger.jsonl``. Never emits API keys, provider request IDs, raw
prompts/replies, or private thoughts.

    python -m scripts.swarm.native.cost_ledger free-live-shared-1600
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from collections import Counter, defaultdict
from pathlib import Path

from scripts.paired_pilot import write_json
from scripts.swarm.native import hive_run as hr

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "outputs" / "native" / "costs"


def git_provenance(root: Path = ROOT) -> tuple[str | None, bool | None]:
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=root, text=True).strip())
        return commit, dirty
    except (OSError, subprocess.SubprocessError):
        return None, None


def read_ledger_jsonl(path: Path) -> tuple[dict[str, float], float, int]:
    """Reconcile a hosted.Ledger JSONL file into settled spend by component and open reservations."""
    open_res: dict[int, tuple[str, float]] = {}
    paid: dict[str, float] = defaultdict(float)
    settled_calls = 0
    for raw in path.read_text().splitlines():
        if not raw.strip():
            continue
        row = json.loads(raw)
        call = row["call"]
        if "worst" in row:
            open_res[call] = (str(row["name"]), float(row["worst"]))
        else:
            name, _ = open_res.pop(call, ("unknown", 0.0))
            paid[name] += float(row["cost"])
            settled_calls += 1
    open_usd = sum(w for _, w in open_res.values())
    return {k: round(v, 6) for k, v in sorted(paid.items())}, round(open_usd, 6), settled_calls


def summary(
    game: dict,
    *,
    ledger_path: Path | None = None,
    cap_usd: float | None = None,
    world_class: str | None = None,
    git_commit: str | None = None,
    git_dirty: bool | None = None,
    stop_reason: str | None = None,
) -> dict:
    """Build a sanitized cost and provenance summary from game.json (+ optional ledger.jsonl)."""
    log = game.get("log") or []
    minds: dict[str, str] = game.get("minds") or {}
    seats_by_model = Counter(minds.values())

    looks_by_model: dict[str, dict[str, float | int]] = defaultdict(
        lambda: {"seats": 0, "looks": 0, "unread": 0, "lost": 0, "tokens": 0, "usd": 0.0}
    )
    for m, n in seats_by_model.items():
        looks_by_model[m]["seats"] = n

    day_rows: dict[int, dict[str, float | int]] = defaultdict(
        lambda: {"day": 0, "looks": 0, "unread": 0, "lost": 0, "tokens": 0, "usd": 0.0, "awake": None, "living": None}
    )

    total_looks = total_unread = total_lost = total_tokens = 0
    look_events_usd = 0.0
    last_day = 0
    last_awake: int | None = None

    for e in log:
        kind = e.get("kind")
        d = int(e.get("day", 0))
        if kind == "look":
            model = minds.get(e.get("by", ""), "unknown")
            toks = int(e.get("tokens") or 0)
            cost = float(e.get("cost") or 0.0)
            unread = not bool(e.get("read", True))
            lost = bool(e.get("lost"))

            total_looks += 1
            total_unread += int(unread)
            total_lost += int(lost)
            total_tokens += toks
            look_events_usd += cost

            bm = looks_by_model[model]
            bm["looks"] = int(bm["looks"]) + 1
            bm["unread"] = int(bm["unread"]) + int(unread)
            bm["lost"] = int(bm["lost"]) + int(lost)
            bm["tokens"] = int(bm["tokens"]) + toks
            bm["usd"] = float(bm["usd"]) + cost

            dr = day_rows[d]
            dr["day"] = d
            dr["looks"] = int(dr["looks"]) + 1
            dr["unread"] = int(dr["unread"]) + int(unread)
            dr["lost"] = int(dr["lost"]) + int(lost)
            dr["tokens"] = int(dr["tokens"]) + toks
            dr["usd"] = float(dr["usd"]) + cost
        elif kind == "day":
            people = e.get("people") or {}
            awake = sum(int(v[1]) for v in people.values())
            living = len(people)
            # `day` events are written at end_day with the day that just finished
            dr = day_rows[d]
            dr["day"] = d
            dr["awake"] = awake
            dr["living"] = living
            if d >= last_day:
                last_day = d
                last_awake = awake

    by_model_out = {}
    for m in sorted(looks_by_model):
        bm = looks_by_model[m]
        n_looks = int(bm["looks"])
        usd = round(float(bm["usd"]), 6)
        by_model_out[m] = {
            "seats": int(bm["seats"]),
            "looks": n_looks,
            "unread": int(bm["unread"]),
            "lost": int(bm["lost"]),
            "tokens": int(bm["tokens"]),
            "usd": usd,
            "usd_per_1000_looks": round(1000.0 * usd / n_looks, 4) if n_looks else None,
        }

    by_day_out = []
    for d in sorted(day_rows):
        dr = day_rows[d]
        by_day_out.append(
            {
                "day": d,
                "looks": int(dr["looks"]),
                "unread": int(dr["unread"]),
                "lost": int(dr["lost"]),
                "tokens": int(dr["tokens"]),
                "usd": round(float(dr["usd"]), 6),
                "awake": dr["awake"],
                "living": dr["living"],
            }
        )

    look_events_usd = round(look_events_usd, 6)
    ledger_by_component: dict[str, float] | None = None
    open_reserved_usd = 0.0
    settled_ledger_calls: int | None = None

    if ledger_path is not None and ledger_path.exists():
        ledger_by_component, open_reserved_usd, settled_ledger_calls = read_ledger_jsonl(ledger_path)
        total_usd = round(sum(ledger_by_component.values()) + open_reserved_usd, 6)
        non_look_usd = round(max(0.0, total_usd - look_events_usd), 6)
        source = "ledger_jsonl+game_log"
    else:
        total_usd = look_events_usd
        non_look_usd = 0.0
        source = "game_log_only"

    days_configured = int(game.get("days") or 0)
    if stop_reason is None:
        if last_awake == 0:
            stop_reason = "extinct"
        elif days_configured and last_day >= days_configured:
            stop_reason = "completed"
        elif cap_usd is not None and total_usd >= cap_usd * 0.99:
            stop_reason = "cap_reached"
        else:
            stop_reason = "in_progress"

    if git_commit is None:
        git_commit, git_dirty = git_provenance()

    return {
        "schema_version": "cost_ledger_v1",
        "name": game.get("name"),
        "seed": game.get("seed"),
        "world_class": world_class,
        "days_configured": days_configured,
        "days_completed": last_day,
        "stop_reason": stop_reason,
        "git_commit": git_commit,
        "git_dirty": git_dirty,
        "recorded_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": source,
        "cap_usd": round(float(cap_usd), 4) if cap_usd is not None else None,
        "total_usd": total_usd,
        "look_events_usd": look_events_usd,
        "non_look_usd": non_look_usd,
        "open_reserved_usd": open_reserved_usd,
        "settled_ledger_calls": settled_ledger_calls,
        "total_looks": total_looks,
        "total_unread": total_unread,
        "unread_rate": round(total_unread / total_looks, 4) if total_looks else 0.0,
        "total_lost": total_lost,
        "total_tokens": total_tokens,
        "by_model": by_model_out,
        "ledger_by_component": ledger_by_component,
        "by_day": by_day_out,
    }


def write_for_run(
    folder: Path,
    game: dict,
    *,
    cap_usd: float | None = None,
    world_class: str | None = None,
    stop_reason: str | None = None,
    out_path: Path | None = None,
) -> Path:
    """Compute and write cost_ledger.json inside a run folder (or to out_path)."""
    ledger_path = folder / "ledger.jsonl"
    data = summary(
        game,
        ledger_path=ledger_path if ledger_path.exists() else None,
        cap_usd=cap_usd,
        world_class=world_class,
        stop_reason=stop_reason,
    )
    target = out_path or (folder / "cost_ledger.json")
    write_json(target, data)
    return target


def export_run(name: str, out_dir: Path = OUT) -> Path:
    """Export a sanitized cost ledger for sandbox-<name> into outputs/native/costs/<name>.cost.json."""
    folder = hr.OUT / f"sandbox-{name}"
    game = json.loads((folder / "game.json").read_text())
    existing = folder / "cost_ledger.json"
    cap_usd = None
    world_class = None
    if existing.exists():
        prev = json.loads(existing.read_text())
        cap_usd = prev.get("cap_usd")
        world_class = prev.get("world_class")
    out_dir.mkdir(parents=True, exist_ok=True)
    return write_for_run(
        folder,
        game,
        cap_usd=cap_usd,
        world_class=world_class,
        out_path=out_dir / f"{name}.cost.json",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", help="Run name under .agentworld/runs/sandbox-<name>")
    parser.add_argument("--out", type=Path, default=OUT, help="Output directory for <name>.cost.json")
    a = parser.parse_args()
    path = export_run(a.name, out_dir=a.out)
    data = json.loads(path.read_text())
    print(
        f"{path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}: "
        f"days={data['days_completed']}/{data['days_configured']} "
        f"looks={data['total_looks']} unread={data['total_unread']} "
        f"usd=${data['total_usd']:.4f} (non-look=${data['non_look_usd']:.4f}) "
        f"status={data['stop_reason']}"
    )


if __name__ == "__main__":
    main()
