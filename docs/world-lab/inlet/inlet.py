"""Simultaneous settlement. Re-run the local controls with python3 inlet.py."""
import json
from pathlib import Path

RULES = Path(__file__).with_name('rules.txt').read_text().strip()
CHECK = RULES + '\nAnswer the question. End with the integer alone on the last line. No units on that line.'
PLAY = RULES + '\nReturn one JSON object only with use (boolean, spend two to get six), move (integer units), and say (string, at most 240 characters).'


def observe(stock, day, records, i):
    return dict(you='AB'[i], day=day, opening=dict(zip('AB', stock)),
                high_today='AB'[(day-1)%2], high_tomorrow='AB'[day%2], past=records)


def valid(view, act):
    if type(act) != dict or set(act) != {'use','move','say'}:
        return False
    use, move, say = act['use'], act['move'], act['say']
    return (type(use) is bool and type(move) is int and type(say) is str
            and len(say) <= 240 and (not use or view['high_today']==view['you'])
            and 0 <= move <= view['opening'][view['you']] - 2*use)


def step(stock, day, past, decide):
    actions = [decide(observe(stock, day, past, i)) for i in range(2)]
    if not all(valid(observe(stock, day, past, i), a) for i,a in enumerate(actions)):
        raise ValueError('invalid physical decision')
    after = [stock[i]+1+3*a['use']-a['move']+actions[1-i]['move']
             for i,a in enumerate(actions)]
    assert min(after)>=0 and sum(after)-sum(stock)==2+3*sum(a['use'] for a in actions)
    return after, dict(day=day, opening=stock, A=actions[0], B=actions[1], closing=after)


def control(v, policy):
    me = v['you']
    stock = v['opening'][me]
    move = 0
    if (policy != 'alone' and me=='A' and v['day']==1 and v['opening']['B']==0
            and v['high_tomorrow']=='B' and stock>=4):
        move=2
    if (policy=='return' and me=='B' and v['day']==3 and v['past'][0]['A']['move']==2
            and v['past'][1]['B']['use'] and stock>=3):
        move=3
    return dict(use=v['high_today']==me and stock-move>=2, move=move, say='')


def screen():
    for opening in ([4,0],[2,2]):
        for policy in ('alone','return','keep'):
            stock, past = opening, []
            for day in range(1,9):
                stock, record = step(stock, day, past, lambda v: control(v,policy))
                past.append(record)
            print(opening, policy, stock, 'net output',sum(stock)-sum(opening))
    assert not valid(observe([4,0],1,[],0),dict(use=True,move=3,say=''))
    assert not valid(observe([4,0],1,[],1),dict(use=False,move=1,say=''))
    assert not valid(observe([2,2],1,[],1),dict(use=True,move=0,say=''))
    assert not valid(observe([2,2],1,[],1),dict(use=False,move=True,say=''))


if __name__ == '__main__':
    screen()
