"""Market performance measures, computed from the logged trades and events."""

from __future__ import annotations

import math

from agentworld_lab.market.double_auction import DoubleAuction
from agentworld_lab.market.induced import Equilibrium


def double_auction_measures(m: DoubleAuction, eq: Equilibrium) -> dict:
    periods = m.cfg.periods
    per_period = []
    for p in range(periods):
        trades = [t for t in m.trades if t.period == p]
        surplus = sum(t.surplus for t in trades)
        prices = [t.price for t in trades]
        rmsd = (math.sqrt(sum((x - eq.price_mid) ** 2 for x in prices) / len(prices))
                if prices else None)
        per_period.append({
            "period": p,
            "trades": len(trades),
            "surplus": surplus,
            "efficiency": surplus / eq.max_surplus if eq.max_surplus else None,
            "mean_price": sum(prices) / len(prices) if prices else None,
            "price_rmsd": rmsd,
            # Smith's alpha: RMS deviation from equilibrium as % of equilibrium price.
            "smith_alpha": 100 * rmsd / eq.price_mid if rmsd is not None and eq.price_mid else None,
            "losing_trades": sum(1 for t in trades if t.price > t.value or t.price < t.cost),
        })
    events = m.events
    submitted = [e for e in events if e.kind in ("bid", "ask")]
    effs = [r["efficiency"] for r in per_period if r["efficiency"] is not None]
    return {
        "eq_quantity": eq.quantity,
        "eq_price_low": eq.price_low,
        "eq_price_high": eq.price_high,
        "max_surplus_per_period": eq.max_surplus,
        "efficiency_mean": sum(effs) / len(effs) if effs else None,
        "trades_total": len(m.trades),
        "smith_alpha_last_period": per_period[-1]["smith_alpha"] if per_period else None,
        "losing_trades": sum(r["losing_trades"] for r in per_period),
        "orders_submitted": len(submitted),
        "orders_rejected": sum(1 for e in submitted if e.status == "rejected"),
        "passes": sum(1 for e in events if e.kind == "pass"),
        "per_period": per_period,
    }
