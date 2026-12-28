"""A history of the valley from the side, to be watched like a recorded game (docs/plans/valley.md). Costs nothing.

What the agents answered is played again through the game. If a single entry in the books comes out differently, nothing is written.
The page shows the ground below, the twelve households on it, and above them one storey for each layer of paper: promises, then
promises that rest on promises, and so on.

    python -m scripts.swarm.valley.view --stage look_2   # writes .agentworld/runs/valley/view/: index.html and a file per history

Histories of the first look come out as they were only with the code of commit 5385e7b. Those of the worlds that go on need commit 5f9dece, and those of the stage gap need 0ba376a. What was built from them stays in the folder.
"""

import argparse
import gzip
import json
import shutil
from collections import defaultdict
from pathlib import Path

from scripts.swarm.valley import first, live, page, reading

HERE = Path(__file__).parent
STOREYS = 4


def rebuild(x):
    """The same history once more, from what was answered in it, with where in the books and the log each turn began and ended."""
    said = {(t["day"], t["look"], t["who"]): t for t in x["turns"]}
    marks, carry = [], page.carry

    def ask(payload):
        *_, day, look, who = payload["seed"].split()
        t = said[int(day), int(look), who]
        content = t["raw"] if t["acts"] is None else json.dumps({"think": t["think"], "acts": t["acts"]})
        return {"content": content, "raw": t["raw"], "tokens": t["tokens"], "prompt_tokens": t["read"], "finish": t["finish"]}

    def noted(g, who, *more):
        at = len(g.log), len(g.books)
        out = carry(g, who, *more)
        marks.append((g.day, who, at, (len(g.log), len(g.books))))
        return out

    page.carry = noted
    try:
        t = live.Table(ask, x["valley"], x["version"])
        t.play(x["went"]["days"])
    finally:
        page.carry = carry
    if json.loads(json.dumps(t.g.books)) != json.loads(json.dumps(x["books"])):
        raise SystemExit(f"{x['model']} {x['version']} {x['valley']} does not come out as it was")
    return t, marks


def on(d, day):
    """Whether something in a deal is still to come."""
    return any(a.first > 0 and (a.last is None or a.last >= day) for a in d.lines)


def kind(d):
    """A name for a deal, for those who watch. Agents never see it."""
    later = [a for a in d.lines if reading.later(d, a)]
    if any(a.kind in ("gets", "say") for a in d.lines):
        return "paper on paper"
    if any(a.kind == "work" for a in d.lines):
        return "work" if any(a.kind == "work" and a.times() != 1 for a in d.lines) else "a day's work"
    if any(a.kind == "ground" or a.kind == "thing" and a.until for a in d.lines):
        return "ground or thing"
    if not later:
        return "swap"
    if any(a.cond or a.asks for a in later):
        return "if or when asked"
    return "loan" if any(a.first == 0 for a in d.lines) else "promise"


def moves(rows):
    """Who gave whom what, as one row for each pair, deal and stuff."""
    out = defaultdict(float)
    for _, what, a, b, x, why, _ in rows:
        if a[0] != "*" and b[0] != "*" and why.startswith("deal "):
            out[a, b, what, int(why.split()[1])] += x
    return [[a, b, w, round(x, 2), n] for (a, b, w, n), x in out.items() if x > 0.005]


def state(g):
    """How everybody stands at the end of a day."""
    homes = defaultdict(list)
    for t in g.things.values():
        homes[t.owner].append([t.shape, t.stuff, round(t.size, 1), t.n in g.homes])
    return {
        "have": {n: {k: round(v, 1) for k in ("grain", "coin", *g.stuffs) if (v := g.stock(n, k)) > 0.05} for n in (*g.seats, *g.purses)},
        "things": dict(homes),
        "runs": {n: [x.owner, x.run] for n, x in g.grounds.items()},
        "on": [n for n, d in g.deals.items() if on(d, g.day)],
    }


def history(x):
    t, marks = rebuild(x)
    g, turns, states = t.g, defaultdict(list), {}
    w = type(g)(*g.began)  # one pass over all acts, with a look at everybody after each night
    for name, a, k, (offer, deal) in g.acts:
        w.next_offer, w.next_deal = offer, deal
        getattr(w, name)(*a, **k)
        if name == "night":
            states[w.day - 1] = state(w)
    assert w.books == g.books
    at = iter(marks)
    for s in t.turns:
        ev, mv = [], []
        if s["acts"] is not None:
            day, who, (a, b), (c, d) = next(at)
            assert (day, who) == (s["day"], s["who"])
            ev, mv = g.log[a:c], moves(g.books[b:d])
        turns[s["day"]].append({"who": s["who"], "look": s["look"], "think": s["think"] or "", "came": s["came"], "ev": [slim(e) for e in ev], "mv": mv, "tokens": s["tokens"]})
    ends = {day: max((d for m, _, _, (_, d) in marks if m == day), default=0) for day in turns}
    logs = {day: max((c for m, _, _, (c, _) in marks if m == day), default=0) for day in turns}
    days = []
    for r in g.days:
        day = r["day"]
        books = [b for i, b in enumerate(g.books) if b[0] == day and i >= ends.get(day, 0)]
        log = [e for i, e in enumerate(g.log) if e["day"] == day and i >= logs.get(day, 0)]
        f = reading.firms(g, day, day)
        work = [[e["who"], e["whose"], e["job"], e["what"], round(e["units"], 1)] for e in log if e["kind"] == "work"]
        flow = defaultdict(float)
        for b in g.books:
            if b[0] == day:
                flow["brought"] += b[4] if b[2] == "*ground" else 0
                flow["took"] += b[4] if b[3] in ("*effort", "*fuel", "*road") else 0
                flow["talk"] += b[4] if b[3] == "*talk" else 0
        days.append({
            "day": day, "turns": turns.get(day, []), "work": work, "mv": moves(books), "ev": [slim(e) for e in log if e["kind"] in ("broken", "made", "added", "blend", "ended", "deal")],
            "eaten": {n: round(v, 1) for n, v in r["eaten"].items()}, "needs": r["needs"], "comfort": {n: round(v, 2) for n, v in r["comfort"].items()},
            "sum": {"brought": round(flow["brought"] - flow["took"], 1), "talk": round(flow["talk"], 2), "for others": f["days"], "in a firm": int(f["in a firm"])}, **states[day],
        })  # fmt: skip
    deals = {}
    for n, d in g.deals.items():
        rests = sorted({a.n for a in d.lines if a.kind == "gets"} | {c[0] for a in d.lines for name, c in a.calls if name == "got"})
        texts = next((e["lines"] for e in g.log if e["kind"] == "deal" and e["n"] == n), [])
        deals[n] = {"by": d.by, "who": list(d.parties), "born": d.born, "lines": texts, "kind": kind(d), "up": min(STOREYS, reading.height(g, n)), "on": rests}
    out = {k: x[k] for k in ("model", "version", "valley", "went", "report")}
    return out | {"first": first.BEFORE + 1, "word": g.word, "seats": list(g.seats), "likes": {n: list(g.seats[n].likes) for n in g.seats if hasattr(g.seats[n], "likes")}, "deals": deals, "days": days, "notes": {n: g.seats[n].notes for n in g.seats}}


def slim(e):
    """What the page needs of an entry in the log."""
    return {k: v for k, v in e.items() if k in ("kind", "by", "to", "who", "whose", "text", "lines", "n", "task", "name", "shape", "stuff", "size", "of", "out", "heat", "deal", "line", "much", "signed", "parties", "board", "say", "units", "owed", "what") and v not in ("", None, [], ()) and not (k == "shape" and e["kind"] in ("offer", "deal"))}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage", default="look")
    parser.add_argument("--out", type=Path, default=live.OUT / "view")
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for m, v, n in live.histories(a.stage):
        for f in (live.OUT / a.stage / "histories" / f"{m} {v} {n}.json", live.PUBLISHED / a.stage / f"{m}_{v.replace(' ', '_')}_{n}.json.gz"):
            if f.exists():
                x = history(json.loads(gzip.decompress(f.read_bytes()) if f.suffix == ".gz" else f.read_text()))
                name = f"{m}-{v.replace(' ', '-')}-{n}{'' if a.stage == 'look' else '-' + a.stage}.json"
                (a.out / name).write_text(json.dumps(x, separators=(",", ":"), ensure_ascii=False))
                print(f"{name}: {x['went']['days']} days, {(a.out / name).stat().st_size // 1000} KB")
                break
    (a.out / "histories.json").write_text(json.dumps(sorted(f.name for f in a.out.glob("*-*.json"))))
    shutil.copy(HERE / "view_page.html", a.out / "index.html")


if __name__ == "__main__":
    main()
