"""Local construction for a voluntary rota. Decisions only, no world access."""
from dataclasses import dataclass

if __package__:
    from .ground_exchange import ENERGY, Action, Local
    from .ground_work import fit, speech
else:
    from ground_exchange import ENERGY, Action, Local
    from ground_work import fit, speech


@dataclass(frozen=True)
class Seat:
    """One locally remembered invitation. The coordinator keeps slot zero."""
    coordinator: str
    builder: str
    day: int
    machine: int
    good: str
    lot: int
    slot: int  # proposed day within a fixed eight-day cycle, 1..7

    def message(self, verb: str) -> str:
        return f"{verb} {self.day} program {self.machine} {self.good} {self.lot} slot {self.slot} of 8"


def valid_seat(s: Seat, solids: frozenset[str]) -> bool:
    return (s.coordinator != s.builder and s.machine > 0 and s.day > 0 and 1 <= s.slot <= 7
            and s.good in solids and s.good not in {ENERGY, "salt"} and 0 < s.lot <= 720
            and len(s.message("invite")) <= 400)


def invite(p: Local, s: Seat, solids: frozenset[str], gap: int, worth: int,
           reserved: frozenset[int]) -> Action | None:
    """worth is own expected incremental return after surrendering the slot."""
    if not valid_seat(s, solids) or p.name != s.coordinator or s.builder not in p.near:
        return None
    if p.day != s.day or s.slot in reserved or gap < s.lot:
        return None
    text = s.message("invite")
    if worth <= speech(text) or p.free.get(ENERGY, 0) < speech(text):
        return None
    return {"do": "say", "to": s.builder, "text": text}


def contribute(p: Local, s: Seat, sender: str, message: str, work: int,
               solids: frozenset[str], visible: frozenset[int], outside: int,
               expected: int, reliability: int) -> Action | None:
    """Decide on an invitation actually heard. expected is own conditional slot yield."""
    if not valid_seat(s, solids) or p.name != s.builder or p.day != s.day + 1:
        return None
    if sender != s.coordinator or sender not in p.near or message != s.message("invite"):
        return None
    if not 0 <= reliability <= 100 or outside < 0:
        return None
    expense = 20 + speech(s.message("joined"))
    if expected * reliability <= 100 * (outside + expense) or p.free.get(ENERGY, 0) < expense:
        return None
    return fit(p, s.machine, s.good, s.lot, work, solids, visible)


def confirm(p: Local, s: Seat, fitted: int) -> Action | None:
    """Only the builder's own result establishes that the agreed lot was fitted."""
    if p.name != s.builder or p.day != s.day + 2 or fitted != s.lot or s.coordinator not in p.near:
        return None
    text = s.message("joined")
    if p.free.get(ENERGY, 0) < speech(text):
        return None
    return {"do": "say", "to": s.coordinator, "text": text}


def collect(p: Local, machine: int, slots: frozenset[int], after: int, cap: int, buffer: int) -> Action | None:
    """Use a remembered turn, not an engine entitlement. No compensating catch-up."""
    if p.day <= after or (p.day - 1) % 8 not in slots or buffer < 0:
        return None
    target = f"program {machine}"
    amount = min(cap, dict(p.wells).get(target, 0) - buffer)
    if amount <= 0:
        return None
    return {"do": "take", "to": target, "what": ENERGY, "units": amount / 100}
