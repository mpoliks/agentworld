"""Double-entry ledger.

Every flow in an environment is a posting from one account to another, tagged
with the economic function it performs (production, exchange, consumption,
fee, ...) and the abstraction layer it happens at (0 = last mile). Accounts
whose owner starts with ``world:`` are the experimenter's sources and sinks:
they may go negative, so the sum of every asset over all accounts is always
zero. Agent accounts may not go negative.

Postings are grouped into transactions that apply atomically: if any leg would
overdraw an agent, nothing is posted.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass

WORLD = "world:"
_EPS = 1e-9


class InsufficientFunds(Exception):
    """A leg would take an agent account below zero."""


@dataclass(frozen=True)
class Leg:
    src: str
    dst: str
    asset: str
    qty: float
    function: str
    layer: int = 0


@dataclass(frozen=True)
class Posting:
    tx: int
    period: int
    round: int
    src: str
    dst: str
    asset: str
    qty: float
    function: str
    layer: int
    memo: str


def is_world(owner: str) -> bool:
    return owner.startswith(WORLD)


class Ledger:
    def __init__(self) -> None:
        self._bal: dict[tuple[str, str], float] = defaultdict(float)
        self.postings: list[Posting] = []
        self._next_tx = 0
        self.period = 0
        self.round = 0

    def balance(self, owner: str, asset: str) -> float:
        return self._bal[(owner, asset)]

    def total(self, asset: str) -> float:
        """Sum of an asset over every account. Always zero by construction."""
        return sum(v for (_, a), v in self._bal.items() if a == asset)

    def transact(self, legs: list[Leg], memo: str = "") -> int:
        trial: dict[tuple[str, str], float] = {}
        for leg in legs:
            if leg.qty <= 0:
                raise ValueError(f"non-positive quantity in {leg}")
            if leg.src == leg.dst:
                raise ValueError(f"self-transfer in {leg}")
            key = (leg.src, leg.asset)
            trial[key] = trial.get(key, self._bal[key]) - leg.qty
            dkey = (leg.dst, leg.asset)
            trial[dkey] = trial.get(dkey, self._bal[dkey]) + leg.qty
            if not is_world(leg.src) and trial[key] < -_EPS:
                raise InsufficientFunds(f"{leg.src} lacks {leg.qty} {leg.asset} ({memo})")
        tx = self._next_tx
        self._next_tx += 1
        for k, v in trial.items():
            self._bal[k] = v
        for leg in legs:
            self.postings.append(
                Posting(tx, self.period, self.round, leg.src, leg.dst, leg.asset,
                        float(leg.qty), leg.function, leg.layer, memo)
            )
        return tx

    def endow(self, owner: str, asset: str, qty: float, memo: str = "endowment") -> int:
        return self.transact([Leg(WORLD + "endowment", owner, asset, qty, "endowment")], memo)

    def records(self) -> list[dict]:
        return [asdict(p) for p in self.postings]
