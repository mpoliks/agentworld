"""Round-synchronous continuous double auction.

Each round, every trader with units left gets one chance to act. Actions are
processed in a random arrival order, so "continuous" trading is the arrival
order within a round. Rules follow Gode & Sunder (1993):

- a buyer may bid and a seller may ask, one unit at a time;
- with the improvement rule, a new bid must beat the standing bid (a new ask
  must undercut the standing ask), otherwise it is rejected;
- a bid at or above the standing ask (or an ask at or below the standing bid)
  trades immediately at the standing order's price;
- with clear_on_trade, the book empties after every trade.

Each trade is booked in the ledger as production (seller pays its unit cost),
exchange (price for the good) and consumption (buyer redeems at its value),
so profits are cash and surplus is exact.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from agentworld_lab.ledger import WORLD, Ledger, Leg
from agentworld_lab.market.induced import MarketSpec


@dataclass(frozen=True)
class DAConfig:
    rounds_per_period: int = 30
    periods: int = 3
    improvement_rule: bool = True
    clear_on_trade: bool = True
    random_arrival: bool = True  # False: process actions in the order given


@dataclass(frozen=True)
class Action:
    kind: str  # "bid" | "ask" | "pass"
    price: int | None = None

    @staticmethod
    def pass_() -> Action:
        return Action("pass", None)


@dataclass
class OrderEvent:
    period: int
    round: int
    seq: int
    agent: str
    kind: str
    price: int | None
    status: str  # accepted | traded | rejected | pass
    detail: str = ""


@dataclass
class Trade:
    period: int
    round: int
    seq: int
    buyer: str
    seller: str
    price: int
    value: int
    cost: int
    tx: int

    @property
    def surplus(self) -> int:
        return self.value - self.cost


@dataclass
class _Standing:
    trader: str
    price: int


class DoubleAuction:
    def __init__(self, spec: MarketSpec, cfg: DAConfig, rng: np.random.Generator,
                 ledger: Ledger | None = None) -> None:
        self.spec = spec
        self.cfg = cfg
        self.rng = rng
        self.ledger = ledger or Ledger()
        self.traders = spec.by_id()
        self.period = 0
        self.round = 0
        self.events: list[OrderEvent] = []
        self.trades: list[Trade] = []
        self.book_history: list[dict] = []
        self._seq = 0
        self._last_result: dict[str, str] = {}
        endow = spec.price_max * max(len(t.units) for t in spec.traders) * cfg.periods
        for t in spec.traders:
            self.ledger.endow(t.id, "cash", endow)
        self._endowment = endow
        self._start_period()

    # ------------------------------------------------------------------ state
    def _start_period(self) -> None:
        self.bid: _Standing | None = None
        self.ask: _Standing | None = None
        self.used = {tid: 0 for tid in self.traders}
        self.round = 0
        self.ledger.period, self.ledger.round = self.period, self.round

    @property
    def done(self) -> bool:
        return self.period >= self.cfg.periods

    def remaining(self, tid: str) -> tuple[int, ...]:
        return self.traders[tid].units[self.used[tid]:]

    def active(self) -> list[str]:
        if self.done:
            return []
        return [tid for tid in self.traders if self.remaining(tid)]

    def profit(self, tid: str) -> float:
        return self.ledger.balance(tid, "cash") - self._endowment

    def observe(self, tid: str) -> dict:
        t = self.traders[tid]
        rem = list(self.remaining(tid))
        period_prices = [tr.price for tr in self.trades if tr.period == self.period]
        last_period = [tr.price for tr in self.trades if tr.period == self.period - 1]
        own = None
        if self.bid and self.bid.trader == tid:
            own = self.bid.price
        if self.ask and self.ask.trader == tid:
            own = self.ask.price
        return {
            "trader": tid,
            "role": t.role,
            "period": self.period + 1,
            "periods": self.cfg.periods,
            "round": self.round + 1,
            "rounds_per_period": self.cfg.rounds_per_period,
            "price_min": self.spec.price_min,
            "price_max": self.spec.price_max,
            "next_unit": rem[0] if rem else None,
            "remaining_units": rem,
            "units_traded_this_period": self.used[tid],
            "best_bid": self.bid.price if self.bid else None,
            "best_ask": self.ask.price if self.ask else None,
            "your_standing_order": own,
            "trade_prices_this_period": period_prices[-10:],
            "trade_prices_last_period": last_period[-10:],
            "trades_this_period": len(period_prices),
            "profit_so_far": self.profit(tid),
            "last_result": self._last_result.get(tid, "none"),
            "improvement_rule": self.cfg.improvement_rule,
        }

    # ------------------------------------------------------------------- step
    def step(self, actions: dict[str, Action]) -> list[OrderEvent]:
        if self.done:
            raise RuntimeError("market is closed")
        order = list(actions)
        if self.cfg.random_arrival:
            self.rng.shuffle(order)
        new_events: list[OrderEvent] = []
        for tid in order:
            ev = self._process(tid, actions[tid])
            self._last_result[tid] = ev.status if not ev.detail else f"{ev.status}: {ev.detail}"
            new_events.append(ev)
        self.events.extend(new_events)
        self.book_history.append({
            "period": self.period, "round": self.round,
            "best_bid": self.bid.price if self.bid else None,
            "best_ask": self.ask.price if self.ask else None,
        })
        self.round += 1
        self.ledger.round = self.round
        if self.round >= self.cfg.rounds_per_period:
            self.period += 1
            if not self.done:
                self._start_period()
        return new_events

    def _event(self, tid, kind, price, status, detail="") -> OrderEvent:
        self._seq += 1
        return OrderEvent(self.period, self.round, self._seq, tid, kind, price, status, detail)

    def _process(self, tid: str, a: Action) -> OrderEvent:
        if tid not in self.traders:
            raise KeyError(tid)
        if a.kind == "pass":
            return self._event(tid, "pass", None, "pass")
        if not self.remaining(tid):
            return self._event(tid, a.kind, a.price, "rejected", "no units left")
        role = self.traders[tid].role
        if (a.kind == "bid") != (role == "buyer") or a.kind not in ("bid", "ask"):
            return self._event(tid, a.kind, a.price, "rejected", "wrong side")
        if a.price is None or not (self.spec.price_min <= a.price <= self.spec.price_max):
            return self._event(tid, a.kind, a.price, "rejected", "price out of range")
        p = int(a.price)
        if a.kind == "bid":
            if self.ask and p >= self.ask.price and self.ask.trader != tid:
                return self._trade(buyer=tid, seller=self.ask.trader, price=self.ask.price,
                                   taker=tid, kind="bid", offered=p)
            if self.cfg.improvement_rule and self.bid and p <= self.bid.price:
                return self._event(tid, "bid", p, "rejected", "does not improve best bid")
            self.bid = _Standing(tid, p)
            return self._event(tid, "bid", p, "accepted")
        if self.bid and p <= self.bid.price and self.bid.trader != tid:
            return self._trade(buyer=self.bid.trader, seller=tid, price=self.bid.price,
                               taker=tid, kind="ask", offered=p)
        if self.cfg.improvement_rule and self.ask and p >= self.ask.price:
            return self._event(tid, "ask", p, "rejected", "does not improve best ask")
        self.ask = _Standing(tid, p)
        return self._event(tid, "ask", p, "accepted")

    def _trade(self, buyer: str, seller: str, price: int, taker: str, kind: str,
               offered: int) -> OrderEvent:
        value = self.remaining(buyer)[0]
        cost = self.remaining(seller)[0]
        memo = f"P{self.period}R{self.round} {buyer}<-{seller}@{price}"
        tx = self.ledger.transact([
            Leg(WORLD + "production", seller, "good", 1, "production"),
            Leg(seller, WORLD + "production", "cash", cost, "production"),
            Leg(buyer, seller, "cash", price, "exchange"),
            Leg(seller, buyer, "good", 1, "exchange"),
            Leg(buyer, WORLD + "consumption", "good", 1, "consumption"),
            Leg(WORLD + "consumption", buyer, "cash", value, "consumption"),
        ], memo)
        self.used[buyer] += 1
        self.used[seller] += 1
        ev = self._event(taker, kind, offered, "traded", f"with {seller if kind == 'bid' else buyer} at {price}")
        self.trades.append(Trade(self.period, self.round, ev.seq, buyer, seller, price, value, cost, tx))
        if self.cfg.clear_on_trade:
            self.bid = self.ask = None
        else:
            if self.bid and self.bid.trader in (buyer, seller):
                self.bid = None
            if self.ask and self.ask.trader in (buyer, seller):
                self.ask = None
        for tid in (buyer, seller):
            if not self.remaining(tid):
                if self.bid and self.bid.trader == tid:
                    self.bid = None
                if self.ask and self.ask.trader == tid:
                    self.ask = None
        return ev

    # ---------------------------------------------------------------- exports
    def event_records(self) -> list[dict]:
        return [asdict(e) for e in self.events]

    def trade_records(self) -> list[dict]:
        return [{**asdict(t), "surplus": t.surplus} for t in self.trades]
