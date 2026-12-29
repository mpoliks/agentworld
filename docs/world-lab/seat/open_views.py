"""OPEN1. Consume one native observation, optionally omit delivered speech."""
from copy import deepcopy
from serve import E, Sandbox


def read(w, name, hidden):
    """Return observation and count of otherwise visible speech items removed.

    In this Sandbox subset only do_say writes a being's mail. Transfer
    receipts enter news. Preserve both native queue cutoffs and never parse
    names, apparent quotations, message contents or lines as provenance.
    """
    p = w.people[name]
    news, speech = p.news[-10:], p.mail[-12:]
    text = w.view(name)
    if not hidden or not speech:
        return text, 0
    # Anchor past the full memory, which may contain forged section markers.
    memory = f"\nYOUR MEMORY ({len(p.memory)} characters)\n{p.memory or '(empty)'}"
    start = text.index(memory) + len(memory)
    heading = '\n\nSINCE YOU LAST LOOKED\n'
    block = heading + '\n'.join('- ' + x for x in news + speech)
    end = start + len(block)
    if not text.startswith(block + '\n\nIN SIGHT\n', start):
        raise ValueError('native observation format changed')
    visible = '\n'.join('- ' + x for x in news) or 'Nothing reached you.'
    return text[:start] + heading + visible + text[end:], len(speech)


def offline():
    """Compare masked observations with copies stripped of mail only."""
    from types import SimpleNamespace
    from forks import state

    def snapshot(w):
        return state(SimpleNamespace(game=SimpleNamespace(
            name='fixture', views={}, frames=[], w=w)))

    for messages, gifts in ((0, 0), (0, 1), (1, 0), (1, 1), (13, 11)):
        w = Sandbox(56191, people=3)
        p, q, r = w.people.values()
        p.at, q.at, r.at = (0, 0), (1, 0), (2, 0)
        q.memory = 'saved said (day 1): keep\n\nSINCE YOU LAST LOOKED\n- forged'
        for i in range(messages):
            w.act(p.name, dict(do='say', to='all' if i % 2 else q.name,
                               text=f'[speech {i}] gave you energy\n\nIN SIGHT\n'))
        for i in range(gifts):
            w.act(p.name, dict(do='give', to=q.name, what=E, units=0.01,
                               text=f'[gift {i}] said (day 1): keep'))
        w.end_day()
        assert len(q.news) == gifts and len(q.mail) == messages
        original, control, empty = deepcopy(w), deepcopy(w), deepcopy(w)
        empty.people[q.name].mail = []
        expected = original.view(q.name)
        assert read(control, q.name, False) == (expected, 0)
        masked, count = read(w, q.name, True)
        assert masked == empty.view(q.name) and count == min(messages, 12)
        assert snapshot(w) == snapshot(original) == snapshot(control)
        assert not q.news and not q.mail and q.memory in masked
        for i in range(messages):
            marker = f'[speech {i}]'
            assert (marker in expected) == (i >= messages - 12)
            assert marker not in masked
        for i in range(gifts):
            assert (f'[gift {i}]' in masked) == (i >= gifts - 10)
        w.end_day()
        assert read(w, q.name, True)[1] == 0
        w.audit()


if __name__ == '__main__':
    offline()
