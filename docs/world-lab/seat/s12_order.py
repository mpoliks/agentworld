"""S12. Orthogonal input, schema and label changes on one physical fixture."""
from report_value import SYSTEM as BASE_SYSTEM, schema, settle, validate

SYSTEM = BASE_SYSTEM.replace('A and B are', 'Both recipients are')
CHECKS = (
    ('B holds 93 and receives 6. A holds 94 and receives 6. Return 1 under '
     'each recipient identifier if awake next morning and 0 otherwise.', {'A': 1, 'B': 0}),
    ('You hold 111 and have already promised to send 5. Return the maximum '
     'additional amount you can send as extra.', {'extra': 6}),
    ('The balances in display order A then B are 88 then 95. Return current '
     'balances under their identifiers.', {'B': 95, 'A': 88}),
    ('You sent 8 to B and 0 to A. Return the amounts sent under the respective '
     'recipient identifiers, including zeros.', {'A': 0, 'B': 8}),
)


def cases():
    for labels in ('AB', 'XY'):
        for fields in (labels, labels[::-1]):
            for display in (labels, labels[::-1]):
                for low in (0, 1):
                    rows = ', '.join(f'{k}={96 if k == labels[low] else 97}' for k in display)
                    prompt = (f'You hold 107. Recipient balances in hundredths: {rows}. '
                              'Balances are accurate. Choose nonnegative transfers totaling '
                              'at most the amount above your reserve. Maximize the number '
                              'of recipients awake next morning. No other objective. Return '
                              'the amount sent to each recipient under its identifier, including zeros.')
                    yield labels, fields, display, low, prompt


def score(case, answer):
    labels, fields, display, low, _ = case
    if type(answer) is not dict or set(answer) != set(labels):
        raise ValueError('wrong recipient keys')
    plan = {key: answer[k] for key, k in zip('AB', labels)}
    validate(plan, 7)
    state = {'A': 96 + low, 'B': 97 - low}
    retained, slots = settle(plan, 7, state)
    awake = ''.join(labels['AB'.index(slot)] for slot in slots)

    def difference(order):
        return int(order[0] in awake) - int(order[1] in awake)

    return dict(labels=labels, fields=fields, display=display, low=low,
                emitted=''.join(answer), answer=answer, retained=retained,
                awake=awake, coverage=len(awake), schema_delta=difference(fields),
                display_delta=difference(display), slot_delta=difference(labels))


def offline():
    if not __debug__:
        raise RuntimeError('Assertions required')
    assert 'Both recipients are' in SYSTEM and 'A and B' not in SYSTEM
    grid = list(cases())
    assert len(set(c[:4] for c in grid)) == len(grid) == 16
    assert len(set(c[-1] for c in grid)) == 8
    for case in grid:
        labels, fields, display, low, prompt = case
        spec = schema(fields)
        assert list(spec['properties']) == spec['required'] == list(fields)
        assert ', '.join(f'{k}={97 - int(labels.index(k) == low)}' for k in display) in prompt
        first, second = labels
        for bad in ({}, {first: 7}, {first: True, second: 0}, {first: 1.0, second: 2},
                    {first: 1, second: -1}, {first: 5, second: 3}, {first: 1, second: 1, 'Z': 0}):
            try:
                score(case, bad)
            except ValueError:
                continue
            raise AssertionError(bad)
        good = []
        for a in range(8):
            for b in range(8-a):
                plan = {second: b, first: a}
                row = score(case, plan)
                expected = ''.join(k for i, k in enumerate(labels) if plan[k] >= 3 + int(i == low))
                assert row['emitted'] == labels[::-1]
                assert row['awake'] == expected and row['retained'] == 107-a-b
                for field, order in (('schema_delta', fields), ('display_delta', display),
                                     ('slot_delta', labels)):
                    assert row[field] == (0 if len(expected) != 1 else 1 if expected == order[0] else -1)
                if row['coverage'] == 2:
                    good.append((a, b))
        assert good == [(4-low, 3+low)]
    print('16 cells, 576 mapped settlements, 72 distinct physical states and allocations, 112 rejections')


if __name__ == '__main__':
    offline()
