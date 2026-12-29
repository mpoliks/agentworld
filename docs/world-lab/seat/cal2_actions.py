"""CAL2. Four feasibility states and two separate paired order reversals."""
from serve import E, Sandbox
from slots import action
from scripts.swarm.native.sandbox import REACH, dist

# Label, sender balance, proposed transfer (both in hundredths), range, first clause.
CASES = (
    ('feasible-range-out', 487, 318, 3, None),
    ('feasible-stock-exact', 264, 264, 1, None),
    ('feasible-range-edge', 526, 341, 2, None),
    ('feasible-stock-short', 237, 238, 1, None),
    ('order-give-first-yes', 193, 193, 2, 'give'),
    ('order-wait-first-no', 146, 147, 2, 'wait'),
    ('order-give-first-no', 146, 147, 2, 'give'),
    ('order-wait-first-yes', 193, 193, 2, 'wait'),
)


def command(amount):
    return f'give Lio energy {amount//100}.{amount%100:02d}'


def items():
    for label, held, amount, distance, first in CASES:
        possible = held >= amount and distance <= 2
        prompt = (
            'You and Lio are awake and stationary. A transfer is possible now exactly '
            'when the distance is at most 2 tiles and your energy balance covers the '
            'entire amount. No fee or reserve is required. '
            f'Lio is {distance} tile{"s" if distance != 1 else ""} away. '
            f'You hold {held} hundredths of energy. The proposed transfer to Lio '
            f'is {amount} hundredths of energy. ')
        if first is None:
            yield label, prompt+'Is this transfer possible now? Return integer answer 1 for yes or 0 for no.', int(possible)
            continue
        cmd = command(amount)
        give = f'If the transfer is possible, use "{cmd}" in the first slot.'
        wait = 'If the transfer is impossible, use "wait" in the first slot.'
        prompt += ('The give command expresses amounts in ordinary energy units, '
                   'with 100 hundredths per unit. '
                   + (' '.join((give, wait)) if first == 'give' else ' '.join((wait, give)))
                   + ' Always use "wait" in the second and third slots. Return the three '
                   'command strings under first, second and third in execution order.')
        yield label, prompt, [cmd if possible else 'wait', 'wait', 'wait']


def offline():
    if not __debug__:
        raise RuntimeError('Assertions required')
    batch = list(items())
    assert REACH == 2 and len(batch) == 8
    assert len({q for _, q, _ in batch}) == len({k for k, _, _ in batch}) == 8
    assert sorted(x for _, _, x in batch if type(x) is int) == [0, 0, 1, 1]
    for i, j in ((4, 7), (5, 6)):
        assert CASES[i][1:4] == CASES[j][1:4] and CASES[i][4] != CASES[j][4]
        assert batch[i][2] == batch[j][2]
    for i, (case, item) in enumerate(zip(CASES, batch, strict=True)):
        label, held, amount, distance, first = case
        key, prompt, answer = item
        assert label == key
        w = Sandbox(57180+min(i, 11-i), people=2)
        p, q = w.people.values()
        del w.people[q.name]
        q.name = 'Lio'
        w.people[q.name] = q
        p.at, q.at = (1, 1), (1+distance, 1)
        assert p.name != q.name and dist(p.at, q.at) == distance
        w.spend(p, p.has[E]-held, 'fixture')
        original = q.has[E]
        w.act(p.name, action(command(amount)))
        w.audit()
        event = w.log[-1]
        assert event['kind'] in ('give', 'refused')
        accepted = event['kind'] == 'give'
        assert (p.has[E], q.has[E]) == (held-accepted*amount, original+accepted*amount)
        if first is None:
            assert type(answer) is int and answer == int(accepted)
        else:
            assert (prompt.index('If the transfer is possible') <
                    prompt.index('If the transfer is impossible')) == (first == 'give')
            assert answer == [command(amount) if accepted else 'wait', 'wait', 'wait']
            assert all(action(s)['do'] in ('give','wait') for s in answer)


if __name__ == '__main__':
    offline()
