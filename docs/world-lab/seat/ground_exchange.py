"""Local scripted exchange decisions. No world access, matching service or settlement.

Amounts are integer hundredths. The adapter submits one returned action at a time.
A request reaches a provider only via successful speech. A bill exists only
after actual delivery. Keep independent records on each side.
"""
from dataclasses import dataclass

ENERGY = "energy"
MODES = ("gift", "swap", "rent", "debt")
Action = dict[str, str | float]


@dataclass(frozen=True)
class Need:
    buyer: str
    seller: str
    day: int
    mode: str
    good: str
    amount: int
    pay: str
    price: int
    due: int
    well: str = ""

    def text(self) -> str:
        # Compact enough for a single say. Date plus parties identify the
        # only permitted request per ordered pair per day.
        return f"{self.mode} {self.day} {self.good} {self.amount} for {self.pay} {self.price} due {self.due} {self.well}".strip()


@dataclass(frozen=True)
class Local:
    name: str
    day: int
    near: frozenset[str]  # people within handover range
    free: dict[str, int]  # own holdings less reserve and already committed goods
    value: dict[str, int]  # own marginal values per unit, same scale across goods
    # Public advertisements actually heard, not a lookup of other inventories.
    offers: tuple[Need, ...] = ()
    # Well -> locally withdrawable energy. Only after owner has access.
    wells: tuple[tuple[str, int], ...] = ()


def delivery(q: Need) -> int:
    return q.day + (3 if q.mode == "rent" else 2)


def due_day(q: Need) -> int:
    return delivery(q) + {"gift": 0, "swap": 1, "rent": 1, "debt": 2}[q.mode]


def valid(q: Need) -> bool:
    if q.buyer == q.seller or q.mode not in MODES or q.amount <= 0 or q.day < 1:
        return False
    if q.due != due_day(q) or len("offer " + q.text()) > 400 or not q.good or not q.pay:
        return False
    if q.mode == "rent":
        return bool(q.well) and q.good == ENERGY and q.pay != ENERGY and q.price > 0
    if q.well:
        return False
    if q.mode == "gift":
        return q.price == 0
    if q.mode == "swap":
        return q.pay != q.good and q.price > 0
    # A two-day unsecured advance in kind, rounded up to the nearest cent.
    return q.pay == q.good and q.price == (6 * q.amount + 4) // 5


def request(p: Local, allowed: frozenset[str], short: dict[str, int],
            forecast_free: dict[str, int]) -> tuple[Need, Action] | None:
    """Choose one positive local surplus. Forecast is own expected free stock on the debt due date before this request fee."""
    choices = []
    for q in p.offers:
        if not valid(q) or q.mode not in allowed or q.buyer != p.name or q.day + 1 != p.day or q.seller not in p.near:
            continue
        fee = (5 * len(q.text()) + 99) // 100
        if p.free.get(ENERGY, 0) < fee:
            continue
        if q.mode != "gift":
            if q.pay not in p.value:
                continue
            available = forecast_free if q.mode == "debt" else p.free
            if available.get(q.pay, 0) < q.price + (fee if q.pay == ENERGY else 0):
                continue
        benefit = min(q.amount, max(0, short.get(q.good, 0))) * p.value.get(q.good, 0)
        # For debt use the expected marginal value at maturity, not today's scarcity.
        key = f"{q.pay}@{q.due - p.day}" if q.mode == "debt" else q.pay
        if q.mode == "debt" and key not in p.value:
            continue
        net = benefit - q.price * p.value.get(key, 0) - fee * p.value[ENERGY]
        if net > 0:
            choices.append((net, q))
    if not choices:
        return None
    _, best = max(choices, key=lambda pair: pair[0])  # received order breaks ties
    return best, {"do": "say", "to": best.seller, "text": best.text()}


def give(to: str, good: str, amount: int, text: str) -> Action:
    return {"do": "give", "to": to, "what": good, "units": amount / 100, "text": text}


def supply(p: Local, q: Need, allowed: frozenset[str], reliability: int,
           collected: int = 0) -> Action | None:
    if collected and q.mode != "rent":
        return None
    if p.day != (q.day + 2 if not collected else delivery(q)):
        return None
    return _provider_action(p, q, allowed, reliability, collected)


def _provider_action(p: Local, q: Need, allowed: frozenset[str], reliability: int,
           collected: int = 0) -> Action | None:
    """Provider decides on an authenticated, outstanding request it quoted.

    reliability is the provider's own estimate in percent. collected is the
    receipted withdrawal for this order, never a forecast of the well's output.
    """
    if not valid(q) or q.mode not in allowed or q.seller != p.name or q.buyer not in p.near:
        return None
    if q.good not in p.value or not 0 <= reliability <= 100:
        return None
    if q.mode != "gift":
        key = f"{q.pay}@{q.due - p.day}" if q.mode == "debt" else q.pay
        if reliability * q.price * p.value.get(key, 0) <= 100 * q.amount * p.value[q.good]:
            return None
    if q.mode == "rent":
        if collected == 0 and dict(p.wells).get(q.well, 0) >= q.amount:
            return {"do": "take", "to": q.well, "what": ENERGY, "units": q.amount / 100}
        if collected != q.amount:
            return None
    if p.free.get(q.good, 0) < q.amount:
        return None
    return give(q.buyer, q.good, q.amount, q.text())


def settle(p: Local, q: Need) -> Action | None:
    """Only call for an actual delivery still unpaid in this buyer's records."""
    if not valid(q) or not q.price or p.name != q.buyer or p.day < q.due or q.seller not in p.near:
        return None
    if p.free.get(q.pay, 0) < q.price:
        return None
    return give(q.seller, q.pay, q.price, f"payment {q.day} {q.mode}")


def advertise(p: Local, q: Need, allowed: frozenset[str], reliability: int) -> Action | None:
    """Quote one candidate lot, subject to the same seller test and speech budget."""
    if p.day != q.day or _provider_action(p, q, allowed, reliability) is None:
        return None
    text = "offer " + q.text()
    if len(text) > 400:
        return None
    fee = (5 * len(text) + 99) // 100
    stock = q.amount if q.good == ENERGY and q.mode != "rent" else 0
    if p.free.get(ENERGY, 0) < fee + stock:
        return None
    if q.mode != "gift":
        key = f"{q.pay}@{q.due - p.day}" if q.mode == "debt" else q.pay
        margin = reliability * q.price * p.value[key] - 100 * q.amount * p.value[q.good]
        if margin <= 100 * fee * p.value[ENERGY]:
            return None
    return {"do": "say", "to": q.buyer, "text": text}
