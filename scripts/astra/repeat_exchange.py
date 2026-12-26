"""Matched employer menus for scripted term adoption. No inference."""

import copy
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

from scripts.astra import lineage as l
from scripts.swarm.transition import nations as n
from scripts.swarm.transition.world import Refused


class Menu(l.Observed):
    def __init__(self, *args):
        self.menus = {}
        super().__init__(*args)

    def options(self, who, times, actual=None):
        # Only kept style, with unrestricted local view. Free hours cover
        # the accepted quantity, held constant for every candidate.
        assert n.STYLES["kept"].strangers is None
        s = self.seats[who]
        rate = min(self.rate("hours", s.nation), s.memo.get("pay", 9.9))
        employers = {}
        for o in self.visible(who):
            if not (
                o.give.promise
                and o.want.promise
                and o.want.promise[1].what == "hours"
                and o.times >= times
            ):
                continue
            if any(k is not None and pair == (who, o.by) for _, pair, k, _ in self.events):
                continue
            hours = float(o.want.promise[1].pays)
            assert hours == 4 and o.want.promise[0] == 1
            wage = (
                float(o.give.promise[1].pays)
                / 5
                * self.change(o.give.promise[1].coin or self.all[o.by].nation, s.nation)
            )
            if wage / hours <= 0.85 * rate:
                continue
            # The actual transaction is executed immediately after enumeration.
            if o.n != actual:
                try:
                    taken = n.World.take(copy.deepcopy(self), who, o.n, times)
                    assert taken == times
                except Refused:
                    continue
            familiar = any(
                pair == (who, o.by) and k is None
                for _, pair, k, _ in self.events[: self.offer_position[o.n]]
            )
            assert o.by not in employers or employers[o.by] == familiar
            employers[o.by] = familiar
        return employers

    def take(self, who, key, times=1):
        o = self.offers.get(key)
        new = (
            self.day >= 41
            and o
            and o.want.promise
            and o.want.promise[1].what == "hours"
            and not any(pair == (who, o.by) and k is not None for _, pair, k, _ in self.events)
        )
        menu = self.options(who, times, key) if new else {}
        first = self.next_contract
        taken = super().take(who, key, times)
        if new:
            assert o.by in menu
            for k in range(first, self.next_contract):
                if k in self.signed:
                    self.menus[k] = (len(menu), sum(menu.values()), int(menu[o.by]))
        return taken


def counts(rows):
    return {
        "starts": len(rows),
        "prior": sum(r[2] for r in rows),
        "expected": sum(f / k for k, f, _ in rows),
        "single": sum(k == 1 for k, _, _ in rows),
        "mixed": sum(0 < f < k for k, f, _ in rows),
        "mixed_prior": sum(a for k, f, a in rows if 0 < f < k),
        "menus": sorted(rows),
    }


def extract(w):
    result = l.measure(w)
    first = {}
    for d, pair, k, _ in w.events:
        if k is not None and d <= 100 and k in w.signed and pair == w.signed[k][:2]:
            first.setdefault(pair, k)
    selected = [w.menus[k] for k in first.values() if k in w.menus]
    r = counts(selected)
    assert r["starts"] == result["starts"] and r["prior"] == result["prior_spot_before_offer"]
    return r


def job(seed):
    w = Menu(seed, n.SLOPE, n.EIGHT)
    people = n.seat(w, n.PEOPLE)
    gov = [n.Governor(w, x) for x in w.place]
    for _ in range(40):
        n.day(w, people, governors=gov)
    w.first_kinds = set(w.common)
    ref = n.inherited(seed)
    assert ref.days == w.days and ref.log == w.log
    out = {}
    original = n.COSTS["own"]
    try:
        for arm in ["own", "no_meet"] if seed >= 982101 else ["own"]:
            if arm == "no_meet":
                n.COSTS["own"] = replace(original, meet=0)
            x = l.play(copy.deepcopy(w), "kept")
            y = l.play(copy.deepcopy(ref), "kept")
            assert x.log == y.log and x.days == y.days
            out[arm] = extract(x)
    finally:
        n.COSTS["own"] = original
    return out


if __name__ == "__main__":
    seeds = {"old": range(981301, 981304), "fresh": range(982101, 982107)}[sys.argv[1]]
    with ProcessPoolExecutor(2) as pool:
        for s, r in zip(seeds, pool.map(job, seeds), strict=True):
            print(json.dumps({"seed": s, **r}, sort_keys=True), flush=True)
