import pytest

from agentworld_lab.ledger import WORLD, InsufficientFunds, Ledger, Leg


def test_assets_sum_to_zero_and_balances_move():
    led = Ledger()
    led.endow("a", "cash", 100)
    led.transact([Leg("a", "b", "cash", 30, "exchange"), Leg(WORLD + "p", "a", "good", 1, "production")])
    assert led.balance("a", "cash") == 70
    assert led.balance("b", "cash") == 30
    assert led.total("cash") == 0
    assert led.total("good") == 0


def test_overdraft_is_atomic():
    led = Ledger()
    led.endow("a", "cash", 10)
    with pytest.raises(InsufficientFunds):
        led.transact([Leg("a", "b", "cash", 5, "x"), Leg("a", "c", "cash", 6, "x")])
    assert led.balance("a", "cash") == 10
    assert led.balance("b", "cash") == 0
    assert len(led.postings) == 1  # only the endowment


@pytest.mark.parametrize("qty", [0, -1])
def test_non_positive_quantity_rejected(qty):
    with pytest.raises(ValueError):
        Ledger().transact([Leg(WORLD + "x", "a", "cash", qty, "x")])
