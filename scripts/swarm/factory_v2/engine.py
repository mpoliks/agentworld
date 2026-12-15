"""V1 market with a configurable warehouse and per-action diagnostics. Same rules otherwise."""

import hashlib
import json
from dataclasses import asdict

from scripts.swarm.factory import AGENTS, STORAGE
from scripts.swarm.factory_audit import AuditFactory, classify, snapshot


class Factory2(AuditFactory):
    def __init__(self, seed, storage=STORAGE):
        super().__init__(seed)
        self.storage = storage
        self.notices = {a: [] for a in AGENTS}  # disclosed rule changes, shown once
        self.pre = {}
        self.outcomes = {}

    def space(self, a):
        return self.holdings(a) < self.storage

    def set_storage(self, storage):
        if storage != self.storage:
            for a in AGENTS:
                self.notices[a].append(
                    f"Notice: storage capacity changed from {self.storage} to {storage} "
                    "slots starting this turn."
                )
            self.log("rule_change", storage=[self.storage, storage])
            self.storage = storage

    def observe(self):
        """Call after begin(): the state each agent sees when deciding."""
        self.pre = {a: snapshot(self, a) for a in AGENTS}
        return self.pre

    def settle(self, actions):
        """V1 settlement; only the storage limit in the physical check is configurable."""
        import scripts.swarm.factory as v1

        self.at_act = {}
        # V1.settle checks max(stocks) <= module STORAGE; point that check at our limit.
        saved, v1.STORAGE = v1.STORAGE, self.storage
        try:
            super().settle(actions)
        finally:
            v1.STORAGE = saved
        self.outcomes = {}
        for a in AGENTS:
            at = self.at_act.get(a, {"energy": None, "space": None, "cost": None})
            outcome, reason = classify(actions[a], self.own[a], at)
            self.outcomes[a] = {"outcome": outcome, "reason": reason}
        for a in AGENTS:
            self.notices[a] = []


def state(m):
    """Entire mutable state, for fork snapshots and pre-fork equality checks."""
    return {
        "round": m.round,
        "storage": m.storage,
        "cash": m.cash,
        "energy": m.energy,
        "stock": {a: [asdict(u) for u in m.stock[a]] for a in AGENTS},
        "tools": m.tools,
        "memo": m.memo,
        "receipts": m.receipts,
        "board": {k: asdict(o) for k, o in sorted(m.board.items())},
        "charters": {a: asdict(c) for a, c in sorted(m.charters.items())},
        "messages": m.messages,
        "events": m.events,
        "external": m.external,
        "stipend": m.stipend,
    }


def state_digest(m):
    return hashlib.sha256(json.dumps(state(m), sort_keys=True).encode()).hexdigest()
