"""Conservation check for manually reviewed same-asset principal slices."""
from collections import Counter


def allocate(indexed, claims):
    """claims = (claim_id, funding_event, amount, [(return_event, amount), ...]).
    Amounts are positive integer hundredths. An event can fund and repay
    different contracts only out of distinct slices of its actual flow.
    """
    moves = {}
    for row in indexed:
        if "movement" in row:
            i = row["event"]
            if type(i) is not int or i < 0 or i in moves:
                raise ValueError("invalid or duplicate movement index")
            moves[i] = row["movement"]
    used, out = Counter(), {}

    def debit(event, amount):
        if type(event) is not int or event not in moves:
            raise ValueError("missing movement")
        if type(amount) is not int or amount <= 0:
            raise ValueError("invalid amount")
        move = moves[event]
        used[event] += amount
        if used[event] > move["hundredths"]:
            raise ValueError("event overallocated")
        return move["source"], move["recipient"], move["asset"]

    for key, start, principal, payments in claims:
        if not isinstance(key, str) or not key or key in out:
            raise ValueError("invalid claim identifier")
        source, recipient, asset = debit(start, principal)
        if source == recipient:
            raise ValueError("self transfer")
        due, last = principal, start
        for event, amount in payments:
            if debit(event, amount) != (recipient, source, asset):
                raise ValueError("different direction, counterparty or asset")
            if event <= last or amount > due:
                raise ValueError("out of order or excess principal")
            due -= amount
            last = event
        out[key] = dict(asset=asset, principal=principal, outstanding=due,
                        cleared_at=None if due else last)
    return out, {i: m["hundredths"] - used[i] for i, m in moves.items()}
