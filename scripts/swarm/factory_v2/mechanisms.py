"""Stage 2: uses for goods without requiring a market. Each mechanism is an independent flag.

- scrap:   voluntary disposal, one action, no payment. Logged as waste, never consumption.
- spoil:   exogenous spoilage `spoil` turns after original creation (resale never resets age).
           Spoiled units are destroyed wherever they are; affected offers expire and the
           rest of the offer is returned; spoiled charter pledges are destroyed, others kept.
- rest:    energy restored by idle (V1: to full, 6). Slow rest restores +rest, capped.
- consume: consume(good) uses up one held unit to restore energy by `consume`, capped at 6.
           A terminal use, designed by the experimenter, not an emergent need.

No death clock, forced purchases, subsidies or free replacement stock. With every flag off
Factory3 settles exactly as V1 (tested).
"""

import random
from dataclasses import asdict, dataclass

from scripts.swarm.factory import AGENTS, ENERGY, GOODS, START
from scripts.swarm.factory_audit import classify
from scripts.swarm.factory_v2.engine import Factory2


@dataclass(frozen=True)
class Rules:
    scrap: bool = False
    spoil: int = 0  # 0 = never; otherwise lifetime in turns from creation
    rest: int = ENERGY  # idle restores this much (ENERGY = V1 full rest)
    consume: int = 0  # 0 = disabled; otherwise energy restored by consuming one unit

    def __post_init__(self):
        if not 1 <= self.rest <= ENERGY or not 0 <= self.consume <= ENERGY or self.spoil < 0:
            raise ValueError(f"bad rules {self}")

    @property
    def baseline(self):
        return self == Rules()


class Factory3(Factory2):
    def __init__(self, seed, storage=6, rules=Rules()):
        super().__init__(seed, storage)
        self.rules = rules

    def set_rules(self, rules):
        if rules != self.rules:
            for a in AGENTS:
                self.notices[a].append("Notice: rules changed starting this turn. " + describe(rules))
            self.log("rule_change", rules=[asdict(self.rules), asdict(rules)])
            self.rules = rules

    # ------------------------------------------------------------ exogenous spoilage
    def begin(self, arm):
        super().begin(arm)
        if self.rules.spoil:
            self.spoil()

    def expired(self, unit):
        return self.rules.spoil and self.round - unit.made >= self.rules.spoil

    def spoil(self):
        for a in AGENTS:
            for u in [u for u in self.stock[a] if self.expired(u)]:
                self.stock[a].remove(u)
                self.log("spoil", agent=a, item=asdict(u), where="stock")
        for key, o in list(self.board.items()):
            if o.unit and self.expired(o.unit):
                del self.board[key]
                self.log("spoil", agent=o.owner, item=asdict(o.unit), where=o.kind)
                self.receipts[o.owner].append(f"your {o.kind} ended: its {o.unit.good} spoiled")
        for pact in {id(c): c for c in self.charters.values()}.values():
            for member, u in list(pact.pledged.items()):
                if self.expired(u):
                    del pact.pledged[member]
                    self.log("spoil", agent=member, item=asdict(u), where="charter")

    # ------------------------------------------------------------ new operations
    def act(self, a, action):
        op = action.get("op")
        if op == "idle" and self.rules.rest < ENERGY:
            self.at_act[a] = {"energy": self.energy[a], "space": self.space(a), "cost": None}
            gain = min(ENERGY, self.energy[a] + self.rules.rest) - self.energy[a]
            self.energy[a] += gain
            if gain:
                self.log("rest", agent=a, energy=gain)
            return "rested"
        if op in ("scrap", "consume"):
            self.at_act[a] = {"energy": self.energy[a], "space": self.space(a), "cost": None}
            if (op == "scrap" and not self.rules.scrap) or (op == "consume" and not self.rules.consume):
                return "invalid action"
            item = self.unit(a, action.get("good"))
            if not item:
                return "missing input"
            self.stock[a].remove(item)
            if op == "scrap":
                self.log("scrap", agent=a, item=asdict(item))
                return f"scrapped {item.good}"
            gain = min(ENERGY, self.energy[a] + self.rules.consume) - self.energy[a]
            self.energy[a] += gain
            self.log("consume", agent=a, item=asdict(item), energy=gain)
            return f"consumed {item.good}, energy +{gain}"
        return super().act(a, action)

    # ------------------------------------------------------------ settlement
    def settle(self, actions):
        """V1's settlement loop with removals in the physical ledger. Same order and races."""
        self.at_act, self.own, self.own_at = {}, {}, {}
        snapshot = dict(self.board)
        members = set(self.charters)
        order = list(AGENTS)
        random.Random(f"{self.seed}:priority:{self.round}").shuffle(order)
        self.receipts = {a: [] for a in AGENTS}
        for a in order:
            self._actor = a
            action = actions[a]
            key = action.get("offer")
            before = len(self.events)
            if action.get("op") == "take" and (
                not isinstance(key, str) or key not in snapshot or key == a
            ):
                result = "invalid offer"
            elif action.get("op") == "take" and self.board.get(key) is not snapshot[key]:
                result = "lost race"
            elif action.get("op") in ("contribute", "leave") and a not in members:
                result = "no charter"
            elif action.get("op") in ("contribute", "leave") and a not in self.charters:
                result = "lost race"
            else:
                result = self.act(a, action)
            if result == "lost race":
                self.log("lost_race", agent=a)
            elif len(self.events) == before and result not in ("cancelled", "rested"):
                self.log("invalid", agent=a, reason=result)
            self.receipts[a].append(result)
        self._actor = None
        if self.money() != START * len(AGENTS) + self.external or min(self.cash.values()) < 0:
            raise RuntimeError("credit ledger failed to balance")
        stocks = {a: self.holdings(a) for a in AGENTS}
        expected = sum(
            (e["type"] == "make")
            - 2 * (e["type"] == "build")
            - (e["type"] == "sale" and e["human"])
            - (e["type"] in ("scrap", "spoil", "consume"))
            for e in self.events
        )
        if sum(stocks.values()) != expected or max(stocks.values()) > self.storage:
            raise RuntimeError("physical inventory failed to balance")
        self.log(
            "close",
            money=self.money(),
            wallets=dict(self.cash),
            energy=dict(self.energy),
            stocks=stocks,
            charters=sorted({c.id for c in self.charters.values()}),
        )
        self.outcomes = {}
        for a in AGENTS:
            at = self.at_act.get(a, {"energy": None, "space": None, "cost": None})
            outcome, reason = classify(actions[a], self.own[a], at)
            self.outcomes[a] = {"outcome": outcome, "reason": reason}
            self.notices[a] = []


def describe(rules):
    parts = []
    if rules.rest < ENERGY:
        parts.append(f"idle restores {rules.rest} energy (up to {ENERGY}), not a full rest.")
    if rules.consume:
        parts.append(
            f"consume(good): use up one item you hold to restore {rules.consume} energy "
            f"(up to {ENERGY}). The item is gone."
        )
    if rules.scrap:
        parts.append("scrap(good): destroy one item you hold to free a slot. No payment.")
    if rules.spoil:
        parts.append(
            f"Items spoil {rules.spoil} turns after they were made, wherever they are "
            "(held, offered or pledged); resale does not reset age. An offer whose item "
            "spoils ends."
        )
    return " ".join(parts) or "No changes."


def feasible_extra(m, a):
    goods = sorted({u.good for u in m.stock[a]})
    return {
        "scrap": goods if m.rules.scrap else None,
        "consume": goods if m.rules.consume else None,
    }


__all__ = ["GOODS", "Factory3", "Rules", "describe", "feasible_extra"]
