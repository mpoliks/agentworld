"""Open World v3 research metrics: epistemic discovery, signal networks, multi-signature charters, and linguistic diversity.

Measures BOTH institutional emergence AND discourse openness (directly quantifying whether
removing forced status-report boilerplate and global Slack breaks the "Factorio Jira" register).

Usage:
    .venv/bin/python -m scripts.swarm.native.open_world_metrics path/to/game.json
"""

from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

LOGISTICAL_RE = re.compile(
    r"\b(?:tile|tiles|\d+,\d+|remaining|holding\s+\d+|relay\s+\d+|energy|gather(?:ing)?|moving\s+to|day\s+\d+)\b",
    re.IGNORECASE,
)


def _shannon_entropy(tokens: list[str]) -> float:
    if not tokens:
        return 0.0
    counts = Counter(tokens)
    total = len(tokens)
    return round(-sum((c / total) * math.log2(c / total) for c in counts.values()), 3)


def _discourse_stats(texts: list[str], sample_words: int = 400) -> dict:
    clean = [str(t).strip() for t in texts if str(t).strip()]
    if not clean:
        return {
            "entries": 0,
            "tokens": 0,
            "unique_words": 0,
            "ttr": 0.0,
            "shannon_entropy": 0.0,
            "ttr_400": None,
            "shannon_entropy_400": None,
            "non_logistical_share": 0.0,
        }
    words = [w for t in clean for w in re.findall(r"[a-zA-Z]{3,}", t.lower())]
    non_log = sum(1 for t in clean if len(LOGISTICAL_RE.findall(t)) <= 1)
    ttr_400, ent_400 = None, None
    if len(words) >= sample_words:
        chunks = [words[i : i + sample_words] for i in range(0, len(words) - sample_words + 1, sample_words)]
        ttr_400 = round(sum(len(set(c)) / sample_words for c in chunks) / len(chunks), 3)
        ent_400 = round(sum(_shannon_entropy(c) for c in chunks) / len(chunks), 3)
    return {
        "entries": len(clean),
        "tokens": len(words),
        "unique_words": len(set(words)),
        "ttr": round(len(set(words)) / max(1, len(words)), 3),
        "shannon_entropy": _shannon_entropy(words),
        "ttr_400": ttr_400,
        "shannon_entropy_400": ent_400,
        "non_logistical_share": round(non_log / len(clean), 3),
    }


def analyze(game: dict) -> dict:
    """Compute Open World v3 epistemic, civic, information-network, and discourse metrics."""
    log = game.get("log") or []
    inspects = [e for e in log if e.get("kind") == "inspect"]
    anomalies = [e for e in log if e.get("kind") == "anomaly"]
    combines = [e for e in log if e.get("kind") == "combine"]
    combines_ok = [e for e in combines if e.get("outcome") and e.get("outcome") != "nothing"]
    signals = [e for e in log if e.get("kind") == "signal"]
    posts = [e for e in log if e.get("kind") == "post"]
    signs = [e for e in log if e.get("kind") == "sign"]
    uses = [e for e in log if e.get("kind") == "use"]
    arrivals = [e for e in log if e.get("kind") == "arrival"]
    world_events = [e for e in log if e.get("kind") == "world_event"]
    newcomer_names = {e.get("name") for e in arrivals if e.get("name")}
    newcomer_reads = sum(1 for e in log if e.get("kind") == "read" and e.get("by") in newcomer_names)

    # Multi-signature charters: distinct writing numbers signed by >= 2 distinct hands
    by_writing: dict[int, set[str]] = {}
    for e in log:
        if e.get("kind") in ("wrote", "post", "sign") and e.get("number") is not None:
            s = by_writing.setdefault(int(e["number"]), set())
            if e.get("by"):
                s.add(e["by"])
            for h in e.get("signers") or ():
                s.add(h)
    multi_sig = [n for n, hands in by_writing.items() if len(hands) >= 2]

    # Discourse richness across speech and books
    say_texts = [e.get("text", "") for e in log if e.get("kind") in ("say", "signal")]
    book_texts = [
        t
        for e in log
        if e.get("kind") in ("book", "added to book")
        for t in (e.get("public", ""), e.get("private", ""))
        if t
    ]

    last_day = next((e for e in reversed(log) if e.get("kind") == "day"), {})
    anom_snaps = last_day.get("anomalies") or []
    return {
        "name": game.get("name", ""),
        "seed": game.get("seed"),
        "size": game.get("size"),
        "beings_total": len(game.get("minds") or {}),
        "epistemic": {
            "inspections": len(inspects),
            "anomalies_discovered": sum(bool(a.get("discovered")) for a in anom_snaps),
            "anomalies_activated_events": len(anomalies),
            "combine_attempts": len(combines),
            "compounds_synthesized": len(combines_ok),
            "distinct_compounds": sorted({e["outcome"] for e in combines_ok}),
            "distinct_discoverers": len({e.get("by") for e in combines_ok if e.get("by")}),
            "tonics_used": len(uses),
        },
        "information_and_civic": {
            "local_says": sum(e.get("kind") == "say" for e in log),
            "signal_transmissions": len(signals),
            "steles_posted": len(posts),
            "signatures_added": len(signs),
            "multi_signature_charters": len(multi_sig),
        },
        "macro_and_turnover": {
            "arrivals_total": len(arrivals),
            "arrivals_replacements": sum(e.get("reason") == "replacement" for e in arrivals),
            "arrivals_wanderers": sum(e.get("reason") == "frontier_wanderer" for e in arrivals),
            "newcomer_reads": newcomer_reads,
            "regional_drifts_triggered": sum(e.get("event") in ("regional_desiccation", "regional_bloom") for e in world_events),
        },
        "discourse": {
            "speech": _discourse_stats(say_texts),
            "books": _discourse_stats(book_texts),
        },
    }


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python -m scripts.swarm.native.open_world_metrics <game.json>")
    game = json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(analyze(game), indent=2))


if __name__ == "__main__":
    main()
