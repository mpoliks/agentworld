"""One private snapshot for a marginal construction decision. No engine state."""
from dataclasses import dataclass

if __package__:
    from .ground_value import Estimate, rate
else:
    from ground_value import Estimate, rate


@dataclass(frozen=True)
class Reading:
    day: int
    machine: int
    # Matched site and machine at the same visible coordinates.
    depth_tenths: int
    work_hundredths: int
    deep_percent: int
    below: int  # displayed deep stock in hundredths, not the surface stock
    salt: int  # visible installed salt, also in hundredths


def forecast(r: Reading | None, *, day: int, machine: int, lot: int,
             visit: int, upkeep: int, available: int, unavailable: int,
             cycles: int = 2, strict: bool = True) -> Estimate | None:
    """Stationary, single-purpose deep well. Unknown observations imply abstention."""
    if r is None or day != r.day or r.machine != machine:
        return None
    if not (0 < r.deep_percent <= 100 and 0 < r.work_hundredths <= 1000 and 0 < lot <= 720):
        return None
    if min(r.depth_tenths, r.below, r.salt, visit, upkeep) < 0 or cycles < 1:
        raise ValueError("invalid physical observation or planning assumption")
    # Reach is work per night. Use half a display unit on each side under
    # strict rounding. Units below are hundredths of one raw matter unit.
    required = (10 * r.depth_tenths + (5 if strict else 0)) * 24
    body = 24 * r.work_hundredths - (12 if strict else 0)
    nights = 8 * cycles

    def net(mass: int) -> int:
        mass = min(mass, 24000)
        if mass < required:
            return 0
        # Six energy per full slot before quality and salt. Spread visible
        # stocks across the horizon without assuming new deliveries or recharge.
        gross = min(600 * mass // 2400, r.below // nights)
        salted = min(gross, 20 * r.salt // nights)
        usable = (gross + 2 * salted) * r.deep_percent // 300
        draw = 20 * ((mass + 2399) // 2400)
        return max(0, usable - draw - upkeep)

    return Estimate(net(body), net(body + lot), visit, rate(available, unavailable), cycles)
