"""Offline labour provenance. Instrument only the pinned Python implementation."""

import copy
import inspect
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

from scripts.swarm.transition import nations as n

lines, start = inspect.getsourcelines(n.World.dawn)
[DELIVERY] = [
    i
    for i, line in enumerate(lines, start)
    if 'self.today["hours of the employed"] += came' in line
]


class Observed(n.World):
    def __init__(self, *args):
        self.events = []
        self.offered = {}
        self.offer_position = {}
        self.signature_position = {}
        self.signed = {}
        self.origins = {}
        super().__init__(*args)

    def move(self, c, a, b, units):
        result = super().move(c, a, b, units)
        if c.terms.what == "hours" and a == c.by and a != b:
            self.origins.setdefault(c.n, (a, b))
        return result

    def post(self, *args, **kw):
        key = super().post(*args, **kw)
        self.offered[key] = self.day
        self.offer_position[key] = len(self.events)
        return key

    def take(self, who, n, times=1):
        offer = self.offers.get(n)
        first = self.next_contract
        taken = super().take(who, n, times)
        for k in range(first, self.next_contract):
            c = self.contracts[k]
            if c.terms.what == "hours":
                [holder] = [x for x in c.held if x != c.by]
                self.signature_position[k] = self.offer_position.get(n)
                self.signed[k] = (c.by, holder, self.offered.get(n, 0), k in self.pays)
        for seller, buyer, b in [(offer.by, who, offer.give), (who, offer.by, offer.want)]:
            if b.hours > 0:
                self.events.append((self.day, (seller, buyer), None, b.hours * taken))
        return taken

    def dawn(self):
        def observe(frame, event, arg):
            if frame.f_code is not n.World.dawn.__code__:
                return None
            if event == "line" and frame.f_lineno == DELIVERY:
                v = frame.f_locals
                if v["came"] > 0:
                    c = v["c"]
                    self.events.append((self.day, (c.by, v["h"]), c.n, v["came"]))
            return observe

        old = sys.gettrace()
        try:
            sys.settrace(observe)
            super().dawn()
        finally:
            sys.settrace(old)


def category(born, signature, pair, prior, spot, day):
    if born < 41:
        return "inherited"
    if signature is None:
        return "unknown"
    if signature[:2] != pair:
        return "changed_party"
    if signature[2] < 41 or not signature[3]:
        return "unverified"
    if not prior:
        return "spot_conversion" if spot else "new_pair"
    if any(end >= day for _, end in prior):
        return "overlap"
    if (day - 1, day - 1) in prior:
        return "continuation"
    return "return"


def follow(days):
    first = min(days)
    if first > 91:
        return "censored"
    return "sustained" if len({d for d in days if d < first + 10}) >= 5 else "brief"


def measure(w):
    history = defaultdict(dict)
    seen = set()
    tags = {}
    adoption = defaultdict(set)
    sums = [Counter(), Counter()]
    pairs = [defaultdict(set), defaultdict(set)]
    totals = Counter()
    changed = Counter()
    continuations = set()
    prior_pairs = set()
    earliest = {}
    first_offer = {}
    for i, (d, pair, k, q) in enumerate(w.events):
        if d > 100:
            continue
        if k is None:
            tag = "spot"
            seen.add(pair)
            earliest.setdefault(pair, (d, i))
        else:
            c = w.contracts[k]
            totals[d] += q
            if d < 41:
                prior_pairs.add(pair)
            elif w.origins.get(k) != pair:
                changed[int(d > 80)] += q
            if (pair, k) not in tags:
                prev = [(last, end) for last, end, first in history[pair].values() if first < d]
                tags[pair, k] = category(c.born, w.signed.get(k), pair, prev, pair in seen, d)
            tag = tags[pair, k]
            if tag == "continuation":
                continuations.add(pair)
            history[pair][k] = (d, c.terms.last, history[pair].get(k, (0, 0, d))[2])
            if tag in ("new_pair", "spot_conversion"):
                adoption[pair].add(d)
                first_offer[pair] = min(w.signature_position[k], first_offer.get(pair, i))
        if d >= 41:
            j = int(d > 80)
            sums[j][tag] += q
            pairs[j][tag].add(pair)
    for row in w.days:
        assert round(totals[row["day"]], 4) == row.get("hours of the employed", 0), (
            row["day"],
            totals[row["day"]],
            row.get("hours of the employed"),
            len(w.events),
        )
    out = {}
    for j, key in enumerate(["41-80", "81-100"]):
        z = sums[j]
        total = sum(z.values())
        out[key] = {
            "hours": {a: round(b, 5) for a, b in z.items()},
            "pairs": {a: len(b) for a, b in pairs[j].items()},
            "term_share": round(1 - z["spot"] / total, 6) if total else None,
            "changed_origin_hours_subset": round(changed[j], 5),
            "engine_spot": round(
                sum(
                    r.get("hours by the day", 0)
                    for r in w.days
                    if 41 <= r["day"] <= 100 and int(r["day"] > 80) == j
                ),
                5,
            ),
        }
    out["continued_pairs"] = len(continuations)
    out["continued_preexisting_pairs"] = len(continuations & prior_pairs)
    out["prior_spot_before_offer"] = sum(
        p in earliest and earliest[p][1] < first_offer[p] for p in adoption
    )
    out["prior_spot_before_takeover"] = sum(p in earliest and earliest[p][0] < 41 for p in adoption)
    out["starts"] = len(adoption)
    out["ten_days"] = dict(Counter(follow(x) for x in adoption.values()))
    out["welfare"] = round(w.welfare(41)["welfare"], 6)
    return out


def play(w, arm):
    w.costs = n.COSTS["own"]
    w.take_over()
    w.open_ground()
    players = n.seat(w, replace(n.STYLES.get(arm, n.DIRECT), moves=2.0, thinks=1.0, lobby=False))
    governors = [n.Governor(w, x, "steady") for x in w.place]
    for _ in range(60):
        n.day(w, players, turns=0 if arm == "silent" else 2, governors=governors)
    return w


def run(seed):
    w = Observed(seed, n.SLOPE, n.EIGHT)
    people = n.seat(w, n.PEOPLE)
    gov = [n.Governor(w, x) for x in w.place]
    for _ in range(40):
        n.day(w, people, governors=gov)
    w.first_kinds = set(w.common)
    ref = n.inherited(seed)
    assert w.days == ref.days and w.log == ref.log
    result = {}
    for arm in ("silent", "kept", "spot"):
        x = play(copy.deepcopy(w), arm)
        y = play(copy.deepcopy(ref), arm)
        assert x.days == y.days and x.log == y.log
        result[arm] = measure(x)
    return result


if __name__ == "__main__":
    seeds = range(981301, 981304)
    with ProcessPoolExecutor(2) as pool:
        print(
            json.dumps(
                dict(zip(seeds, pool.map(run, seeds), strict=True)), indent=2, sort_keys=True
            )
        )
