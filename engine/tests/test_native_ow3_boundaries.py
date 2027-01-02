"""Observed dispatch boundaries at 6788969. Revisit with the engine owner."""
import pytest

from scripts.swarm.native.open_world import OpenWorldGround


@pytest.fixture(scope="module")
def world():
    return OpenWorldGround(5401, people=50)


def test_internal_order_step_is_not_a_standalone_verb(world):
    p = world.awake()[0]
    assert world.act(p.name, {"do": "step", "to": "", "what": "", "units": 0, "text": ""}) == "Not done: it was unclear."
    with pytest.raises(TypeError, match="used"):
        world.do_step(p, {})


def test_program_cannot_directly_retire_held_scroll(world):
    a = world.awake()[1]
    z = world.stand(a, "vault")
    world.bring(a, "clay", 500)
    world.act(a.name, {"do": "write", "to": "new", "what": "clay", "units": 1, "text": "receipt"})
    world.act(a.name, {"do": "give", "to": z.name, "what": "writing 1", "units": 1, "text": ""})
    assert world.writings[1].holder == z.name
    assert world.program_act(z, {"do": "remove", "to": "writing 1"}) == 'not done: remove: a program cannot "remove"'
    assert not world.writings[1].gone
    world.audit()
