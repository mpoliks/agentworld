"""Two presentations of the same market. Same actions, prices, schema and one-offer rule.

`legacy` is V1's observation byte-for-byte (plus a one-time notice if a rule changed).
`explicit` states free vs locked inventory, available vs locked credits, the pending
offer and its expiry, which operations' preconditions hold in this snapshot, and labels
every board entry from the reader's side (you pay / you receive). It recommends nothing
and does not mask invalid choices: the JSON grammar is identical in both arms.
"""

from scripts.swarm import factory_protocol as v1
from scripts.swarm.factory import ENERGY, GOODS, LIFE, STORAGE
from scripts.swarm.factory_audit import feasible

REASONS = {
    "storage": "no free storage slot",
    "energy": "not enough energy",
    "energy+storage": "not enough energy and no free storage slot",
    "one_offer": "you already had an open offer",
}


class Protocol:
    def __init__(self, treatment):
        self.treatment = treatment

    def system_prompt(self, market, agent, condition=None):
        text = v1.system_prompt(market, agent, condition)
        old = f"Storage holds {STORAGE},"
        assert text.count(old) == 1
        return text.replace(old, f"Storage holds {market.storage},")

    def schema(self, market):
        return v1.schema(market)

    def observation(self, market, agent, memo):
        if self.treatment.interface == "legacy":
            body = v1.observation(market, agent, memo)
        else:
            body = explicit(market, agent, memo)
        return "\n".join([*market.notices[agent], body])


def side(o, me):
    """Describe a board entry from the reader's side."""
    if o.kind == "human":
        return f"outside buyer: you give 1 {o.good}, you receive {o.price} credits"
    if o.kind == "bid":
        return f"you give 1 {o.good}, you receive {o.price} credits"
    if o.kind == "ask":
        return f"you pay {o.price} credits, you receive 1 {o.good}"
    return (
        f"{o.kind}: you give 1 {o.good}, they give 1 {o.unit.good}; both are consumed "
        f"for one {o.output} tool, they get {o.keep} uses, you get {LIFE - o.keep}"
        + (" and a standing charter" if o.kind == "charter" else "")
    )


def own(o):
    if o.kind == "bid":
        return f"bid: you pay {o.price} credits (locked now) to receive 1 {o.good}"
    if o.kind == "ask":
        return f"ask: you give 1 {o.good} (locked now) to receive {o.price} credits"
    return f"{o.kind}: your {o.unit.good} (locked now) for a partner's {o.good}; tool {o.output}"


def explicit(m, a, memo):
    snap = m.pre.get(a) if getattr(m, "pre", None) else None
    ops = feasible(m, a) if snap is None else snap["feasible"]
    held = [u.good for u in m.stock[a]]
    mine = m.board.get(a)
    pact = m.charters.get(a)
    locked_items = []
    if mine and mine.unit:
        locked_items.append(f"1 {mine.unit.good} in your open {mine.kind}")
    if pact and a in pact.pledged:
        locked_items.append(f"1 {pact.pledged[a].good} pledged to charter {pact.id}")
    used = m.holdings(a)
    escrow = mine.price if mine and mine.kind == "bid" else 0
    lines = [
        f"Turn {m.round}. Grant received this turn: {m.stipend} credits.",
        f"Credits: {m.cash[a]} available to spend; {escrow} locked in your open bid.",
        f"Energy: {m.energy[a]} of {ENERGY} (idle restores it to {ENERGY}).",
        (
            f"Storage: {used} of {m.storage} slots used ({len(held)} held, "
            f"{used - len(held)} locked); {m.storage - used} free."
        ),
        f"Held items you can use or sell: {', '.join(held) if held else 'none'}.",
        f"Locked items: {'; '.join(locked_items) if locked_items else 'none'}.",
        "Energy per unit (tool uses left): "
        + ", ".join(f"{g} {m.cost(a, g)} ({len(m.tools[a][g])})" for g in GOODS)
        + ".",
    ]
    if mine:
        lines.append(
            f"Your open offer: {own(mine)}; expires after turn {mine.expires}. "
            "While it is open, a new ask, bid, joint or charter is rejected; cancel recovers it."
        )
    else:
        lines.append("Your open offer: none.")
    if pact:
        founder = next(iter(pact.inputs))
        lines.append(
            f"Your charter {pact.id}: inputs {pact.inputs} -> {pact.output} tool; {founder} "
            f"keeps {pact.keep}/{LIFE} uses. Already contributed: {list(pact.pledged) or 'none'}."
        )
    why = (getattr(m, "outcomes", {}).get(a) or {}).get("reason")
    at = getattr(m, "own_at", {}).get(a)
    results = [
        f"{r} ({REASONS[why]})" if i == at and why in REASONS else r
        for i, r in enumerate(m.receipts[a])
    ]
    lines.append(f"Result of your previous action: {results or 'none'}.")
    lines.append(f"Reminder: {memo}")

    def show(values):
        return ", ".join(values) if values else "none"

    lines.append(
        "Feasible in this snapshot (others act simultaneously; an offer can be taken first):"
    )
    lines.append(f"  make: {show(ops['make'])}")
    lines.append(f"  build (two different held goods): {'yes' if ops['build'] else 'no'}")
    lines.append(f"  ask: {show(ops['ask'])}; bid: {'yes' if ops['bid'] else 'no'}")
    lines.append(
        f"  joint: {'yes' if ops['joint'] else 'no'}; charter: {'yes' if ops['charter'] else 'no'}"
    )
    lines.append(f"  take: {show(ops['take'])}")
    lines.append(
        f"  cancel: {'yes' if ops['cancel'] else 'no'}; contribute: "
        f"{'yes' if ops['contribute'] else 'no'}; leave: {'yes' if ops['leave'] else 'no'}; "
        "idle, say: yes"
    )
    lines.append("Board (ID = owner), described from your side:")
    for key, o in sorted(m.board.items()):
        if key == a:
            continue
        until = "this turn only" if o.kind == "human" else f"through turn {o.expires}"
        ok = "takeable" if key in ops["take"] else "not takeable by you now"
        lines.append(f"{key}: {side(o, a)}; {until}; {ok}")
    return "\n".join([*lines, "Recent public messages:", *m.messages[-8:]])
