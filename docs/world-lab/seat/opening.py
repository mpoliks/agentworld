"""J5 synthetic observation boundary. No archives, sessions or model calls."""
from copy import deepcopy
from journal import must_fail
from serve import Sandbox


def preview(world, name):
    """For fixture diagnostics only. A preview grants no right to submit."""
    return deepcopy(world).view(name)


class Opening:
    def __init__(self, world, name):
        self._world = world
        self._day = world.day
        self._name = name
        self._text = world.view(name)

    def read(self):
        return self._text

    def check_turn(self, world, name, *, replay):
        if world is not self._world or replay or name != self._name or world.day != self._day:
            raise ValueError('replay, wrong seat or stale day')


if __name__ == '__main__':
    w = Sandbox(55001, people=8)
    name, other = list(w.people)[:2]
    p = w.people[name]
    p.memory = 'fixture_note'
    p.news.append('fixture_notice')
    p.mail.append('fixture_letter')
    rng = w.rng.getstate()
    first = preview(w,name)
    assert first == preview(w,name)
    assert p.mail == ['fixture_letter'] and p.news == ['fixture_notice']
    assert w.rng.getstate() == rng
    a,b = deepcopy(w),deepcopy(w)
    opened = Opening(a,name)
    assert first == opened.read() == opened.read() == b.view(name)
    assert not a.people[name].mail and not a.people[name].news
    second = a.view(name)
    for marker in ('fixture_letter','fixture_notice'):
        assert marker in first and marker not in second
    assert 'fixture_note' in first and 'fixture_note' in second
    assert opened.read() == first
    opened.check_turn(a,name,replay=False)
    must_fail(lambda: opened.check_turn(a,name,replay=True))
    must_fail(lambda: opened.check_turn(b,name,replay=False))
    must_fail(lambda: opened.check_turn(a,other,replay=False))
    a.end_day()
    must_fail(lambda: opened.check_turn(a,name,replay=False))
    print('J5 synthetic observation checks passed')
