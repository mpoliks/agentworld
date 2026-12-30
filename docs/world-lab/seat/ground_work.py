"""One local construction decision for a proprietor, contractor or crew.

No actor receives private world state. All quantities are integer hundredths.
Decisions, reports and actual material movements must be recorded separately.
"""
from dataclasses import dataclass

if __package__:
    from .ground_exchange import ENERGY, Action, Local, give
else:
    from ground_exchange import ENERGY, Action, Local, give


@dataclass(frozen=True)
class Job:
    principal: str
    builder: str
    day: int
    machine: int
    good: str
    lot: int
    fee: int  # at the quoted lot, includes material and fitting

    def message(self, verb: str, amount: int) -> str:
        return f"{verb} {self.day} program {self.machine} {amount} {self.good} lot {self.lot} fee {self.fee}"


def speech(text: str) -> int:
    return (5 * len(text) + 99) // 100


def acceptable(j: Job, solids: frozenset[str]) -> bool:
    return (j.day > 0 and j.machine > 0 and j.principal != j.builder and 0 < j.lot <= 720
            and j.good in solids and j.good not in {ENERGY, "salt"} and j.fee > 0
            and len(j.message("offer", j.lot)) <= 400)


def post(p: Local, j: Job, solids: frozenset[str], gap: int, worth: int) -> Action | None:
    """worth is the principal's energy valuation of the whole fitted lot."""
    if not acceptable(j, solids) or p.name != j.principal or j.builder not in p.near or j.day != p.day:
        return None
    text = j.message("offer", j.lot)
    expense = j.fee + speech(text)
    if gap < j.lot or expense > p.free.get(ENERGY, 0) or expense >= worth:
        return None
    return {"do": "say", "to": j.builder, "text": text}


def fit(p: Local, machine: int, good: str, amount: int, work: int,
        solids: frozenset[str], visible: frozenset[int]) -> Action | None:
    """Same fitting technology for all arms. Existing well in handover range."""
    if machine not in visible or good not in solids or good in {ENERGY, "salt"}:
        return None
    if work < 1 or p.free.get(ENERGY, 0) < 20 or not 0 < amount <= min(720, p.free.get(good, 0)):
        return None
    return {"do": "build", "to": f"program {machine}", "what": good, "units": amount / 100, "text": ""}


def accept(p: Local, j: Job, work: int, solids: frozenset[str], visible: frozenset[int],
           outside: int, reliability: int) -> Action | None:
    """Only for an offer heard from the principal. outside includes material and forgone work."""
    if not acceptable(j, solids) or p.name != j.builder or j.principal not in p.near or p.day != j.day + 1:
        return None
    if not 0 <= reliability <= 100 or outside < 0:
        return None
    expense = 20 + speech(j.message("fitted", j.lot))
    if reliability * j.fee <= 100 * (outside + expense) or p.free.get(ENERGY, 0) < expense:
        return None
    return fit(p, j.machine, j.good, j.lot, work, solids, visible)


def report(p: Local, j: Job, fitted: int) -> Action | None:
    """Builder's successful action result only. No observer-to-principal signal."""
    if p.name != j.builder or j.principal not in p.near or p.day != j.day + 2 or not 0 < fitted <= j.lot:
        return None
    text = j.message("fitted", fitted)
    if p.free.get(ENERGY, 0) < speech(text):
        return None
    return {"do": "say", "to": j.principal, "text": text}


def wage(p: Local, j: Job, sender: str, heard: str, claimed: int) -> Action | None:
    """Use only the principal's own outstanding quote and a matching message."""
    if p.name != j.principal or sender != j.builder or sender not in p.near or p.day != j.day + 3:
        return None
    if not 0 < claimed <= j.lot or heard != j.message("fitted", claimed):
        return None
    amount = j.fee * claimed // j.lot
    if not 0 < amount <= p.free.get(ENERGY, 0):
        return None
    return give(sender, ENERGY, amount, f"fit {j.day} program {j.machine}")
