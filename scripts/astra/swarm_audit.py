"""Offline diagnostic. Never calls a model or loads external pickle files."""

import hashlib
import json
import pickle
import sys
from collections import Counter
from itertools import permutations
from pathlib import Path

from scripts.swarm.native import hive_run as hr
from scripts.swarm.native import suite
from scripts.swarm.native.hive import RAW, Hive, dist
from scripts.swarm.native.world import HEAR


def canonical(x):
    return json.dumps(x, sort_keys=True)


def nearby(w):
    pts = {(tuple(p.at), p.swarm.name) for p in w.awake()}
    return any(s != t and dist(a, b) <= HEAR for a, s in pts for b, t in pts)


def candidates(w, actions, yesterday):
    # For each ordered swarm pair keep one closest pair with buyer acting first.
    pairs = {}
    for i, (name, _, _) in enumerate(actions):
        p = w.people[name]
        for seller, _, _ in actions[i + 1 :]:
            q = w.people[seller]
            if seller not in yesterday or q.swarm is p.swarm:
                continue
            d = dist(q.at, p.at)
            key = (q.swarm.name, p.swarm.name)
            if d <= HEAR and (key not in pairs or d < pairs[key][0]):
                pairs[key] = (d, seller, name)
    for (s, b), (d, seller, buyer) in pairs.items():
        a, z = w.swarms[s].has, w.swarms[b].has
        for g, r in permutations(RAW, 2):
            # Crossed stocks; each exports the relatively abundant good.
            n = min(500, a[g] - z[g], z[r] - a[r], a[g], z[r])
            if n >= 100:
                yield (n, -d, seller, buyer, g, r)


def fork(blob, actions, trade=None, free=False, flat=False, expand=False):
    w = pickle.loads(blob)  # only our current in-memory clone
    if trade:
        n, _, seller, buyer, g, r = trade
        w.day -= 1
        w.do_offers(
            w.people[seller],
            {
                "to": "anyone",
                "give": [{"what": g, "units": n / 100}],
                "want": [{"what": r, "units": n / 100}],
                "times": 1,
                "note": "",
            },
        )
        w.day += 1
        assert 1 in w.open_to(w.people[buyer])
        if free:
            w.freight = lambda a, b: 0
    for name, x, t in actions:
        if trade and name == buyer:
            x = dict(x, answers=[1])
        Hive.act(w, name, x, 1.0 if flat else t)
    if expand:
        for i, names in w.work.items():
            w.sites[i].slots = max(w.sites[i].slots, len(names))
    Hive.end_day(w)
    return w


def stress(w):
    # One extra day of zero production at one normal thinking turn, through morning d+2.
    for p in list(w.awake()):
        Hive.act(w, p.name, {}, 1.0)
    Hive.end_day(w)
    return awake(w)


def count_effect(c, tag, x, base, a, b):
    da, db = x[a] - base[a], x[b] - base[b]
    c[tag + "_both"] += int(min(da, db) > 0)
    c[tag + "_pareto"] += int(min(da, db) >= 0 and max(da, db) > 0)
    c[tag + "_harm"] += int(min(da, db) < 0)
    c[tag + "_delta"] += da + db
    c[tag + "_changed"] += int(bool(da or db))


def awake(w):
    return Counter(p.swarm.name for p in w.awake())


class Replay(Hive):
    def act(self, name, said, turns=0):
        if not self.actions:
            old = self.log
            self.log = []
            self.blob = pickle.dumps(self)
            self.log = old
        self.actions.append((name, said, turns))
        super().act(name, said, turns)

    def end_day(self):
        blob = self.__dict__.pop("blob")
        actions, self.actions = self.actions, []
        w = pickle.loads(blob)
        c = self.stats
        c["morning_contact"] += nearby(w)
        c["work_requests"] += sum(bool(x.get("work")) for _, x, _ in actions)
        c["queued"] += sum(map(len, self.work.values()))
        if w.day <= 10:
            c["early_requests"] += sum(bool(x.get("work")) for _, x, _ in actions)
            c["early_queued"] += sum(map(len, self.work.values()))
        c["above90"] += int(len(w.awake()) > 90)
        for i, names in self.work.items():
            site = self.sites[i]
            available = [n for n in names if not self.people[n].gone]
            admitted = sum(not site.guard or n == site.keeper or n in site.allow for n in available)
            for k, v in (
                ("gone_at_work", len(names) - len(available)),
                ("excluded", len(available) - admitted),
                ("crowded", max(0, admitted - site.slots)),
            ):
                c[k] += v
                if w.day <= 10:
                    c["early_" + k] += v
        super().end_day()
        if self.day > 30:
            return
        base = awake(self)
        ref = fork(blob, actions)
        assert base == awake(ref) and all(
            s.has == ref.swarms[k].has for k, s in self.swarms.items()
        )
        if self.arm in ("many", "looks"):
            extra = fork(blob, actions, expand=True)
            c["extra_shifts"] += sum(e["kind"] == "shift" for e in extra.log) - sum(
                e["kind"] == "shift" for e in ref.log
            )
            c["extra_awake"] += len(extra.awake()) - len(self.awake())
        if self.arm in ("many", "silent"):
            alt = fork(blob, actions, flat=True)
            c["flat_delta"] += len(alt.awake()) - len(self.awake())
        if self.day > 2:
            best = max(candidates(w, actions, self.prev), default=None)
            c["eligible_days"] += 1
            if best:
                c["crossed"] += 1
                _n, neg, seller, buyer, _g, _r = best
                c["distance"] -= neg
                a, b = (w.people[m].swarm.name for m in (seller, buyer))
                future = stress(ref)
                for free, tag in [(False, "paid"), (True, "free"), (False, "small")]:
                    if tag == "small":
                        best = (100, *best[1:])
                    alt = fork(blob, actions, best, free)
                    if not any(e["kind"] == "trade" for e in alt.log):
                        continue
                    c[tag + "_executed"] += 1
                    count_effect(c, tag, awake(alt), base, a, b)
                    count_effect(c, tag + "_stress", stress(alt), future, a, b)
        self.prev = {
            name
            for name, _, _ in actions
            if w.people[name].swarm.name == self.people[name].swarm.name
        }


def run(folder, arm, seed):
    data = json.loads((folder / "game.json").read_text())
    w = Replay(seed)
    w.stats, w.arm, w.prev, w.actions = Counter(), arm, set(), []
    c = w.stats
    cache = {}
    for line in (folder / hr.MODEL / "replies.jsonl").read_text().splitlines():
        obj = json.loads(line)
        reply = obj["reply"]
        key = obj["request"]
        assert key not in cache
        cache[key] = reply
        x = json.loads(reply["content"])
        for row in x.get("orders", [x]):
            for k in ("offers", "answers", "give"):
                c["proposed_" + k] += int(bool(row.get(k)))
        for k in ("tokens", "prompt_tokens", "cost"):
            c[k] += reply[k] or 0
    c["calls"] = len(cache)
    builder = object.__new__(hr.cr.Talker)
    builder.name = hr.MODEL
    builder.host = hr.cr.er.CHEAP[hr.MODEL]

    def ask(payload):
        key = hashlib.sha256(
            canonical([builder.body(payload), payload["seed"]]).encode()
        ).hexdigest()
        return cache.pop(key)

    if arm in ("many", "one"):
        hr.play(w, ask, 30, arm == "one", workers=1)
    else:
        getattr(suite, arm)(w, ask, 30, lambda: None, 1)
    assert not cache and canonical(w.log) == canonical(data["log"])
    for e in w.log:
        k = e["kind"]
        c[k] += 1
        if k == "day":
            c["awake"] += sum(p[2] for p in e["people"].values())
            if e["day"] <= 10:
                c["early"] += sum(p[2] for p in e["people"].values())
        if k == "refused":
            c["refused_" + e["what"]] += 1
        if k == "shift":
            c[e["what"]] += e["got"] / 100
            if e["day"] <= 10:
                c["early_shift"] += 1
                c["early_" + e["what"]] += e["got"] / 100
        if k == "turn":
            c["thought"] += e["turns"]
    for prefix in ("", "early_"):
        assert c[prefix + "queued"] == sum(
            c[prefix + k] for k in ("shift", "gone_at_work", "crowded", "excluded")
        )
    return dict(c)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    out = {}
    for seed in range(2, 10):
        for arm in ("many", "one", "looks", "silent", "squads"):
            name = f"hive-{arm}-s{seed}"
            out[name] = run(root / name, arm, seed)
            print(name, out[name]["awake"], file=sys.stderr, flush=True)
    print(json.dumps(out, sort_keys=True, indent=2))
