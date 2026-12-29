"""Private offline aid. One approved, inert native log event per line on stdin."""
import json
import re
import sys
from collections import Counter

CUE = re.compile(r"loan|lent|lend|borrow|owe|debt|credit|repay|pay.?back|return|promise|advance|due|interest|surplus|installment|settle|refund|iou", re.I)
SEIZURE = re.compile(r"took ([0-9]+)\.([0-9]{2}) (.+)")


def require(ok):
    if not ok:
        raise ValueError("invalid event")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def index(r, i):
    kind, day = r["kind"], r["day"]
    require(type(day) is int and day >= 0 and isinstance(kind, str) and kind)
    out = dict(event=i, day=day, kind=kind)
    # Pointers only. Never copy text, thoughts, costs or program source.
    out["fields"] = [k for k in ("text", "about", "said") if r.get(k)]
    require(all(isinstance(r[k], str) for k in out["fields"]))
    out["cue"] = any(CUE.search(r[k]) for k in out["fields"])
    if kind in ("give", "take"):
        a, b = (r["by"], r["to"]) if kind == "give" else (r["of"], r["by"])
        asset, n = r["what"], r["units"]
    elif kind == "blow" and r["aim"] == "take" and r["did"] != "nothing":
        match = SEIZURE.fullmatch(r["did"])
        require(match)
        whole, frac, asset = match.groups()
        a, b, n = r["on"], r["by"], int(whole) * 100 + int(frac)
    else:
        return out
    require(all(isinstance(v, str) and v for v in (a, b, asset)))
    require(type(n) is int and n >= 0)
    if n:
        out["movement"] = dict(source=a, recipient=b, asset=asset, hundredths=n)
    return out


def rows(lines):
    last, counts = -1, Counter()
    for i, line in enumerate(lines):
        try:
            row = index(json.loads(line, object_pairs_hook=unique), i)
            require(row["day"] >= last)
        except (ValueError, KeyError, TypeError, RecursionError):
            raise ValueError(f"invalid input at event {i}, discard index") from None
        last = row["day"]
        counts[row["kind"]] += 1
        yield row
    require(counts)
    yield dict(indexed=sum(counts.values()), last_day=last, kinds=dict(counts))


if __name__ == "__main__":
    for item in rows(sys.stdin):
        print(json.dumps(item, allow_nan=False))
