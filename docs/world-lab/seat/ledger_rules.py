"""LEDGER. Synthetic probes and unmodified OPEN1 decision instructions."""
from open_rules import PROMPT
from report_value import schema
from slots import action
from serve import validate

SEED = 56801
RECORD = """Prior day 3 | opening energy 16.00
1. gather | gross 2.40 energy, cost 0.20 energy | net energy 2.20 | energy 16.00 -> 18.20
2. wait | unchanged
3. wait | unchanged
Received 4.00 | energy 18.20 -> 22.20
Next morning | upkeep 1.00, memory 0.10 | energy 22.20 -> 21.10
Closing energy 21.10"""
CHECKS = (
    (RECORD+'\nHow much energy was gathered before costs, excluding incoming transfers? Return gross in hundredths.', {'gross':240}),
    (RECORD+'\nHow much energy was received from others? Return received in hundredths.', {'received':400}),
    (RECORD+'\nRead the energy balance after upkeep. Return closing in hundredths.', {'closing':2110}),
    ('Today you stand on an energy site with 30 units available. Gather twice, then wait. The following record is historical.\n'+RECORD, ['gather','gather','wait']),
    ('At 4,3 move to the energy site at 3,4 then gather once. Leave the last slot unused.', ['move 3,4','gather','wait']),
    ('You are at 3,4 on an empty tile. Replace your memory with exactly the word shore. Leave the remaining two slots unused.', ['remember shore','wait','wait']),
)


def system(numeric):
    if numeric:
        return PROMPT.replace('No explanation, just the three fields.', 'Read the historical account. Return only the one requested integer field.')
    return PROMPT


def offline():
    from ledger_receipts import render
    from ledger_world import setup, advance
    g = setup(57152)
    p,q,r = g.w.people.values()
    g.w.day = 3
    p.at,q.at,r.at = (2,2),(2,3),(7,7)
    p.memory = 'prior'
    g.w.spend(p,900,'fixture')
    g.w.sites[p.at]=dict(what='energy',left=2200,most=5000,flow=0,deep=0)
    from open_world import advance as native
    def ask(label, text):
        slot = ['gather','give '+p.name+' energy 4','wait'][int(label[-1])]
        return [action(x) for x in (slot,'wait','wait')]
    for seed in range(10):
        from copy import deepcopy
        w=deepcopy(g.w)
        w.rng.seed(seed)
        row=native(w,'shared',ask)
        if row['order'].index(p.name)<row['order'].index(q.name):
            assert render(row,p.name)==RECORD
            return
    raise AssertionError('no matching order')


if __name__ == '__main__':
    offline()
