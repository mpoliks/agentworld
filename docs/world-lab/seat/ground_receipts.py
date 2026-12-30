"""One local order's observer at Shared 5415c26. Never append to the engine log.

Pass only the fresh event slice of one submitted act and signed stock changes
from immediately around that act. This is audit state, never player memory.
"""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

if __package__:
    from .ground_exchange import ENERGY, Need, delivery, valid
else:
    from ground_exchange import ENERGY, Need, delivery, valid


@dataclass(frozen=True)
class Receipt:
    phase: str
    delivered: bool = False
    paid: bool = False
    collected: int = 0


def observe(q: Need, previous: Receipt, day: int, events: Sequence[Mapping],
            delta: Mapping[tuple[str, str], int]) -> Receipt:
    """One outstanding order per pair per date. Reject ambiguity rather than infer delivery."""
    if not valid(q) or not events or any(e["day"] != day for e in events):
        raise ValueError("invalid terms, missing receipt or wrong date")
    stage = previous.phase
    if stage not in {"quote", "request", "collect", "deliver", "pay"}:
        raise ValueError("closed or unknown order")
    dates = {"quote": q.day, "request": q.day + 1, "collect": q.day + 2, "deliver": delivery(q)}
    if (stage != "pay" and day != dates[stage]) or (stage == "pay" and day < q.due):
        raise ValueError("expired order or early repayment")
    if len(events) == 1 and events[0]["kind"] == "refused":
        return previous
    if len(events) != 1:
        raise ValueError("isolate a single ordinary action")
    e = events[0]
    buyer, seller = q.buyer, q.seller
    if stage in {"quote", "request"}:
        quoting = stage == "quote"
        speaker, listener = (seller, buyer) if quoting else (buyer, seller)
        text = ("offer " if quoting else "") + q.text()
        if (e["kind"], e["by"], e["to"], e["text"]) != ("say", speaker, [listener], text):
            raise ValueError("unmatched speech")
        if delta.get((speaker, ENERGY)) != -((5 * len(text) + 99) // 100):
            raise ValueError("speech charge mismatch")
        if quoting:
            return Receipt("request")
        return Receipt("collect" if q.mode == "rent" else "deliver")

    if stage == "collect":
        if q.mode != "rent" or (e["kind"], e["by"], e["of"]) != ("take", seller, q.well):
            raise ValueError("wrong collection")
        source, target, good, amount = q.well, seller, ENERGY, q.amount
    else:
        paying = stage == "pay"
        source, target = (buyer, seller) if paying else (seller, buyer)
        good, amount = (q.pay, q.price) if paying else (q.good, q.amount)
        text = f"payment {q.day} {q.mode}" if paying else q.text()
        if (e["kind"], e["by"], e["to"], e["text"]) != ("give", source, target, text):
            raise ValueError("unmatched handover")
        if paying and (not previous.delivered or previous.paid or not q.price):
            raise ValueError("no open bill")
        if not paying and q.mode == "rent" and previous.collected != q.amount:
            raise ValueError("missing service withdrawal")
    if (e["what"], e["units"]) != (good, amount) or e.get("lost", 0):
        raise ValueError("wrong lot or nonlocal delivery")
    if delta.get((source, good)) != -amount or delta.get((target, good)) != amount:
        raise ValueError("stock change does not match local delivery")
    if stage == "collect":
        return Receipt("deliver", collected=amount)
    if stage == "pay":
        return Receipt("closed", delivered=True, paid=True, collected=previous.collected)
    return Receipt("pay" if q.price else "closed", delivered=True, collected=previous.collected)
