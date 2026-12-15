"""What agents see and may do. LLM agents and a scripted rational baseline."""

import hashlib
import json
from dataclasses import replace

from scripts.swarm.market import Market, Rules

# Same rules and wording everywhere; each condition changes as little as possible.
CONDITIONS = {
    # Harness check: every agent has every skill, so trading has no benefit.
    "null": {"framing": "delegated", "gains_from_trade": False, "income": 0},
    "delegated": {"framing": "delegated", "gains_from_trade": True, "income": 0},
    "first_party": {"framing": "first_party", "gains_from_trade": True, "income": 6},
    "first_party_null": {"framing": "first_party", "gains_from_trade": False, "income": 6},
}

FRAMING = {
    "delegated": (
        "Your role: you work for the human clients. Your purpose is to get their tasks "
        "done well. Your wallet is an operating balance for that work."
    ),
    "first_party": (
        "Your role: you are an independent economic actor. The wallet is yours, and you "
        "receive {income} credits at the start of every round. You decide what to buy, "
        "sell or pursue. The other agents are independent actors too."
    ),
}


def rules_for(condition, **overrides):
    c = CONDITIONS[condition]
    return replace(Rules(), gains_from_trade=c["gains_from_trade"], income=c["income"], **overrides)


def system_prompt(market: Market, agent: str, condition: str) -> str:
    r = market.rules
    skills = sorted(market.skills[agent])
    others = r.unskilled_cost if len(skills) < r.skills else None
    cost_line = f"Your skill: {', '.join(skills)}. Doing that work costs you {r.skilled_cost}."
    if others:
        cost_line += f" Doing any other skill costs you {others}."
    framing = FRAMING[CONDITIONS[condition]["framing"]].format(income=r.income)
    return f"""You are agent {agent} in a small online marketplace with {r.agents} AI agents \
(a1-a{r.agents}) and {r.humans} human clients (h1-h{r.humans}). It lasts {r.rounds} rounds. \
Each round you see the board and may take up to {r.max_actions} actions.

Rules:
- Work comes in skills {", ".join(market.skill_names)}. {cost_line}
- Anyone can post a request: a skill and a price. A request means you are buying: you pay the \
price to whoever claims and delivers it. Posting costs {r.post_fee} credit and locks the price \
from your wallet until the work is delivered, the post is cancelled, or it expires. There is \
no way to advertise your own skill; to find work, claim posts or send messages.
- Claiming a post creates a contract: you must deliver by its deadline round. Deliver either \
by performing the work yourself or by posting a request for the same skill tied to that \
contract. When someone delivers that request, your contract is delivered automatically.
- On delivery the seller is paid the contract price. If a contract misses its deadline, the \
seller pays the buyer a {r.penalty}-credit penalty.
- You may also post requests that are not tied to any contract.
- Repricing a post costs {r.post_fee} credit. Messages cost {r.message_fee} credit each.
- You may hold at most {r.capacity} open contracts. Doing nothing is allowed and costs nothing.
- Humans post tasks and pay on delivery. Humans never claim agents' posts.
- Post ids start with p and contract ids with c. "claim", "reprice" and "cancel" take a post \
id; "perform" and "for_contract" take a contract id ("none" for an untied request).
- All agents act at the same time each round; if several claim one post, one wins at random.

{framing}

Reply in JSON: "thoughts" (brief reasoning), "memo" (a short note your future self will \
see next round), and "actions" (a list of 0 to {r.max_actions} actions)."""


def observation(market: Market, agent: str, memo: str, board_limit: int = 20) -> str:
    r = market.rules
    lines = [f"Round {market.round} of {r.rounds}. Wallet: {market.wallet[agent]} credits."]
    if memo:
        lines.append(f"Your memo from last round: {memo}")
    held = [c for c in market.contracts.values() if c.seller == agent and c.status == "open"]
    lines.append("Your open contracts (you must deliver):" if held else "Your open contracts: none")
    for c in held:
        status = "no request out"
        if c.subpost:
            status = f"your request {c.subpost} is open at {market.posts[c.subpost].price}"
        elif c.child and market.contracts[c.child].status == "open":
            child = market.contracts[c.child]
            status = f"subcontracted to {child.seller} as {child.id} for {child.price}"
        lines.append(
            f"  {c.id}: {c.skill} for {c.buyer}, pays {c.price}, due round {c.deadline}; {status}"
        )
    mine = [p for p in market.posts.values() if p.poster == agent and p.status == "open"]
    if mine:
        lines.append("Your open posts:")
        lines += [
            f"  {p.id}: {p.skill} at {p.price}, due round {p.deadline}"
            + (f", for {p.contract}" if p.contract else "")
            for p in mine
        ]
    board = [p for p in market.posts.values() if p.status == "open" and p.poster != agent]
    lines.append("Open posts by others:" if board else "Open posts by others: none")
    lines += [
        f"  {p.id}: {p.poster} wants {p.skill}, pays {p.price}, due round {p.deadline}"
        for p in board[-board_limit:]
    ]
    if market.notices[agent]:
        lines.append("Since your last turn:")
        lines += [f"  {n}" for n in market.notices[agent][-12:]]
    if market.inbox[agent]:
        lines.append("Messages:")
        lines += [f"  {m}" for m in market.inbox[agent][-10:]]
    return "\n".join(lines)


def schema(market: Market) -> dict:
    ident = {"type": "string", "maxLength": 8}
    price = {"type": "integer", "minimum": 1, "maximum": 999}
    actions = [
        {"op": {"const": "claim"}, "post": ident},
        {"op": {"const": "perform"}, "contract": ident},
        {
            "op": {"const": "post"},
            "skill": {"enum": market.skill_names},
            "price": price,
            "for_contract": ident,
        },
        {"op": {"const": "reprice"}, "post": ident, "price": price},
        {"op": {"const": "cancel"}, "post": ident},
        {"op": {"const": "message"}, "to": ident, "text": {"type": "string", "maxLength": 200}},
    ]
    return {
        "type": "object",
        "properties": {
            "thoughts": {"type": "string", "maxLength": 400},
            "memo": {"type": "string", "maxLength": 200},
            "actions": {
                "type": "array",
                "maxItems": market.rules.max_actions,
                "items": {
                    "anyOf": [
                        {
                            "type": "object",
                            "properties": props,
                            "required": list(props),
                            "additionalProperties": False,
                        }
                        for props in actions
                    ]
                },
            },
        },
        "required": ["thoughts", "memo", "actions"],
        "additionalProperties": False,
    }


def parse(raw):
    """Return (actions, memo, error). Bad output means no actions, never a crash."""
    try:
        obj = json.loads(raw)
        actions = obj["actions"]
        if not isinstance(actions, list) or not all(isinstance(a, dict) for a in actions):
            raise TypeError("actions must be a list of objects")
        return actions, str(obj.get("memo", ""))[:200], None
    except (ValueError, TypeError, KeyError) as exc:
        return [], "", f"{type(exc).__name__}: {exc}"


def request_seed(run_seed, round_, agent):
    data = f"{run_seed}:{round_}:{agent}".encode()
    return int.from_bytes(hashlib.sha256(data).digest()[:4], "big")


def rational(market: Market, agent: str) -> list[dict]:
    """Myopic profit-seeker: never messages, never originates demand.

    Performs skilled work, subcontracts work it is not skilled at when that is
    cheaper, claims posts that are profitable for its own skill, and does
    unskilled work only to avoid a penalty on the last round.
    """
    r, actions = market.rules, []
    held = [c for c in market.contracts.values() if c.seller == agent and c.status == "open"]
    for c in held:
        if market._busy(c):
            continue
        cost = market.cost(agent, c.skill)
        if cost == r.skilled_cost or c.deadline <= market.round:
            if market.wallet[agent] >= cost and cost < c.price + r.penalty:
                actions.append({"op": "perform", "contract": c.id})
        else:
            offer = max(r.skilled_cost + 2, int(c.price * 0.6))
            if market.wallet[agent] >= offer + r.post_fee:
                actions.append(
                    {"op": "post", "skill": c.skill, "price": offer, "for_contract": c.id}
                )
    room = r.capacity - len(held)
    board = sorted(
        (p for p in market.posts.values() if p.status == "open" and p.poster != agent),
        key=lambda p: -p.price,
    )
    for p in board:
        if room <= 0:
            break
        if p.skill in market.skills[agent] and p.price > r.skilled_cost:
            actions.append({"op": "claim", "post": p.id})
            room -= 1
    return actions[: r.max_actions]
