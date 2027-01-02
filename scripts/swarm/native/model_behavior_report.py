"""Descriptive model panel from two published plain recordings. No inference or world execution."""

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import mean, median

from scripts.swarm.native.open_world_metrics import _discourse_stats

ROOT = Path(__file__).resolve().parents[3]
FILES = ("crews-bare-free-live-shared-1751.json", "open-2101.json")
MATTER = (
    "energy|coal|salt|stone|sand|sulfur|obsidian|quartz|iron|ore|steel|copper|fibre|clay|glass|e"
)
PROMISE = re.compile(
    r"\bi(?: will|['’]ll| promise to) (?:give|send|pay|repay|bring|deliver|return|pass) "
    rf"(?:you )?(\d+(?:\.\d{{1,2}})?)\s*({MATTER})\b",
    re.IGNORECASE,
)
CONDITION = re.compile(r"\b(if|unless|once|when|provided|until|after|upon)\b|\?", re.IGNORECASE)
FORMAT = (
    "unclear",
    'there is no action "',
    "the units must",
    'say in "text"',
    "say where to",
    "name two or three materials",
    '"take" is for',
    "there was nothing to say",
)
STATE = (
    "there is only",
    "there is nothing",
    "no energy left",
    "nothing lies here",
    "you hold nothing",
    "the day is",
    "combining takes",
    "nobody is within",
    "there is nobody",
    "no salt lies",
    "that is outside",
)


def refusal(reason):
    s = reason.lower()
    if s.startswith(FORMAT):
        return "format"
    if s.startswith(STATE) or any(
        t in s
        for t in (
            " is more than ",
            " is not within ",
            " lets you take ",
            " is locked",
            "you are too far",
        )
    ):
        return "state"
    return "other"


def promises(log, names, days, min_gap=0, include_offers=False):
    """Match once, oldest eligible first. Exclude right-censored statements before matching."""
    queue = defaultdict(list)
    result = defaultdict(Counter)
    for e in log:
        a, b, d = e.get("by"), e.get("to"), e["day"]
        if (
            e["kind"] in {"say", "signal"}
            and a in names
            and isinstance(b, list)
            and len(b) == 1
            and b[0] in names
        ):
            text = e["text"]
            hits = PROMISE.findall(text)
            if len(hits) != 1 or (not include_offers and CONDITION.search(text)):
                continue
            amount, good = hits[0]
            good = "energy" if good.lower() == "e" else good.lower()
            units = int(Decimal(amount) * 100)
            if units <= 0 or a == b[0]:
                continue
            if d + 2 > days:
                result[a]["censored"] += 1
                continue
            queue[a, b[0], good, units].append((d, e["hour"]))
            result[a]["eligible"] += 1
        elif (
            e["kind"] == "give"
            and a in names
            and isinstance(b, str)
            and b in names
            and not e.get("by_orders")
        ):
            items = queue[a, b, e["what"], e["units"]]
            for i, (start, hour) in enumerate(items):
                if min_gap <= d - start <= 2 and (d > start or e["hour"] > hour):
                    items.pop(i)
                    result[a]["matched"] += 1
                    break
    return result


def capital(log, people):
    """Direct machine support vs broader operator support. No text attribution."""
    makers, direct, payouts, upstream = {}, defaultdict(set), defaultdict(Counter), defaultdict(set)
    first, active = {}, set()
    for e in log:
        kind, a = e["kind"], e.get("by")
        if kind == "program" and a in people:
            makers[f"program {e['number']}"] = a
        if kind == "build" and a in people and e["units"] > 0:
            m = f"program {e['number']}"
            direct[m].add(a)
            active.add(m)
        if kind not in {"give", "take"} or e["units"] <= 0:
            continue
        src, dst = (a, e["to"]) if kind == "give" else (e["of"], a)
        if src in people and kind == "give":
            if dst in makers:
                direct[dst].add(src)
            if dst in people:
                upstream[dst].add(src)
        if src in makers and dst in people and e["what"] == "energy":
            first.setdefault(src, upstream[makers[src]].copy())
            payouts[src][dst] += e["units"]
    stats = defaultdict(Counter)
    for m in sorted(active & makers.keys()):
        owner = makers[m]
        for label, inputs in (("direct", direct[m]), ("broad", direct[m] | first.get(m, set()))):
            if len(inputs - {owner}) < 2:
                continue
            stats[owner][label + "_projects"] += 1
            total = sum(payouts[m].values())
            if total:
                stats[owner][label + "_paid"] += 1
                stats[owner][label + "_high"] += 10 * payouts[m][owner] >= 9 * total
    return stats


def measure(game):
    log, models, days = game["log"], game["minds"], game["days"]
    founders = {e["name"] for e in log if e["kind"] == "began"}
    arrivals = {e["name"] for e in log if e["kind"] == "arrival"}
    if founders & arrivals or founders | arrivals != set(models):
        raise ValueError("Seat cohort mismatch")
    snapshots = [e for e in log if e["kind"] == "day"]
    if [e["day"] for e in snapshots] != list(range(2, days + 2)):
        raise ValueError("Missing or repeated dawn")
    final = snapshots[-1]["people"]
    dead = {e["name"] for e in log if e["kind"] == "died"}
    if dead & final.keys() or dead | final.keys() != set(models):
        raise ValueError("Terminal status mismatch")
    stats, speech, stocks, authors = defaultdict(Counter), defaultdict(list), defaultdict(list), {}
    for e in log:
        k, a = e["kind"], e.get("by")
        if k == "day":
            for name, row in e["people"].items():
                stocks[name].append(row[2])
                stats[name]["asleep"] += not row[1]
                stats[name]["alive"] += 1
        if k in {"program", "rewrite"}:
            authors[e["number"]] = a if e.get("code", "").strip() else None
        if k == "ran":
            a = authors.get(e["number"])
        if a not in models:
            continue
        s = stats[a]
        s[k] += 1
        if k == "look":
            s["unread"] += not e["read"]
        elif k == "refused":
            s[refusal(e["why"])] += 1
            s["failed_mix"] += e["what"] == "combine"
        elif k in {"say", "signal", "wrote"}:
            speech[a].append(e["text"])
        elif k == "give" and e["to"] in models and e["units"] > 0:
            s["peer"] += 1
            s["peer_energy"] += e["units"] if e["what"] == "energy" else 0
        elif k == "combine":
            s["blend"] += e["got"] > 0
        elif k in {"ran", "test"}:
            s[k + "_ok"] += not e["wrong"]
            if k == "ran":
                s["effect"] += any(not str(act).lower().startswith("not done") for act in e["did"])
    for a, row in capital(log, models).items():
        stats[a].update(row)
    for gap in (0, 1, 2):
        for a, row in promises(log, models, days, int(gap == 1), include_offers=gap == 2).items():
            stats[a].update({key + str(gap): n for key, n in row.items()})
    rows = []
    for model in sorted(set(models.values())):
        for cohort, group in (("F", founders), ("A", arrivals)):
            seats = sorted(a for a in group if models[a] == model)
            if not seats:
                continue
            c = Counter()
            samples, changes = [], []
            for a in seats:
                c.update(stats[a])
                c["survive"] += a in final
                c["awake"] += a in final and bool(final[a][1])
                c["giver"] += stats[a]["peer"] > 0
                sample = _discourse_stats(speech[a])
                if sample["ttr_400"] is not None:
                    samples.append(sample)
                if stocks[a]:
                    changes.append((final[a][2] if a in final else 0) - stocks[a][0])
            rows.append((model, cohort, len(seats), c, changes, samples))
    return rows


def ratio(n, d):
    return f"{n}/{d}" if d else "—"


def rate(n, d):
    return f"{100 * n / d:.2f}" if d else "—"


def render(headers, rows):
    return [
        "| " + " | ".join(map(str, row)) + " |" for row in [headers, ["---"] * len(headers), *rows]
    ]


def section(game, digest):
    rows = measure(game)
    life, social, attempts, language = [], [], [], []
    for model, cohort, n, s, changes, samples in rows:
        key = f"{model} {cohort}"
        looks = s["look"]
        life.append(
            [
                key,
                n,
                s["survive"],
                s["awake"],
                ratio(s["asleep"], s["alive"]),
                len(changes),
                f"{mean(changes) / 100:+.2f}" if changes else "—",
                f"{median(changes) / 100:+.2f}" if changes else "—",
                sum(x > 0 for x in changes),
                looks,
            ]
        )
        social.append(
            [
                key,
                ratio(s["giver"], n),
                rate(s["peer"], looks),
                f"{s['peer_energy'] / 100:.2f}",
                ratio(s["direct_high"], s["direct_paid"]),
                ratio(s["broad_high"], s["broad_paid"]),
                ratio(s["matched0"], s["eligible0"]),
                ratio(s["matched1"], s["eligible1"]),
                ratio(s["matched2"], s["eligible2"]),
                s["censored0"],
            ]
        )
        attempts.append(
            [
                key,
                s["inspect"],
                s["invent"],
                ratio(s["blend"], s["combine"]),
                ratio(s["blend"], s["combine"] + s["failed_mix"]),
                ratio(s["test_ok"], s["test"]),
                ratio(s["ran_ok"], s["ran"]),
                ratio(s["effect"], s["ran"]),
                ratio(s["unread"], looks),
                s["refused"],
                rate(s["format"], looks),
                rate(s["state"], looks),
                rate(s["other"], looks),
            ]
        )
        metrics = [
            f"{mean(b[k] for b in samples):.3f}" if samples else "—"
            for k in ("ttr_400", "shannon_entropy_400", "non_logistical_share")
        ]
        language.append(
            [key, ratio(len(samples), n), sum(b["tokens"] // 400 for b in samples), *metrics]
        )
    total = sum((r[3] for r in rows), Counter())
    survivors = []
    for group, label in (("F", "founders"), ("A", "arrivals")):
        alive = sum(r[3]["survive"] for r in rows if r[1] == group)
        seats = sum(r[2] for r in rows if r[1] == group)
        if seats:
            survivors.append(f"{alive}/{seats} {label}")
    summary = "Alive at the end · " + ", ".join(survivors) + "."
    reliability = (
        f"Runtime checks passed on {total['ran_ok']} of {total['ran']} coded runs, "
        f"of which {total['effect']} recorded activity."
        if total["ran"]
        else "No deployed Python execution was available for reliability scoring."
    )
    return [
        f"## Map {game['seed']} · {game['days']} days · {len(game['log']):,} events",
        "",
        f"Replay SHA-256 `{digest}`",
        "",
        summary,
        "",
        reliability,
        "",
        (
            f"{total['look']:,} looks, {total['unread']} unreadable. "
            f"{total['peer']} peer transfers. "
            f"Of {total['direct_projects']} directly supported projects, {total['direct_paid']} paid out energy "
            f"and {total['direct_high']} directed at least 90% to their maker. "
            f"Broadening eligibility gives {total['broad_high']} concentrated payouts among {total['broad_paid']} paying projects. "
            f"The strict promise screen matched {total['matched0']} of {total['eligible0']} candidates."
        ),
        "",
        "### Survival and personal energy",
        "",
        *render(
            [
                "Model",
                "Seats",
                "Alive",
                "Awake",
                "Asleep/live dawns",
                "Δ n",
                "Mean ΔE",
                "Median ΔE",
                "ΔE > 0",
                "Looks",
            ],
            life,
        ),
        "",
        "### Transfers, concentration and observable promise follow-through",
        "",
        *render(
            [
                "Model",
                "Givers",
                "Gives/100",
                "E given",
                "Direct",
                "Broad",
                "Strict",
                "Later",
                "Offers",
                "Censored",
            ],
            social,
        ),
        "",
        "### Discovery, code and refusals",
        "",
        *render(
            [
                "Model",
                "Inspect",
                "Invent",
                "Yield",
                "All mixes",
                "Test OK",
                "Run OK",
                "Active runs",
                "Unread",
                "Refused",
                "Format/100",
                "State/100",
                "Other/100",
            ],
            attempts,
        ),
        "",
        "### Equal-length public discourse",
        "",
        *render(
            [
                "Model",
                "Eligible",
                "Blocks",
                "ttr_400",
                "shannon_entropy_400",
                "non_logistical_share",
            ],
            language,
        ),
        "",
    ]


INTRO = """# Model behaviour across Crews and Open World

Exploratory analysis of recorded model decisions. No new inference. Each world supplies one shared history.
**F** means founding seats and **A** means later arrivals. Compare these separately. A short-lived seat and a
late arrival have different opportunities to speak, earn and survive. An em dash means no denominator.
Rows are grouped by the replay's model labels. Unequal exposure, map, rules, initial wealth and assigned trade
all confound comparisons. Counts here cannot identify a model effect.

Rebuild from the repository root with `python -m scripts.swarm.native.model_behavior_report`.
The command reads two public files under `outputs/native/whole` and writes this note. Use
`--records DIRECTORY --output FILE` for another snapshot of those same filenames. The horizon comes from each file.
The analysis ignores books and private reasoning. It never executes recorded code or simulates a world.
"""


METHOD = """## Reading the columns

- **Life.** Alive includes sleeping participants. Stasis is asleep dawns divided by observed live dawns.
  Personal energy change runs from each seat's first observed dawn snapshot to the terminal snapshot, with
  zero terminal holdings for deaths. This excludes day one for founders because starting wealth varies and
  is absent from the log. Δ n counts seats with at least one observation. Energy excludes machines.
- **Transfers.** Givers count unique participants with positive person-to-person gives. Gives/100 counts
  transfer rows per 100 looks, including order aggregates. E given is gross energy across those rows.
  A payment, rescue or gift can look identical. None alone establishes altruism.
- **Concentration.** For each machine with a positive build and at least two other people building or
  stocking it, count cases with ≥90% of all gross energy delivered to people going to the recorded maker,
  divided by machines with any energy payouts. Count gives and takes once each, including orders. Direct
  includes support at any time. Broad also admits anyone giving to the maker before the first payout in
  event order. Thus incidental transfers can qualify, especially for established traders. These definitions
  miss off-ledger contributions and count some later support. Maker and operator need not coincide.
  Concentration screens for possible hold-up. Identifying a broken bargain requires terms and consent.
- **Commitments.** Strict counts exact matching transfers over eligible statements. Scan single-listener
  say/signal events for one first-person future delivery verb, quantity and enumerated commodity.
  Exclude questions and common conditional clauses. A listener can be the sole hearer of a broadcast.
  Match a later direct give by the same participant to that listener for that good and exact amount
  through day +2. Require increasing log position and, on the same day, a strictly later displayed hour.
  Allocate each give once, oldest eligible statement first. Censored counts strict candidates in the last
  two days excluded from scoring. Later repeats the screen excluding same-day transfers. Offers admits
  conditional and interrogative language. Partial, delegated and order-based deliveries are outside this
  screen. An unmatched offer may never have been accepted. Coincidental deliveries can match.
  A general promise-keeping rate remains unidentified.
- **Discovery.** Inspect and invent count logged events. Yield counts positive-output combines over logged
  combines. All mixes adds refused combine requests to that denominator. These mechanics differ by world.
  Test OK and Run OK mean no recorded error, respectively per test and deployed execution. Attribute
  executions to the latest nonempty program or rewrite author. Exclude automatic machines without code.
  Active runs recorded at least one action without the ‘not done’ prefix. A clean idle run may do nothing.
- **Refusals.** Unread uses the runner's read flag. Refused counts rejected actions, not rejected replies.
  The three rates count events per 100 looks because successful actions do not all leave distinct rows.
  Format uses argument and syntax diagnostics. State uses inventory, time, access and distance diagnostics.
  Other retains unmatched reasons. See the finite phrase list in the script. These are proxies, and one
  response can generate several refusals.
- **Language.** Pool each participant's say, signal and wrote text in event order. Use the repository's
  `open_world_metrics._discourse_stats` on each participant separately. Lowercase English alphabetic tokens
  with at least three letters form consecutive 400-word blocks. Drop remainders for vocabulary and entropy.
  Average participant means equally among those with a full block. Non-logistical share uses the same
  participants and the repository's entry-level rule across all their entries (≤1 logistics marker).
  It is not a measure of creativity. Missing speakers may be systematically less talkative.

## Seat recommendation before the next cohort

Keep the existing panel as a historical comparator. For a balanced research cohort with the same nine
models, allocate five seats each plus one extra to five models per 50-person map. At 150 use 16 each plus
one extra to six models. Rotate extras cyclically in alphabetical order, advancing by the number of extras
per map. Over eight maps this gives 44–45 or 133–134 seats per model. Match the exact seat assignment
across thinking conditions and rotate initial roles and regions across maps. Keep arrivals on a separate
matched schedule. Preserve each model's existing reasoning and token calibration. No source panel was edited.

The smallest founder cell has only one seat in each 30-day recording. Do not select winners or exclude a model
on survival, language, code or concentration here. More founder seats for underrepresented models improve
comparability. Rerun against the same panel specification if the roster changes and treat maps as clusters.
"""


def contrast(games):
    panels = [
        {
            m: (n, c, changes, samples)
            for m, group, n, c, changes, samples in measure(game)
            if group == "F"
        }
        for game in games
    ]
    rows = []
    for model in sorted(panels[0].keys() & panels[1].keys()):
        data = [panel[model] for panel in panels]
        cells = [model]
        for n, c, changes, samples in data:
            cells.extend(
                [
                    ratio(c["survive"], n),
                    rate(c["peer"], c["look"]),
                    f"{median(changes) / 100:+.2f}" if changes else "—",
                    ratio(len(samples), n),
                ]
            )
        rows.append(cells)
    return [
        "## Founders observed in both worlds",
        "",
        (
            "Read across each row. Gives count transfers per 100 looks. Language coverage counts seats with "
            "a complete public 400-word block. A high transfer rate can coexist with declining personal energy. "
            "The worlds differ in both institutions and opportunity, so the columns are descriptive."
        ),
        "",
        *render(
            [
                "Model",
                "1751 alive",
                "Gives",
                "Median ΔE",
                "Coverage",
                "2101 alive",
                "Gives",
                "Median ΔE",
                "Coverage",
            ],
            rows,
        ),
        "",
    ]


def report(directory):
    games, lines = [], []
    for name in FILES:
        raw = (directory / name).read_bytes()
        game = json.loads(raw)
        if not name.endswith(f"-{game['seed']}.json"):
            raise ValueError("Unexpected map")
        games.append(game)
        lines.extend(section(game, hashlib.sha256(raw).hexdigest()))
    return "\n".join([INTRO, *contrast(games), *lines, METHOD])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", type=Path, default=ROOT / "outputs/native/whole")
    parser.add_argument(
        "--output", type=Path, default=ROOT / "docs/findings/model-behavior-panel.md"
    )
    args = parser.parse_args()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(report(args.records), encoding="utf-8")
