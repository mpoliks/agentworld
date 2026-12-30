"""Private estimates for comparing fitted work with a recurring withdrawal turn.

Units: hundredths of energy or matter. All inputs are observations or beliefs.
These functions do not query or step the world.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Estimate:
    # Each player supplies their own estimates of net daily production after
    # consumption and maintenance. Neither is an observation of future output.
    before: int
    after: int
    visit: int  # return trip plus work forgone per collection
    access: int  # probability of finding the planned lot available, in percent
    cycles: int = 2
    cap: int = 3000

    def __post_init__(self):
        if min(self.before, self.after, self.visit) < 0 or not 0 <= self.access <= 100:
            raise ValueError("invalid private estimate")
        if self.cycles < 1 or self.cap < 1:
            raise ValueError("invalid horizon or visit limit")

    def turn(self, daily: int) -> int:
        """Expected usable value of one assigned day per cycle, over the horizon."""
        gross = min(self.cap, daily)
        return self.cycles * max(0, self.access * gross - 100 * self.visit) // 100

    def principal(self, retained: int, surrender: bool) -> int:
        """Increment after fitting, allowing for loss of one existing turn."""
        if not 1 <= retained <= 8 or surrender and retained < 2:
            raise ValueError("invalid number of retained turns")
        return (retained - int(surrender)) * self.turn(self.after) - retained * self.turn(self.before)

    def builder(self) -> int:
        """Conditional on the agreement being honoured. Apply trust only once outside."""
        return self.turn(self.after)


def outside(lot: int, raw_yield: int, energy_yield: int, travel: int) -> int | None:
    """Replace the matter, then price the fitting action at local forgone production."""
    if not 0 < lot <= 720 or min(raw_yield, energy_yield, travel) < 0:
        raise ValueError("invalid lot, harvest or trip")
    if not raw_yield:
        return None
    digs = (lot + raw_yield - 1) // raw_yield
    alternative = max(0, energy_yield - 20)
    return digs * (20 + alternative) + alternative + travel


def rate(success: int, failure: int) -> int:
    """Private history of resolved commitments, one prior observation of each kind."""
    if min(success, failure) < 0:
        raise ValueError("negative count")
    return 100 * (success + 1) // (success + failure + 2)
