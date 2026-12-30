"""Decode only delivered, local Shared Ground speech. No engine imports."""
from collections.abc import Iterable
from dataclasses import replace

if __package__:
    from .ground_exchange import Local, Need, valid
else:
    from ground_exchange import Local, Need, valid


def decode(sender: str, receiver: str, day: int, text: str, goods: frozenset[str]) -> Need | None:
    """Sender must come from the engine's envelope, never a self-reported name."""
    offer = text.startswith("offer ")
    fields = text.removeprefix("offer ").split()
    if len(fields) not in (9, 11) or fields[4] != "for" or fields[7] != "due":
        return None
    mode, issued, good, amount, _, pay, price, _, due, *well = fields
    if good not in goods or pay not in goods or (mode == "rent") != bool(well):
        return None
    if well and (well[0] != "program" or not well[1].isascii() or not well[1].isdigit()):
        return None
    buyer, seller = (receiver, sender) if offer else (sender, receiver)
    try:
        q = Need(buyer, seller, int(issued), mode, good, int(amount), pay, int(price), int(due), " ".join(well))
    except ValueError:
        return None
    if q.day + (1 if offer else 2) != day or not valid(q) or ("offer " if offer else "") + q.text() != text:
        return None
    return q


def inbox(p: Local, heard: Iterable[tuple[str, str]], goods: frozenset[str],
          quoted: Iterable[Need]) -> tuple[Local, tuple[Need, ...]]:
    """One local decision. Supply today's private received messages and own open quotes only."""
    open_quotes = set(quoted)
    offers, requests = {}, {}
    for sender, text in heard:
        if sender not in p.near or len(text) > 400:
            continue
        q = decode(sender, p.name, p.day, text, goods)
        if q is None:
            continue
        if q.buyer == p.name:
            offers.setdefault(sender, q)
        elif q in open_quotes:
            requests.setdefault(sender, q)
    return replace(p, offers=tuple(offers.values())), tuple(requests.values())
