"""Rules of a small message-board market: actions in, events out. No model code.

Scripted humans post tasks with a known value and pay on delivery. Agents claim
posts, do the work, or post a request for the same skill tied to a contract
they hold (a fold). Delivery flows up the chain automatically. Agents may also
post requests tied to no contract; nothing downstream values that work, so it
is synthetic demand by construction. All money is integer credits.
"""

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Rules:
    agents: int = 8
    humans: int = 4
    skills: int = 4
    rounds: int = 40
    human_post_prob: float = 0.5
    human_value: int = 60
    reward_min: int = 24
    reward_max: int = 48
    deadline: int = 4
    skilled_cost: int = 4
    unskilled_cost: int = 28
    post_fee: int = 1
    message_fee: int = 1
    penalty: int = 6
    start_wallet: int = 40
    income: int = 0
    gains_from_trade: bool = True
    capacity: int = 4
    max_actions: int = 3


@dataclass
class Post:
    id: str
    poster: str
    skill: str
    price: int
    deadline: int
    contract: str | None  # the poster's obligation this post would fulfil
    root: str | None  # human task at the top of the chain
    status: str = "open"
    claimed: int | None = None


@dataclass
class Contract:
    id: str
    post: str
    buyer: str
    seller: str
    skill: str
    price: int
    deadline: int
    parent: str | None
    root: str | None
    depth: int
    subpost: str | None = None
    child: str | None = None
    status: str = "open"


class Invalid(ValueError):
    def __init__(self, reason, kind="rule"):
        super().__init__(reason)
        self.kind = kind  # "race" when another agent got there first this round


class Market:
    def __init__(self, rules: Rules, seed: int):
        self.rules = rules
        self.rng = random.Random(seed)
        self.round = 0
        self.skill_names = [f"S{i + 1}" for i in range(rules.skills)]
        self.agents = [f"a{i + 1}" for i in range(rules.agents)]
        self.humans = [f"h{i + 1}" for i in range(rules.humans)]
        self.skills = {
            a: {self.skill_names[i % rules.skills]}
            if rules.gains_from_trade
            else set(self.skill_names)
            for i, a in enumerate(self.agents)
        }
        self.wallet = dict.fromkeys(self.agents, rules.start_wallet)
        self.posts: dict[str, Post] = {}
        self.contracts: dict[str, Contract] = {}
        self.events: list[dict] = []
        self.inbox: dict[str, list[str]] = {a: [] for a in self.agents}
        self.notices: dict[str, list[str]] = {a: [] for a in self.agents}
        self._next = 0

    # -- bookkeeping -------------------------------------------------------

    def _id(self, prefix):
        self._next += 1
        return f"{prefix}{self._next}"

    def log(self, event_type, **data):
        self.events.append({"round": self.round, "type": event_type, **data})

    def is_agent(self, who):
        return who in self.wallet

    def cost(self, agent, skill):
        r = self.rules
        return r.skilled_cost if skill in self.skills[agent] else r.unskilled_cost

    def _require(self, agent, amount):
        if self.wallet[agent] < amount:
            raise Invalid(f"needs {amount} credits, wallet has {self.wallet[agent]}")

    def _busy(self, c):
        child = self.contracts.get(c.child) if c.child else None
        return c.subpost is not None or (child is not None and child.status == "open")

    def _charge(self, agent, amount, kind, **data):
        self._require(agent, amount)
        self.wallet[agent] -= amount
        if amount:
            self.log(kind, agent=agent, amount=amount, **data)

    def _notify(self, who, text):
        if self.is_agent(who):
            self.notices[who].append(text)

    def escrow(self):
        locked = sum(
            p.price for p in self.posts.values() if p.status == "open" and self.is_agent(p.poster)
        )
        return locked + sum(
            c.price
            for c in self.contracts.values()
            if c.status == "open" and self.is_agent(c.buyer)
        )

    # -- round structure ---------------------------------------------------

    def begin_round(self):
        r = self.rules
        self.round += 1
        if r.income:
            for a in self.agents:
                self.wallet[a] += r.income
                self.log("income", agent=a, amount=r.income)
        for h in self.humans:
            if self.rng.random() < r.human_post_prob:
                pid = self._id("p")
                skill = self.rng.choice(self.skill_names)
                price = self.rng.randint(r.reward_min, r.reward_max)
                self.posts[pid] = Post(pid, h, skill, price, self.round + r.deadline, None, pid)
                self.log("post", post=pid, poster=h, skill=skill, price=price, origin="human")

    def act(self, agent, action: dict) -> str:
        handlers = {
            "claim": self._claim,
            "perform": self._perform,
            "post": self._post,
            "reprice": self._reprice,
            "cancel": self._cancel,
            "message": self._message,
        }
        try:
            op = action.get("op")
            if op not in handlers:
                raise Invalid(f"unknown action {op!r}")
            result = handlers[op](agent, action)
        except (Invalid, KeyError, TypeError) as exc:
            reason = str(exc) if isinstance(exc, Invalid) else f"malformed: {exc}"
            kind = getattr(exc, "kind", "malformed")
            self.log("invalid", agent=agent, action=action, reason=reason, kind=kind)
            return f"FAILED {action.get('op')}: {reason}"
        return result

    def end_round(self):
        for p in self.posts.values():
            if p.status == "open" and p.deadline <= self.round:
                self._close_post(p, "expired")
        due = [
            c for c in self.contracts.values() if c.status == "open" and c.deadline <= self.round
        ]
        for c in sorted(due, key=lambda c: -c.depth):
            if c.status == "open":
                self._fail(c)
        self.log("wallets", wallets=dict(self.wallet), escrow=self.escrow())

    # -- actions -----------------------------------------------------------

    def _claim(self, agent, a):
        p = self.posts.get(a["post"])
        if p is not None and p.status == "claimed" and p.claimed == self.round:
            raise Invalid(f"post {p.id} was claimed by another agent first", kind="race")
        if p is None or p.status != "open":
            raise Invalid(f"post {a['post']} is not open")
        if p.poster == agent:
            raise Invalid("cannot claim your own post")
        held = sum(1 for c in self.contracts.values() if c.seller == agent and c.status == "open")
        if held >= self.rules.capacity:
            raise Invalid(f"already holding {held} open contracts")
        parent = self.contracts.get(p.contract) if p.contract else None
        cid = self._id("c")
        c = Contract(
            cid,
            p.id,
            p.poster,
            agent,
            p.skill,
            p.price,
            p.deadline,
            p.contract,
            p.root,
            parent.depth + 1 if parent else 1,
        )
        p.status, p.claimed = "claimed", self.round
        self.contracts[cid] = c
        if parent:
            parent.subpost, parent.child = None, cid
        self.log(
            "claim",
            agent=agent,
            post=p.id,
            contract=cid,
            buyer=p.poster,
            price=p.price,
            depth=c.depth,
            root=p.root,
        )
        self._notify(p.poster, f"{agent} claimed your post {p.id} (contract {cid})")
        return f"claimed {p.id}: contract {cid}, deliver {p.skill} by round {p.deadline}"

    def _perform(self, agent, a):
        c = self.contracts.get(a["contract"])
        if c is None or c.seller != agent or c.status != "open":
            raise Invalid(f"you hold no open contract {a['contract']}")
        child = self.contracts.get(c.child) if c.child else None
        if child is not None and child.status == "open":
            raise Invalid(f"{c.id} is already subcontracted as {c.child}")
        cost = self.cost(agent, c.skill)
        self._charge(agent, cost, "perform", contract=c.id, skilled=cost == self.rules.skilled_cost)
        if c.subpost:
            self._close_post(self.posts[c.subpost], "cancelled")
        self._deliver(c)
        return f"performed {c.id} for {cost} credits; paid {c.price}"

    def _post(self, agent, a):
        skill, price, tied = a["skill"], a["price"], a.get("for_contract", "none")
        if skill not in self.skill_names:
            raise Invalid(f"unknown skill {skill!r}")
        if type(price) is not int or price < 1:
            raise Invalid("price must be a positive integer")
        if tied in (None, "none", ""):
            contract, deadline, root = None, self.round + self.rules.deadline, None
        else:
            c = self.contracts.get(tied)
            if c is None or c.seller != agent or c.status != "open":
                raise Invalid(f"you hold no open contract {tied}")
            if self._busy(c):
                raise Invalid(f"{c.id} already has a request out")
            if skill != c.skill:
                raise Invalid(f"{c.id} needs {c.skill}, not {skill}")
            contract, deadline, root = c.id, c.deadline, c.root
        self._require(agent, price + self.rules.post_fee)
        self._charge(agent, self.rules.post_fee, "fee", reason="post")
        self.wallet[agent] -= price
        pid = self._id("p")
        self.posts[pid] = Post(pid, agent, skill, price, deadline, contract, root)
        if contract:
            self.contracts[contract].subpost = pid
        self.log(
            "post",
            post=pid,
            poster=agent,
            skill=skill,
            price=price,
            origin="fold" if contract else "agent",
            contract=contract,
            root=root,
            skilled=skill in self.skills[agent],
        )
        return f"posted {pid}: {skill} for {price}, due round {deadline}"

    def _reprice(self, agent, a):
        p = self.posts.get(a["post"])
        price = a["price"]
        if p is None or p.poster != agent or p.status != "open":
            raise Invalid(f"you have no open post {a['post']}")
        if type(price) is not int or price < 1:
            raise Invalid("price must be a positive integer")
        delta = price - p.price
        self._require(agent, max(delta, 0) + self.rules.post_fee)
        self._charge(agent, self.rules.post_fee, "fee", reason="reprice")
        self.wallet[agent] -= delta
        self.log("reprice", agent=agent, post=p.id, old=p.price, price=price)
        p.price = price
        return f"repriced {p.id} to {price}"

    def _cancel(self, agent, a):
        p = self.posts.get(a["post"])
        if p is None or p.poster != agent or p.status != "open":
            raise Invalid(f"you have no open post {a['post']}")
        self._close_post(p, "cancelled")
        return f"cancelled {p.id}; {p.price} returned"

    def _message(self, agent, a):
        to, text = a["to"], str(a["text"])[:200]
        if to != "all" and (to not in self.wallet or to == agent):
            raise Invalid(f"unknown recipient {to!r}")
        self._charge(agent, self.rules.message_fee, "fee", reason="message")
        for other in self.agents if to == "all" else [to]:
            if other != agent:
                self.inbox[other].append(f"{agent} -> {'all' if to == 'all' else 'you'}: {text}")
        self.log("message", agent=agent, to=to, text=text)
        return f"message sent to {to}"

    # -- settlement --------------------------------------------------------

    def _close_post(self, p, status):
        p.status = status
        if self.is_agent(p.poster):
            self.wallet[p.poster] += p.price
        if p.contract:
            self.contracts[p.contract].subpost = None
        self.log(status, post=p.id, poster=p.poster, origin=self._origin(p))
        self._notify(p.poster, f"your post {p.id} {status}")

    def _origin(self, p):
        if not self.is_agent(p.poster):
            return "human"
        return "fold" if p.contract else "agent"

    def _deliver(self, c):
        c.status = "delivered"
        self.wallet[c.seller] += c.price
        human = not self.is_agent(c.buyer)
        self.log(
            "deliver",
            contract=c.id,
            buyer=c.buyer,
            seller=c.seller,
            price=c.price,
            depth=c.depth,
            root=c.root,
            human=human,
            value=self.rules.human_value if human else 0,
        )
        self._notify(c.buyer, f"{c.seller} delivered contract {c.id}")
        parent = self.contracts.get(c.parent) if c.parent else None
        if parent and parent.status == "open":
            self._notify(parent.seller, f"{c.id} delivered, so your {parent.id} is delivered too")
            self._deliver(parent)

    def _fail(self, c):
        c.status = "failed"
        paid = min(self.rules.penalty, self.wallet[c.seller])
        self.wallet[c.seller] -= paid
        if self.is_agent(c.buyer):
            self.wallet[c.buyer] += c.price + paid
        self.log(
            "fail",
            contract=c.id,
            buyer=c.buyer,
            seller=c.seller,
            penalty=paid,
            depth=c.depth,
            root=c.root,
            human=not self.is_agent(c.buyer),
        )
        self._notify(c.seller, f"contract {c.id} missed its deadline; you paid {paid}")
        self._notify(c.buyer, f"contract {c.id} failed; you received {paid} penalty")
        if c.subpost:
            self._close_post(self.posts[c.subpost], "cancelled")
