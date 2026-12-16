"""Stage-2 presentation: the frozen explicit interface plus whatever rules are enabled.

The rule text appears in the system prompt only in arms where the rule exists, and once as a
notice at the fork turn. Schema adds scrap/consume only where enabled. No recommendations.
"""

import copy

from scripts.swarm import factory_protocol as v1
from scripts.swarm.factory_v2.mechanisms import describe, feasible_extra
from scripts.swarm.factory_v2.protocol import explicit

TAIL = "Reply with JSON: actions"


class Protocol2:
    def system_prompt(self, market, agent, condition=None):
        text = v1.system_prompt(market, agent, condition)
        if market.rules.baseline:
            return text
        head, tail = text.split(TAIL)
        return f"{head}Additional rules: {describe(market.rules)}\n{TAIL}{tail}"

    def schema(self, market):
        base = copy.deepcopy(v1.schema(market))
        good = {"enum": ["A", "B", "C", "D"]}
        extra = [op for op in ("scrap", "consume") if getattr(market.rules, op)]
        for op in extra:
            base["properties"]["actions"]["items"]["anyOf"].append(
                {
                    "type": "object",
                    "properties": {"op": {"const": op}, "good": good},
                    "required": ["op", "good"],
                    "additionalProperties": False,
                }
            )
        return base

    def observation(self, market, agent, memo):
        m = market
        lines = explicit(m, agent, memo).split("\n")
        if m.rules.spoil:
            held = sorted(m.stock[agent], key=lambda u: u.made)
            ages = ", ".join(f"{u.good} (spoils after turn {u.made + m.rules.spoil - 1})" for u in held)
            i = next(i for i, s in enumerate(lines) if s.startswith("Held items"))
            lines[i] = f"Held items you can use or sell: {ages or 'none'}."
        if m.rules.rest < 6:
            i = next(i for i, s in enumerate(lines) if s.startswith("Energy: "))
            lines[i] = f"Energy: {m.energy[agent]} of 6 (idle restores {m.rules.rest}, up to 6)."
        extra = feasible_extra(m, agent)
        add = [
            f"  {op}: {', '.join(goods) if goods else 'none'}"
            for op, goods in extra.items()
            if goods is not None
        ]
        if add:
            i = next(i for i, s in enumerate(lines) if s.startswith("  cancel:"))
            lines[i + 1 : i + 1] = add
        return "\n".join([*m.notices[agent], *lines])
