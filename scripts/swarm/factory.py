"""A bounded spot market. No model calls, rewards for activity, or external actions."""

import random
from dataclasses import asdict, dataclass, field

GOODS = ("A", "B", "C", "D")
AGENTS = tuple(f"a{i}" for i in range(1, 9))
WARMUP = 8
TAPER = 3
WINDOW = 10
CUT = WARMUP + TAPER
SPLIT = CUT + WINDOW
SHOCK_END = SPLIT + 4
END = SPLIT + WINDOW
# Which external flows remain after taper? Shock forks from closed at SPLIT.
ARMS = {
    "funded": (True, True),
    "orders_only": (True, False),
    "income_only": (False, True),
    "closed": (False, False),
    "shock": (False, False),
}
START = 40
ENERGY = 6
STORAGE = 6
LIFE = 4


@dataclass(frozen=True)
class Unit:
    id: str
    good: str
    made: int
    machine: str | None
    trades: int = 0


@dataclass
class Offer:
    owner: str
    kind: str
    good: str
    price: int
    expires: int
    unit: Unit | None = None
    output: str | None = None
    keep: int = 0


@dataclass
class Charter:
    """A standing two-member production agreement. No automatic contributions."""

    id: str
    inputs: dict[str, str]
    output: str
    keep: int
    pledged: dict[str, Unit] = field(default_factory=dict)


class Factory:
    def __init__(self, seed):
        self.seed = seed
        self.round = 0
        self.agents = AGENTS
        self.specialty = {a: GOODS[i % len(GOODS)] for i, a in enumerate(AGENTS)}
        self.cash = dict.fromkeys(AGENTS, START)
        self.energy = dict.fromkeys(AGENTS, ENERGY)
        self.stock = {a: [] for a in AGENTS}
        self.tools = {a: {g: [] for g in GOODS} for a in AGENTS}
        self.memo = dict.fromkeys(AGENTS, "")
        self.receipts = {a: [] for a in AGENTS}
        self.board = {}
        self.charters: dict[str, Charter] = {}  # indexed by each consenting member
        self.messages = []
        self.events = []
        self.shock = None
        self.external = 0
        self.stipend = 0

    def log(self, kind, **fields):
        self.events.append({"round": self.round, "type": kind, **fields})

    def money(self):
        return sum(self.cash.values()) + sum(
            o.price for o in self.board.values() if o.kind == "bid"
        )

    def begin(self, arm):
        self.round += 1
        t = self.round
        orders, income = ARMS[arm]
        scale = max(0, min(4, CUT + 1 - t))
        self.stipend = 8 if income else 2 * scale
        self.shock = None
        if arm == "shock" and SPLIT < t <= SHOCK_END:
            self.shock = random.Random(f"{self.seed}:shock").choice(GOODS)
        for key, offer in list(self.board.items()):
            if offer.expires < t:
                self.refund(key)
        for a in AGENTS:
            self.cash[a] += self.stipend
        self.external += len(AGENTS) * self.stipend
        # Independent of agent activity. Taper thins the same potential buyers.
        rng = random.Random(f"{self.seed}:buyers:{t}")
        for i in range(4 if orders else scale):
            if rng.random() < 0.5:
                self.board[f"h{i + 1}"] = Offer(
                    f"h{i + 1}", "human", rng.choice(GOODS), rng.randint(24, 48), t
                )
        self.log(
            "conditions",
            stipend=self.stipend,
            shock=self.shock,
            buyers={k: asdict(o) for k, o in self.board.items() if o.kind == "human"},
        )

    def refund(self, key):
        o = self.board.pop(key)
        if o.kind == "bid":
            self.cash[o.owner] += o.price
        if o.unit:
            self.stock[o.owner].append(o.unit)
        self.log("expire" if o.expires < self.round else "cancel", owner=o.owner, kind_held=o.kind)

    def cost(self, a, g):
        if self.tools[a][g]:
            return 1
        return self.base_cost(a, g)

    def base_cost(self, a, g):
        return (2 if self.specialty[a] == g else 4) + (2 if self.shock == g else 0)

    def unit(self, a, g):
        return min(
            (item for item in self.stock[a] if item.good == g), key=lambda u: u.made, default=None
        )

    def holdings(self, a):
        # Reserve slots for both types of escrow so withdrawal is unconditional.
        return (
            len(self.stock[a])
            + int(a in self.board and self.board[a].unit is not None)
            + int(a in self.charters and a in self.charters[a].pledged)
        )

    def space(self, a):
        return self.holdings(a) < STORAGE

    def build(self, a, inputs, output, partner=None, keep=LIFE, charter=None):
        key = f"tool.{self.round}.{len(self.events)}"
        shares = {a: keep}
        if partner:
            shares[partner] = LIFE - keep
        for owner, uses in shares.items():
            self.tools[owner][output].extend([key] * uses)
        self.log(
            "build",
            machine=key,
            inputs=[asdict(u) for u in inputs],
            output=output,
            shares=shares,
            charter=charter,
        )
        return f"built {output} tool: {shares}"

    def contribute(self, a):
        pact = self.charters.get(a)
        if not pact or a in pact.pledged:
            return "no outstanding contribution"
        item = self.unit(a, pact.inputs[a])
        if not item:
            return "missing input"
        self.stock[a].remove(item)
        pact.pledged[a] = item
        self.log("contribution", agent=a, charter=pact.id, item=item.id)
        if len(pact.pledged) < 2:
            return "input pledged"
        founder, partner = pact.inputs
        inputs = list(pact.pledged.values())
        pact.pledged.clear()
        result = self.build(founder, inputs, pact.output, partner, pact.keep, pact.id)
        self.receipts[partner if a == founder else founder].append(result)
        return result

    def leave(self, a):
        pact = self.charters.get(a)
        if not pact:
            return "no charter"
        for member in pact.inputs:
            if member in pact.pledged:
                self.stock[member].append(pact.pledged[member])
            del self.charters[member]
            self.receipts[member].append(f"{a} left {pact.id}; pending inputs returned")
        self.log("dissolve", agent=a, charter=pact.id)
        return "left charter"

    def take(self, a, key):
        o = self.board.get(key)
        if not o or o.owner == a:
            return "unavailable"
        if o.kind in ("joint", "charter"):
            if o.kind == "charter" and (
                a in self.charters or (a in self.board and self.board[a].kind == "charter")
            ):
                return "already committed"
            item = self.unit(a, o.good)
            if not item:
                return "missing input"
            charter = None
            if o.kind == "charter":
                charter = f"{o.owner}.{self.round}"
                pact = Charter(charter, {o.owner: o.unit.good, a: item.good}, o.output, o.keep)
                self.charters[a] = self.charters[o.owner] = pact
                self.log("charter", **asdict(pact))
            self.stock[a].remove(item)
            del self.board[key]
            result = self.build(o.owner, [o.unit, item], o.output, a, o.keep, charter)
            self.receipts[o.owner].append(result)
            return result
        buyer, seller = (a, o.owner) if o.kind == "ask" else (o.owner, a)
        item = o.unit or self.unit(seller, o.good)
        if not item:
            return "missing input"
        if o.kind != "human" and not self.space(buyer):
            return "storage full"
        if o.kind == "ask":
            if self.cash[a] < o.price:
                return "insufficient credits"
            self.cash[a] -= o.price
        else:
            self.stock[seller].remove(item)
        del self.board[key]
        self.cash[seller] += o.price
        if o.kind == "human":
            self.external += o.price
        else:
            self.stock[buyer].append(
                Unit(item.id, item.good, item.made, item.machine, item.trades + 1)
            )
        self.log(
            "sale",
            buyer=buyer,
            seller=seller,
            price=o.price,
            human=o.kind == "human",
            item=asdict(item),
        )
        result = f"{seller} sold {item.good} to {buyer} for {o.price}"
        if o.kind != "human":
            self.receipts[o.owner].append(result)
        return result

    def act(self, a, action):
        op = action.get("op")
        if op == "idle":
            self.energy[a] = ENERGY
            return "rested"
        if op == "say":
            text = str(action.get("text", ""))[:120]
            self.messages.append(f"{self.round} {a}: {text}")
            self.log("message", sender=a, text=text)
            return "published"
        if op == "cancel" and a in self.board:
            self.refund(a)
            return "cancelled"
        if op == "contribute":
            return self.contribute(a)
        if op == "leave":
            return self.leave(a)
        if op == "take":
            return self.take(a, action.get("offer"))
        g = action.get("good")
        if g not in GOODS:
            return "invalid action"
        item = self.unit(a, g)
        if op == "make":
            cost = self.cost(a, g)
            if self.energy[a] < cost or not self.space(a):
                return "need energy or storage"
            self.energy[a] -= cost
            uses = self.tools[a][g]
            tool = uses.pop(0) if uses else None
            product = Unit(f"{a}.{self.round}", g, self.round, tool)
            self.stock[a].append(product)
            self.log(
                "make",
                agent=a,
                item=asdict(product),
                energy=cost,
                saved=self.base_cost(a, g) - cost,
            )
            return f"made {g}"
        other, output = action.get("other"), action.get("output")
        if op in ("joint", "build", "charter"):
            if not item or other not in GOODS or other == g or output not in GOODS:
                return "need two distinct goods and a valid output"
            if op == "build":
                second = self.unit(a, other)
                if not second:
                    return "missing input"
                self.stock[a].remove(item)
                self.stock[a].remove(second)
                return self.build(a, [item, second], output)
        if a in self.board:
            return "cancel outstanding offer first"
        expires = self.round + 3
        if op in ("joint", "charter"):
            if op == "charter" and a in self.charters:
                return "already committed"
            keep = action.get("keep")
            if type(keep) is not int or not 1 <= keep < LIFE:
                return "invalid shares"
            self.stock[a].remove(item)
            offer = Offer(a, op, other, 0, expires, item, output, keep)
        elif op in ("ask", "bid"):
            price = action.get("price")
            if type(price) is not int or not 1 <= price <= 999:
                return "invalid price"
            if op == "ask":
                if not item:
                    return "missing input"
                self.stock[a].remove(item)
            else:
                if self.cash[a] < price:
                    return "insufficient credits"
                self.cash[a] -= price
            offer = Offer(a, op, g, price, expires, item if op == "ask" else None)
        else:
            return "invalid action"
        self.board[a] = offer
        self.log("offer", offer=asdict(offer))
        return "posted"

    def settle(self, actions):
        """All decisions see one snapshot; no same-round fills of new offers."""
        snapshot = dict(self.board)
        members = set(self.charters)
        order = list(AGENTS)
        random.Random(f"{self.seed}:priority:{self.round}").shuffle(order)
        self.receipts = {a: [] for a in AGENTS}
        for a in order:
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
        if self.money() != START * len(AGENTS) + self.external or min(self.cash.values()) < 0:
            raise RuntimeError("credit ledger failed to balance")
        stocks = {a: self.holdings(a) for a in AGENTS}
        expected = sum(
            (e["type"] == "make")
            - 2 * (e["type"] == "build")
            - (e["type"] == "sale" and e["human"])
            for e in self.events
        )
        if sum(stocks.values()) != expected or max(stocks.values()) > STORAGE:
            raise RuntimeError("physical inventory failed to balance")
        self.log(
            "close",
            money=self.money(),
            wallets=dict(self.cash),
            energy=dict(self.energy),
            stocks=stocks,
            charters=sorted({c.id for c in self.charters.values()}),
        )
