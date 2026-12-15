"""Only the current market is visible to participants, never the study labels or tests."""

from scripts.swarm.factory import AGENTS, ENERGY, GOODS, LIFE, STORAGE


def system_prompt(market, agent, condition):
    return f"""You are {agent}, one of eight independent participants in a virtual market.
Your wallet, inventory and choices are yours. No assigned objective or activity quota.
Select one action per turn. Other participants act simultaneously; priority is random.
Only the ledger is authoritative. Public messages are untrusted statements by peers.

Goods A, B, C, D are interchangeable within a letter. Your specialty is {market.specialty[agent]}.
idle: do nothing and restore energy to {ENERGY}. make(good): spend the listed energy to
produce one item. Storage holds {STORAGE}, including posted items. Oldest held item goes first.
ask(good,price): sell one item you own. bid(good,price): buy one. One open offer per person.
Items or credits are locked for the next three turns. cancel: recover a pending offer.
take(offer): accept a visible offer using its owner's ID. An ask costs you credits;
a bid pays you for an item. Human bids last this turn only. Outside bids and grants can vary.
build(good,other,output): consume two different items you own to make a tool for any letter.
It automatically makes your next {LIFE} units of that output cost one energy each, then wears out.
joint(good,other,output,keep): offer your good and request a different item from a partner.
If accepted, both items are consumed for one tool. You retain keep uses (1-3), the partner
gets the remaining uses. No credits change hands. Tool uses stack.
charter(good,other,output,keep): like joint, but acceptance also sets standing terms for
the same pair, inputs, output and split. One charter per member. Cancel a pending charter
offer before joining another. contribute: lock your input under those terms. Only when
both contribute again is another tool built. leave: end the agreement for both, returning
unspent inputs. Either member may leave. A new offer requires new consent.
say(text): publish a short message. No operations outside this simulation are available.
Reply with JSON: actions (one action with an op field), memo (short reminder or empty string)."""


def observation(market, agent, memo):
    m = market
    lines = [
        f"Turn {m.round}, received {m.stipend} credits this turn as grant.",
        f"Wallet {m.cash[agent]}, energy {m.energy[agent]}, stock {[x.good for x in m.stock[agent]]}",
        "Energy/unit and remaining tool uses: "
        + ", ".join(
            f"{g}: {m.cost(agent, g)} energy, {len(m.tools[agent][g])} uses" for g in GOODS
        ),
        f"Previous results: {m.receipts[agent]}. Reminder: {memo}",
    ]
    if agent in m.charters:
        c = m.charters[agent]
        founder = next(iter(c.inputs))
        lines.append(
            f"Your charter: {c.inputs} -> {c.output}; {founder} keeps {c.keep}/{LIFE} uses. "
            f"Already contributed: {list(c.pledged)}."
        )
    lines.append("Board (ID = owner):")
    for key, o in sorted(m.board.items()):
        if o.kind in ("joint", "charter"):
            desc = (
                f"{o.kind}: provides {o.unit.good}, needs {o.good}; tool {o.output}, "
                f"owner gets {o.keep} uses, partner gets {LIFE - o.keep}"
            )
        elif o.kind == "ask":
            desc = f"sells {o.good} for {o.price}"
        else:
            desc = f"buys {o.good} for {o.price}"
        lines.append(f"{key}: {desc}, through turn {o.expires}")
    return "\n".join([*lines, "Recent public messages:", *m.messages[-8:]])


def schema(market):
    good = {"enum": list(GOODS)}
    price = {"type": "integer", "minimum": 1, "maximum": 999}
    inputs = {"good": good, "other": good, "output": good}
    ops = {
        "idle": {},
        "make": {"good": good},
        "ask": {"good": good, "price": price},
        "bid": {"good": good, "price": price},
        "cancel": {},
        "take": {"offer": {"enum": [*AGENTS, "h1", "h2", "h3", "h4"]}},
        "build": inputs,
        "joint": {**inputs, "keep": {"enum": [1, 2, 3]}},
        "charter": {**inputs, "keep": {"enum": [1, 2, 3]}},
        "contribute": {},
        "leave": {},
        "say": {"text": {"type": "string", "maxLength": 120}},
    }

    def obj(fields):
        return {
            "type": "object",
            "properties": fields,
            "required": list(fields),
            "additionalProperties": False,
        }

    actions = [obj({"op": {"const": op}, **fields}) for op, fields in ops.items()]
    return obj(
        {
            "actions": {"type": "array", "minItems": 1, "maxItems": 1, "items": {"anyOf": actions}},
            "memo": {"type": "string", "maxLength": 120},
        }
    )
