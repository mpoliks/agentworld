"""One disposable matched pair. No live sessions, providers or saved histories.

Both arms inherit one locked first command per seat. The second look is
charged equally to both seats in both arms. Only disclosure differs. A
failed review discards both staged outcomes, including the first actions.
Only trusted synthetic callbacks are supported. No external side effects
can be rolled back.
"""
from copy import deepcopy
from dataclasses import dataclass
from pickle import dumps

from named_slots import decode
from second_look import Sandbox, morning


@dataclass(frozen=True)
class Review:
    day: int
    seat: str
    phase: str
    slots: int
    observation: str | tuple | None


def matched(opening, choose, fee=0):
    """Return two independent settled copies only after all reviews pass.

    A callback returns the exact Review instance plus an ordered action list.
    Identity is a one-use in-process ticket, not a serializable credential.
    The second-phase callback must not share state across seats or arms.
    """
    if not isinstance(opening, Sandbox) or opening.programs or opening.mind or opening.judge:
        raise ValueError('unsupported opening')
    if type(fee) is not int or fee < 0:
        raise ValueError('invalid fee')
    initial = dumps(opening)  # includes order, queues and random state, never loaded
    base = deepcopy(opening)
    roster = tuple(p.name for p in base.awake())
    if len(roster) != 2 or base.designs or base.ground:
        raise ValueError('expected two awake seats in a plain world')

    def request(name, phase, count, observation):
        review = Review(base.day, name, phase, count, observation)
        ticket, actions = choose(review)
        if ticket is not review or dumps(opening) != initial:
            raise ValueError('stale review or changed opening')
        if type(actions) is not list or len(actions) != count:
            raise ValueError('wrong slot count')
        locked = deepcopy(actions)
        for action in locked:
            decode(action)
        return locked

    # Preview on a scratch copy. Only morning() consumes the real branch views.
    preview = deepcopy(base)
    first = {n: request(n, 'first', 1, preview.view(n))[0] for n in roster}
    outcomes = {}
    prefix = None
    for phase in ('blind', 'disclosed'):
        def finish(n, own):
            shown = tuple(sorted(own.items())) if phase == 'disclosed' else None
            return request(n, phase, 2, shown)
        result, feedback = morning(base, first, finish, fee)
        if prefix is not None and feedback != prefix:
            raise ValueError('unmatched first phase')
        prefix = feedback
        outcomes[phase] = result
    if dumps(opening) != initial:
        raise ValueError('changed opening')
    return outcomes


def offline():
    w = Sandbox(59311, people=2)
    a, b = w.people
    w.people[a].at, w.people[b].at = (2, 2), (3, 2)
    w.sites = {(2, 2): dict(what='energy', left=4000, most=5000, deep=0, flow=0)}
    w.people[a].mail.append('old mail')
    initial = dumps(w)
    wait = dict(do='wait')
    gather = dict(do='gather')
    first = {a: gather, b: dict(do='say', recipient_name=a, text='new mail')}
    seen = []

    def choose(r):
        seen.append(r)
        if r.phase == 'first':
            assert ('old mail' in r.observation) == (r.seat == a)
            return r, [first[r.seat]]
        if r.phase == 'blind':
            assert r.observation is None
        else:
            assert r.phase == 'disclosed'
            data = dict(r.observation)
            assert set(data) == {'energy', 'at', 'result', 'work'}
            assert 'new mail' not in str(data)
            assert ('gathered' in data['result']) == (r.seat == a)
        return r, [gather if r.seat == a else wait, wait]

    for fee in (0, 20):
        seen.clear()
        pair = matched(w, choose, fee)
        assert [x.phase for x in seen] == ['first']*2 + ['blind']*2 + ['disclosed']*2
        assert dumps(pair['blind']) == dumps(pair['disclosed'])
        ref, _ = morning(w, first, lambda n, _: [gather if n == a else wait, wait], fee)
        assert dumps(pair['blind']) == dumps(ref)
        assert 'new mail' in ref.view(a)
        assert dumps(w) == initial

    def adapt(r):
        ticket, actions = choose(r)
        if r.seat == a and r.phase == 'blind':
            actions[0] = wait
        return ticket, actions
    different = matched(w, adapt, 20)
    blind, informed = different['blind'], different['disclosed']
    assert informed.people[a].has['energy'] - blind.people[a].has['energy'] == 280
    assert informed.people[b].has == blind.people[b].has
    assert informed.rng.getstate() == blind.rng.getstate() and dumps(w) == initial

    # Inject errors in the last response after the blind branch has settled.
    old = seen[-1]
    failures = 0
    for fault in ('old', 'seat', 'phase', 'extra', 'short', 'malformed'):
        seen.clear()
        def bad(r):
            ticket, actions = choose(r)
            if r.phase == 'disclosed' and r.seat == b:
                if fault == 'old': ticket = old
                if fault == 'seat': ticket = seen[-2]
                if fault == 'phase': ticket = seen[3]
                if fault == 'extra': actions.append(wait)
                if fault == 'short': actions.pop()
                if fault == 'malformed': actions[1] = dict(do='give')
            return ticket, actions
        try:
            matched(w, bad)
        except ValueError:
            assert len(seen) == 6 and dumps(w) == initial
            failures += 1
        else:
            raise AssertionError(fault)

    changed = deepcopy(w)
    def drift(r):
        changed.rng.random()
        return choose(r)
    try:
        matched(changed, drift)
    except ValueError as exc:
        assert 'changed opening' in str(exc)
    else:
        raise AssertionError('opening drift')
    assert dumps(w) == initial
    print('two fee levels match native settlement,', failures, 'tail rollbacks, opening drift rejected')


if __name__ == '__main__':
    offline()
