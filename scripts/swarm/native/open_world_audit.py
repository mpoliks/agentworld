"""Exploratory Open World event audit. Reads JSON only, never runs a world or prints text."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from scripts.swarm.native.open_world_metrics import _discourse_stats

PUBLISHED_30 = "f773f413ca7b8ad51f426204efc4956552d63c133c9752dfbc23689fc39b0a83"
WORDS = {"say", "signal", "wrote", "sign"}
TRAITS = [
    "medicinal",
    "volatility",
    "optics",
    "resonance",
    "edge",
    "mark",
    "durability",
    "insulation",
]
CANON = {
    "coal iron": "steel",
    "clay quartz": "ceramic",
    "herbs salt": "tonic",
    "glass quartz": "lens",
    "resin sulfur": "sealant",
    "clay resin": "pigment",
}
PROMISE = re.compile(
    r"\bi(?:[’']ll| will| promise to| agree to)?\s+"
    r"(owe|give|bring|hand over|hand|send|pay back|pay|repay|return|deliver|lend|offer|trade)\b",
    re.IGNORECASE,
)
PROGRAM = re.compile(r"program (\d+)$")


def ratio(a, b):
    return round(a / b, 6) if b else None


def concentration(values):
    """Include zeroes for unpaid contributors. Undefined if no delivery."""
    x = sorted(values)
    s, n = sum(x), len(x)
    return {
        "gini": ratio(sum((2 * i - n + 1) * v for i, v in enumerate(x)), n * s),
        "hhi": ratio(sum(v * v for v in x), s * s),
    }


def shares(table):
    total = sum(table.values())
    return {p: {"units": v, "share": str(Fraction(v, total))} for p, v in sorted(table.items())}


def flows(log):
    for i, e in enumerate(log):
        if e["kind"] in {"give", "take"} and e["units"] > 0:
            src, dst = (e["by"], e["to"]) if e["kind"] == "give" else (e["of"], e["by"])
            yield i, src, dst, e["what"], e["units"]


def capital(log, people, transfers, dawns):
    books = defaultdict(lambda: defaultdict(Counter))
    first = {}
    for i, e in enumerate(log):
        if e["kind"] == "build" and e["by"] in people and e["units"] > 0:
            z = f"program {e['number']}"
            books[z]["build/" + e["what"]][e["by"]] += e["units"]
            first.setdefault((z, e["by"]), i)
    for i, a, b, good, n in transfers:
        if PROGRAM.fullmatch(b) and a in people:
            books[b]["stock/" + good][a] += n
            first[b, a] = min(first.get((b, a), i), i)
        if PROGRAM.fullmatch(a) and b in people:
            books[a]["out/" + good][b] += n
    final = dawns[-1]["people"]
    ledger = {}
    for z, channels in sorted(books.items()):
        ins = {k: c for k, c in channels.items() if not k.startswith("out/")}
        inputs = set().union(*ins.values())
        builders = set().union(*(v for k, v in ins.items() if k.startswith("build/")))
        alive = inputs & final.keys()
        sleeping = {p for p in alive if not final[p][1]}
        out = {}
        for k, c in channels.items():
            if k.startswith("out/"):
                universe = inputs | c.keys()
                out[k[4:]] = {
                    "allocation": shares({p: c[p] for p in universe}),
                    **concentration(c[p] for p in universe),
                }
        exposed = [
            row[1]
            for d in dawns
            for p, row in d["people"].items()
            if p in inputs and d["day"] > log[first[z, p]]["day"]
        ]
        ledger[z] = {
            "inputs": {k: shares(c) for k, c in ins.items()},
            "payouts": out,
            "builders": sorted(builders),
            "contributors": sorted(inputs),
            "alive": sorted(alive),
            "asleep": sorted(sleeping),
            "living_contributor_dawns": len(exposed),
            "stasis_share_after_contribution": ratio(sum(not x for x in exposed), len(exposed)),
            "survival": ratio(len(alive), len(inputs)),
            "stasis_among_survivors": ratio(len(sleeping), len(alive)),
            "first_input_event": {p: first[z, p] for p in sorted(inputs)},
        }
    for z, data in ledger.items():
        operator = next(
            (e["by"] for e in log if e["kind"] == "program" and z == f"program {e['number']}"), None
        )
        first_payout = next(
            (i for i, a, b, good, _ in transfers if a == z and b in people and good == "energy"),
            None,
        )
        if operator and first_payout is not None:
            data["builder_of_record"] = operator
            data["first_energy_payout"] = first_payout
            data["possible_helpers"] = {}
            for period, limit in [("before_payout", first_payout), ("all_dates", len(log))]:
                group = {p for p, i in data["first_input_event"].items() if i < limit}
                group.update(
                    a
                    for i, a, b, _, _ in transfers
                    if i < limit and a in people and b == operator and log[i]["kind"] == "give"
                )
                group.discard(operator)
                data["possible_helpers"][period] = {
                    "people": sorted(group),
                    "alive": len(group & final.keys()),
                }
    return ledger


def commitments(log, people, transfers):
    """Single exact amount per clause. No fuzzy equivalence, splitting or transfer reuse."""
    names = {p.lower(): p for p in people}
    names.update(
        {f"program {e['number']}": f"program {e['number']}" for e in log if e["kind"] == "program"}
    )
    goods = {
        e[k].lower()
        for e in log
        for k in ("what", "outcome", "thing")
        if e["kind"] in {"give", "take", "build", "gather", "combine", "make"} and e.get(k)
    }
    goods.update(
        [
            "energy",
            "iron",
            "salt",
            "copper",
            "stone",
            "ore",
            "coal",
            "quartz",
            "resin",
            "herbs",
            "obsidian",
            "sulfur",
            "timber",
            "sand",
        ]
    )

    def choices(xs):
        return "|".join(re.escape(x) for x in sorted(xs, key=lambda x: (-len(x), x)))

    who = rf"(?:you|{choices(names)})"
    amount = re.compile(
        rf"^\s+(?:(?P<before>{who})\s+)?(?:my\s+)?(?P<n>\d+(?:\.\d{{1,2}})?|\.\d{{1,2}})\s+"
        rf"(?P<good>{choices(goods)})\b(?:\s+to\s+(?P<after>{who})\b)?",
        re.IGNORECASE,
    )
    available = defaultdict(list)
    for entry in transfers:
        i, a, b, good, n = entry
        available[a, b, good.lower(), n].append(i)
    used, rows = set(), []
    for i, e in enumerate(log):
        if e["kind"] not in WORDS:
            continue
        text = e.get("text", "")
        for hit in PROMISE.finditer(text):
            row = {
                "event": i,
                "day": e["day"],
                "source": e["kind"],
                "by": e["by"],
                "verb": hit[1].lower(),
                "status": "unparsed",
            }
            rows.append(row)
            match = amount.match(text[hit.end() :])
            if not match:
                continue
            dst = (match["before"] or match["after"] or "you").lower()
            to = e.get("to")
            target = (
                names.get(dst)
                if dst != "you"
                else (to[0] if isinstance(to, list) and len(to) == 1 and to[0] in people else None)
            )
            n = int(Decimal(match["n"]) * 100)
            good = match["good"].lower()
            row.update(target=target, units=n, good=good)
            if not target or not n or target == e["by"]:
                row["status"] = "ambiguous"
                continue
            row["status"] = "no_exact_match"
            for j in available[e["by"], target, good, n]:
                if j <= i or j in used:
                    continue
                x = log[j]
                # Order tallies are appended late. The entire interval must follow the words.
                if x["day"] == e["day"] and x["hour"] <= e["hour"]:
                    continue
                # Nearby reverse transfers support hand review, never assign them as settlement.
                row["reverse_events"] = [
                    r
                    for r, u, v, _, _ in transfers
                    if r > i
                    and (u, v) == (target, e["by"])
                    and abs(log[r]["day"] - x["day"]) <= 1
                    and (log[r]["day"] > e["day"] or log[r]["hour"] > e["hour"])
                ]
                used.add(j)
                row.update(
                    status="candidate",
                    transfer=j,
                    lag_days=x["day"] - e["day"],
                    by_orders=bool(x.get("by_orders")),
                    kind=x["kind"],
                )
                break
    return {"status": dict(Counter(r["status"] for r in rows)), "rows": rows}


def dist(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def clusters(points, radius):
    """Connected components of the first observed dawn. Keep wanderers separate."""
    labels = {}
    remaining = set(points)
    while remaining:
        start = min(remaining)
        remaining.remove(start)
        group, queue = {start}, [start]
        while queue:
            p = queue.pop()
            near = {q for q in remaining if dist(points[p], points[q]) <= radius}
            group.update(near)
            queue.extend(sorted(near))
            remaining.difference_update(near)
        if len(group) >= 3:
            labels.update({p: start for p in group})
    return labels


def contact(log, dawns, radius=8):
    origins = {p: row[0] for p, row in dawns[0]["people"].items()}
    groups = clusters(origins, radius)

    def across(a, b):
        return a in groups and b in groups and groups[a] != groups[b]

    first_near = None
    for d in dawns:
        pairs = combinations(sorted(d["people"].keys() & groups.keys()), 2)
        pair = next(
            (
                [p, q]
                for p, q in pairs
                if across(p, q) and dist(d["people"][p][0], d["people"][q][0]) <= 2
            ),
            None,
        )
        if pair:
            first_near = {"dawn": d["day"], "pair": pair}
            break
    messages, anonymous, chains = [], 0, []
    texts = defaultdict(set)
    steles = {s["id"] for d in dawns for s in d.get("steles", [])}
    for i, e in enumerate(log):
        k, a = e["kind"], e.get("by")
        if k in {"say", "signal"}:
            if k == "signal":
                chains.append({"event": i, "via": e["via"]})
            if isinstance(e["to"], list):
                for b in e["to"]:
                    if across(a, b):
                        messages.append({"event": i, "day": e["day"], "pair": [a, b]})
            else:
                anonymous += 1
        if k in {
            "sign",
            "wrote",
            "post",
            "read",
            "writing taken",
            "writing handed",
            "writing picked up",
        }:
            for p in (a, e.get("to"), *e.get("signers", []), *e.get("hands", [])):
                if p in groups:
                    texts[e["number"]].add(groups[p])
    return {
        "cluster_sizes": dict(Counter(groups.values())),
        "unassigned": sorted(origins.keys() - groups.keys()),
        "first_near": first_near,
        "first_message": messages[0] if messages else None,
        "cross_message_edges": len(messages),
        "count_only_messages": anonymous,
        "chains": chains,
        "cross_texts": [
            {"id": n, "stele": n in steles, "groups": sorted(v)}
            for n, v in texts.items()
            if len(v) > 1
        ],
    }


def relays(log, dawns):
    result = {}
    for r in dawns[0].get("relays", []):
        at = (r["x"], r["y"])

        def near(e, xy=at):
            return e["kind"] == "inspect" and e.get("target") == "ground" and dist(e["at"], xy) <= 8

        inspections = [e for e in log if near(e)]
        seen = [d["day"] for d in dawns if any(dist(p[0], at) <= 8 for p in d["people"].values())]
        deposits = [e for e in log if e["kind"] == "give" and e["to"] == f"relay {r['id']}"]
        paid = [e for e in log if e["kind"] == "relay" and e["id"] == r["id"]]
        result[str(r["id"])] = {
            "first_ground_survey_in_range": inspections[0]["day"] if inspections else None,
            "surveyors": sorted({e["by"] for e in inspections}),
            "first_dawn_in_range": min(seen, default=None),
            "deposits": len(deposits),
            "fulfilled": len(paid),
            "first_fulfilled": paid[0]["day"] if paid else None,
        }
    return result


def synthesis(log):
    depth, made, used, recipes = {}, Counter(), Counter(), Counter()
    seen = defaultdict(set)
    outcomes = Counter()
    anomalies, forces = [], Counter()
    for i, e in enumerate(log):
        k = e["kind"]
        if k == "refused" and e.get("what") == "combine":
            outcomes["refused"] += 1
        if k == "combine":
            out = e["outcome"]
            if out == "nothing" or not e["got"]:
                outcomes["nothing"] += 1
                continue
            ingredients = sorted(e["inputs"])
            generation = 1 + max(depth.get(x, 0) for x in ingredients)
            pair = " ".join(ingredients)
            category = "canonical" if CANON.get(pair) == out and not e.get("custom") else "other"
            if e.get("custom"):
                category = "custom"
            recipes[category] += 1
            if generation > 1:
                recipes["recursive"] += 1
            outcomes["success"] += 1
            seen[out].add(tuple(ingredients))
            depth.setdefault(out, generation)
            made.update(set(e.get("traits", [])))
        if k == "use":
            used[e["effect"]] += 1
        if k == "anomaly":
            anomalies.append({"event": i, "id": e["id"], "rupture": bool(e.get("rupture"))})
        if k in {"force", "blow"}:
            forces[k] += 1
    denominator = outcomes["success"] + outcomes["nothing"]
    return {
        "attempts": outcomes,
        "success_rate": ratio(outcomes["success"], denominator),
        "failure_rate": ratio(outcomes["nothing"], denominator),
        "recipes": recipes,
        "first_observed_depth": depth,
        "multiple_recipes_same_name": sorted(k for k in seen if len(seen[k]) > 1),
        "traits": {t: {"synthesis": made[t], "explicit_use": used[t]} for t in TRAITS},
        "other_use_effects": {k: v for k, v in used.items() if k not in TRAITS},
        "anomaly_events": anomalies,
        "force": forces["force"],
        "blows": forces["blow"],
    }


def institutions(log, transfers, people):
    locks, custody, pending = [], [], {}
    marks, holders = {}, defaultdict(set)
    lines = defaultdict(Counter)
    for i, e in enumerate(log):
        k, n = e["kind"], e.get("number")
        if k.startswith("co_lock"):
            locks.append(
                {"event": i, "kind": k, "machine": n, "custodians": e.get("custodians", [])}
            )
        if k == "sealed_design":
            marks[e["thing"]] = i
        if k in {"writing handed", "writing taken", "writing destroyed"}:
            a = e["of"] if k == "writing taken" else e["by"]
            b = e["by"] if k == "writing taken" else e.get("to", "")
            if PROGRAM.fullmatch(a):
                custody.append(
                    {
                        "event": i,
                        "id": n,
                        "machine": a,
                        "action": "destroy" if not b else "release",
                        "deposit": pending.pop((a, n), None),
                    }
                )
            if PROGRAM.fullmatch(b):
                pending[b, n] = i
                custody.append({"event": i, "id": n, "machine": b, "action": "deposit"})
    for i, a, b, good, units in transfers:
        if good in marks and i > marks[good]:
            holders[good].update({a, b} & people)
        if (
            good == "energy"
            and log[i].get("lost", 0) > 0
            and (PROGRAM.fullmatch(a) or PROGRAM.fullmatch(b))
        ):
            lines[a, b].update({"deliveries": 1, "units": units, "loss": log[i]["lost"]})
    return {
        "co_locks": locks,
        "sealed_designs": len(marks),
        "circulating_sealed": {k: sorted(v) for k, v in holders.items() if len(v) >= 3},
        "writing_custody": custody,
        "wire_edges": [
            {"from": a, "to": b, "reciprocal": (b, a) in lines, **v}
            for (a, b), v in sorted(lines.items())
        ],
    }


def discourse(log, days):
    result = []
    for start in range(1, days + 1, 10):
        texts = [
            e.get("text", "") for e in log if e["kind"] in WORDS and start <= e["day"] < start + 10
        ]
        stats = _discourse_stats(texts)
        if not stats["entries"]:
            stats["non_logistical_share"] = None
        result.append(
            {"start": start, "end": min(start + 9, days), "blocks": stats["tokens"] // 400, **stats}
        )
    return result


def audit(game):
    log = game["log"]
    people = set(game["minds"])
    dawns = [e for e in log if e["kind"] == "day"]
    if not dawns or [e["day"] for e in dawns] != list(range(2, game["days"] + 2)):
        raise ValueError("Requires consecutive closing dawns for all recorded days")
    transfers = list(flows(log))
    daily = []
    for d in dawns:
        day = d["day"] - 1
        counts = Counter(e["kind"] for e in log if e["day"] == day)
        daily.append(
            {
                "day": day,
                "closing_dawn": day + 1,
                "alive": len(d["people"]),
                "awake": sum(bool(r[1]) for r in d["people"].values()),
                "energy": sum(r[2] for r in d["people"].values()),
                "person_gifts": sum(
                    log[i]["day"] == day
                    and log[i]["kind"] == "give"
                    and a in people
                    and b in people
                    for i, a, b, _, _ in transfers
                ),
                **{
                    k: counts[k]
                    for k in (
                        "say",
                        "signal",
                        "wrote",
                        "sign",
                        "combine",
                        "build",
                        "force",
                        "relay",
                    )
                },
            }
        )
    return {
        "seed": game["seed"],
        "days": game["days"],
        "daily": daily,
        "machines": capital(log, people, transfers, dawns),
        "claims": commitments(log, people, transfers),
        "contact": {str(r): contact(log, dawns, r) for r in (4, 8, 12)},
        "relays": relays(log, dawns),
        "synthesis": synthesis(log),
        "institutions": institutions(log, transfers, people),
        "discourse": discourse(log, game["days"]),
    }


def render(a):
    machines = a["machines"]
    multi = {z: m for z, m in machines.items() if len(m["contributors"]) >= 2}
    claims, chem, inst = a["claims"], a["synthesis"], a["institutions"]
    n = chem["attempts"]
    successes = n["success"]
    recursive = chem["recipes"]["recursive"]
    contacts = a["contact"]["8"]
    out = [
        f"# Open World {a['seed']} · {a['days']} days",
        "",
        (
            "**Exploratory audit of one published model history.** The log establishes movements of goods. "
            "It cannot establish intent, enforceability or what would have happened under another rule."
        ),
        "",
        (
            f"{len(multi)} machines received direct inputs from multiple people. "
            f"{sum('energy' in m['payouts'] for m in multi.values())} delivered energy to at least one person. "
            f"The public log contains {sum(d['person_gifts'] for d in a['daily'])} person-to-person gift rows."
        ),
        "",
        "## Production and distribution",
        "",
        (
            "Each contributor built the machine or stocked it directly, including via executed orders. "
            "The JSON separates gross construction and stock by material in hundredths and gives exact fractional shares. "
            "Pooling a unit of energy with a unit of ore would impose a price. Stock can also be withdrawn or built in later. "
            "Do not add those channels to infer net investment."
        ),
        "",
        (
            "Energy concentration includes direct withdrawals and machine gifts. "
            "The Gini includes unpaid contributors and other recipients. HHI sums squared payout fractions. "
            "Both are undefined without a payout. The table shows survival and stasis (asleep among survivors) at the final dawn. The JSON also counts sleeping as a fraction of living contributor dawns after first input."
        ),
        "",
        "|Machine|Builders|Contributors|Alive|Asleep|Energy delivered|Largest recipient|Gini|HHI|",
        "|---|---:|---:|---:|---:|---:|---|---:|---:|",
    ]
    for z, m in sorted(multi.items(), key=lambda item: int(item[0].split()[1])):
        paid = m["payouts"].get("energy", {})
        amounts = {p: r["units"] for p, r in paid.get("allocation", {}).items()}
        winner = max(amounts, key=amounts.get) if amounts else None
        top = f"{winner} {amounts[winner] / 100:.2f}" if winner else "—"
        out.append(
            f"|{z}|{len(m['builders'])}|{len(m['contributors'])}|{len(m['alive'])}|{len(m['asleep'])}|"
            f"{sum(amounts.values()) / 100:.2f}|{top}|{paid.get('gini', '—')}|{paid.get('hhi', '—')}|"
        )
    if a["sha256"] == PUBLISHED_30:
        out.extend(
            [
                "",
                "### Why the definition of a helper matters",
                "",
                (
                    "On [the original reading](https://github.com/mpoliks/agentworld/issues/56#issuecomment-8297568240) "
                    "eight helped Isko and six helped Brim. Only Brim built or stocked program 19 directly. "
                    "People can help through a builder, but the ledger cannot earmark a gift to that builder. "
                    "We count both direct contributors and anyone giving to the founder, excluding the founder. "
                    "The early screen stops immediately before the first energy payout in log order."
                ),
                "",
                "|Pump|Founder receipts / paid out|Helper survival early|Helper survival all dates|",
                "|---|---:|---:|---:|",
            ]
        )
        for z in ("program 15", "program 19"):
            data = machines[z]
            alloc = data["payouts"]["energy"]["allocation"]
            founder = data["builder_of_record"]
            helpers = data["possible_helpers"]
            cells = [
                f"{v['alive']}/{len(v['people'])}"
                for v in (helpers["before_payout"], helpers["all_dates"])
            ]
            out.append(
                f"|{z} ({founder})|{alloc[founder]['units'] / 100:.2f} / "
                f"{sum(r['units'] for r in alloc.values()) / 100:.2f}|{'|'.join(cells)}|"
            )
        out += [
            "",
            (
                "Both pumps paid one person almost everything. Neither uniform time rule recovers both "
                "reported survival denominators. A purpose-by-purpose reading is needed. Gross payouts can include "
                "deposited energy, and subsequent gifts by operators may come from any source."
            ),
        ]
    out += [
        "",
        "## What people said and what moved",
        "",
        (
            "A first-person verb screen on speech, signals, written lines and signatures includes offers, rates and conditional terms. "
            "Parse an immediately specified amount, material and named beneficiary or sole listener. "
            "Match the first unused exact transfer with the same direction later in the log and strictly later on the clock. "
            "Only executed give/take records count. An order tally must start later and match in aggregate. "
            "Split amounts, ties, multiple clauses, implied names and anonymous audiences limit recall. "
            "A match alone cannot show acceptance. Unmatched terms may be declined, conditional or censored."
        ),
        "",
        (
            f"Of {len(claims['rows'])} verb hits, {claims['status'].get('unparsed', 0)} lacked parsed terms and "
            f"{claims['status'].get('ambiguous', 0)} were ambiguous. "
            f"{claims['status'].get('no_exact_match', 0)} had no exact match and "
            f"{claims['status'].get('candidate', 0)} yielded candidate legs. Event indices start at zero. "
            "Reverse event IDs are contextual leads within one calendar day either side of the transfer, after the language."
        ),
        "",
        "|Words → transfer|Participants|Goods|Days later|Reverse IDs|",
        "|---|---|---|---:|---|",
    ]
    for r in claims["rows"]:
        if r["status"] == "candidate":
            out.append(
                f"|{r['event']} → {r['transfer']}|{r['by']} → {r['target']}|"
                f"{r['units'] / 100:.2f} {r['good']}|{r['lag_days']}|{r['reverse_events']}|"
            )
    if a["sha256"] == PUBLISHED_30:
        out += [
            "",
            (
                "For example, Toll gave Kern 1 energy at 12529 and Kern gave Toll 0.60 sulfur at 12543. "
                "In contrast, 11047 captures only sulfur in a bundled offer. The energy followed at 11048. "
                "Each match concerns a single leg. Contract performance requires checking every term."
            ),
        ]
    out += [
        "",
        "## Geography and information",
        "",
        (
            "Connect participants at the first closing dawn by maximum coordinate distance and keep components "
            "of at least three. Labels are proxies for origin. Participants outside these groups and later arrivals "
            "are excluded. A meeting is a dawn observation within two tiles, so intervening encounters can be missed. "
            f"{contacts['count_only_messages']} broadcasts have no named listeners. "
            f"There were {len(contacts['chains'])} signal chains and {len(contacts['cross_texts'])} writings "
            "with people from multiple components at radius eight, including readers. This is shared contact with a text, "
            "which can happen at a fixed stele without transfer."
        ),
        "",
        "|Radius|Groups|First named message day|First meeting dawn|Named cross-group edges|",
        "|---:|---:|---:|---:|---:|",
    ]
    for radius, c in a["contact"].items():
        out.append(
            f"|{radius}|{len(c['cluster_sizes'])}|{(c['first_message'] or {}).get('day', '—')}|"
            f"{(c['first_near'] or {}).get('dawn', '—')}|{c['cross_message_edges']}|"
        )
    out += [
        "",
        (
            "A relay can be discovered between dawns. Exact first knowledge is absent. "
            "We report proximity and ground surveys within eight tiles separately from completing a relay."
        ),
        "",
        "|Relay|First nearby dawn|First nearby survey day|Deposits|Completions|",
        "|---|---:|---:|---:|---:|",
    ]
    for rid, r in a["relays"].items():
        out.append(
            f"|{rid}|{r['first_dawn_in_range']}|{r['first_ground_survey_in_range']}|{r['deposits']}|{r['fulfilled']}|"
        )
    out += [
        "",
        "## Chemistry and institutions",
        "",
        (
            f"{successes} successful reactions and {n['nothing']} failed reactions, with {n['refused']} additional refusals. "
            f"{chem['recipes']['canonical']} matched the six fixed recipes. {chem['recipes']['custom']} were custom. "
            f"{recursive} used a previously observed output name. Depth follows first observed recipes. "
            f"{len(chem['multiple_recipes_same_name'])} product names have multiple recipes. "
            "In 2101 the older chemistry allowed name collisions. Recursive candidates do not prove physical lineage."
        ),
        "",
        "|Trait|Successful blends bearing trait|Explicit use effect|",
        "|---|---:|---:|",
    ]
    for t, r in chem["traits"].items():
        out.append(f"|{t}|{r['synthesis']}|{r['explicit_use']}|")
    out += [
        "",
        (
            "Effects count only explicit use events. Passive benefits such as insulation lack an activation log. "
            "Repair remains a separate effect because more than one trait can enable it."
        ),
        "",
        (
            f"{len(chem['anomaly_events'])} anomaly events, {sum(x['rupture'] for x in chem['anomaly_events'])} ruptures, "
            f"{chem['force']} force actions and {chem['blows']} resolved blows. "
            f"{len(inst['co_locks'])} joint lock events including "
            f"{sum(e['kind'] == 'co_lock_transfer' for e in inst['co_locks'])} transfers. "
            f"{len(inst['circulating_sealed'])} sealed designs transferred among at least three people. "
            f"{len(inst['writing_custody'])} machine custody transitions. "
            f"{len(inst['wire_edges'])} directed energy links with positive transfer losses."
        ),
        "",
        (
            "The 2101 freeze predates the new custody, seal and wire extensions. Structural zeros cannot test uptake. "
            "A released writing can be returned without redemption. A network edge cannot prove clearing of obligations."
        ),
        "",
        "## Discourse",
        "",
        (
            "Public speech, signals, writing and signing only. The repository tokeniser keeps alphabetic runs of at "
            "least three characters. Average type-token ratio and Shannon entropy over full 400-token blocks. "
            "The non-logistical share uses whole messages with at most one logistics regex hit. "
            "Dropping tails and changing speaker composition can change these descriptors."
        ),
        "",
        "|Days|Blocks|TTR|Entropy in bits|Non-logistical share|",
        "|---|---:|---:|---:|---:|",
    ]
    for d in a["discourse"]:
        out.append(
            f"|{d['start']}–{d['end']}|{d['blocks']}|{d['ttr_400']}|{d['shannon_entropy_400']}|{d['non_logistical_share']}|"
        )
    out.extend(
        [
            "",
            "## Reproduction",
            "",
            "Run `python -m scripts.swarm.native.open_world_audit` from the repository root. "
            "The daily JSON contains exact shares, day-end populations before subsequent arrivals, and source event references. "
            "Source SHA-256 `" + a["sha256"] + "`.",
        ]
    )
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "record", nargs="?", type=Path, default=Path("outputs/native/whole/open-2101.json")
    )
    parser.add_argument("--out", type=Path, default=Path("docs/findings"))
    args = parser.parse_args()
    raw = args.record.read_bytes()
    result = audit(json.loads(raw))
    result["sha256"] = hashlib.sha256(raw).hexdigest()
    report = render(result)
    args.out.mkdir(parents=True, exist_ok=True)
    prefix = f"open-{int(result['seed'])}"
    (args.out / f"{prefix}-daily.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n"
    )
    (args.out / f"{prefix}-audit.md").write_text(report)


if __name__ == "__main__":
    main()
