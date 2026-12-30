"""One-sided local decisions for matched cash and turn offers. No simulation."""
from dataclasses import dataclass
from typing import Literal

if __package__:
    from .ground_crew import Seat, contribute, invite, valid_seat
    from .ground_exchange import Action, Local
    from .ground_forecast import Reading, forecast
    from .ground_value import Estimate, outside, rate
    from .ground_work import Job, accept, acceptable, post
else:
    from ground_crew import Seat, contribute, invite, valid_seat
    from ground_exchange import Action, Local
    from ground_forecast import Reading, forecast
    from ground_value import Estimate, outside, rate
    from ground_work import Job, accept, acceptable, post


@dataclass(frozen=True)
class Candidate:
    machine: int
    good: str
    lot: int
    builder: str


@dataclass(frozen=True)
class Belief:
    reading: Reading | None
    visit: int
    upkeep: int
    available: int
    unavailable: int
    cycles: int = 2
    strict: bool = True

    def estimate(self, day: int, c: Candidate) -> Estimate | None:
        return forecast(self.reading, day=day, machine=c.machine, lot=c.lot,
                        visit=self.visit, upkeep=self.upkeep, available=self.available,
                        unavailable=self.unavailable, cycles=self.cycles, strict=self.strict)


def propose(p: Local, c: Candidate, belief: Belief, solids: frozenset[str],
            arm: Literal["cash", "turn"], reserved: frozenset[int],
            gap: int) -> tuple[Job | Seat, Action] | None:
    """An offer to one named neighbour. Never inspect that neighbour's valuation."""
    if arm not in {"cash", "turn"} or not reserved <= frozenset(range(1, 8)):
        raise ValueError("invalid construction arm or slots")
    if arm == "cash" and reserved:
        raise ValueError("cash purchaser retains every slot")
    if c.builder not in p.near or gap < c.lot:
        return None
    estimate = belief.estimate(p.day, c)
    if estimate is None:
        return None
    if arm == "cash":
        worth = estimate.principal(8, False)
        # One turn converted at the coordinator's own forecast. Do not bid
        # against a supplier's unobserved reservation price.
        terms = Job(p.name, c.builder, p.day, c.machine, c.good, c.lot, estimate.builder())
        act = post(p, terms, solids, gap, worth)
    else:
        slot = next((i for i in range(1, 8) if i not in reserved), None)
        if slot is None:
            return None
        worth = estimate.principal(8 - len(reserved), True)
        terms = Seat(p.name, c.builder, p.day, c.machine, c.good, c.lot, slot)
        act = invite(p, terms, solids, gap, worth, reserved)
    return (terms, act) if act else None


def respond(p: Local, sender: str, message: str, belief: Belief, solids: frozenset[str],
            visible: frozenset[int], work: int, raw_yield: int, energy_yield: int,
            travel: int, successes: int, failures: int) -> tuple[Job | Seat, Action] | None:
    """Parse only a message actually received. No shared proposal object."""
    if sender not in p.near or len(message) > 400:
        return None
    fields = message.split()
    try:
        if len(fields) == 10 and fields[0] == "offer":
            j = Job(sender, p.name, int(fields[1]), int(fields[3]), fields[5], int(fields[7]), int(fields[9]))
            if not acceptable(j, solids) or message != j.message("offer", j.lot):
                return None
            terms = j
        elif len(fields) == 10 and fields[0] == "invite":
            s = Seat(sender, p.name, int(fields[1]), int(fields[3]), fields[4], int(fields[5]), int(fields[7]))
            if not valid_seat(s, solids) or message != s.message("invite"):
                return None
            terms = s
        else:
            return None
    except ValueError:
        return None
    if p.day != terms.day + 1:
        return None
    cost = outside(terms.lot, raw_yield, energy_yield, travel)
    if cost is None:
        return None
    trust = rate(successes, failures)
    if isinstance(terms, Job):
        act = accept(p, terms, work, solids, visible, cost, trust)
    else:
        c = Candidate(terms.machine, terms.good, terms.lot, p.name)
        estimate = belief.estimate(p.day, c)
        if estimate is None:
            return None
        act = contribute(p, terms, sender, message, work, solids, visible, cost, estimate.builder(), trust)
    return (terms, act) if act else None
