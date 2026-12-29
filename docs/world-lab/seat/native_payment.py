"""Fixed records only. Never invoke run_programs, boxed, or end_day."""
from serve import Sandbox, E
from scripts.swarm.native.sandbox import Program, PLACE, RUN


def command(verb, target, amount=100):
    return dict(do=verb,to=target.name,what=E,units=amount/100)


def case(mode, fuel=45, available=500, revoke=False):
    if mode not in ('direct','relay','verified'):
        raise ValueError(mode)
    initial = PLACE+fuel+available
    w = Sandbox(56100, people=2, energy=initial)
    payer, payee = w.people.values()
    payee.at = payer.at
    if mode!='direct':
        z = Program(1,payer.at,payer.name,'','inert',1)
        w.programs[1] = z
        w.spend(payer,PLACE,'placing a program')
        w.do_give(payer,command('give',z,fuel))
        w.do_let(payer,command('let',z))
        assert payer.has[E]==available and z.has[E]==fuel
    w.audit()
    rows = []
    pending = False
    for day in (1,2,3):
        w.day = day
        w.morning()
        due = day<=2 and not (revoke and day>=2)
        before = payer.has[E]
        if mode=='direct':
            if due:
                w.do_give(payer,command('give',payee))
        else:
            if day==2 and revoke:
                w.do_let(payer,command('let',z,0))
            if z.has[E]>=RUN:
                w.spend(z,RUN,'running programs')
                if mode=='verified' and pending:
                    result = w.program_act(z,command('give',payee))
                    assert result.startswith('give:')
                pending = False
                if due:
                    result = w.program_act(z,command('take',payer))
                    pending = result.startswith('take:')
                    assert before-payer.has[E]==100*pending
                    if mode=='relay':
                        w.program_act(z,command('give',payee))
                if (day==1 and available>=100) or (day==2 and revoke):
                    old = payer.has[E]
                    assert w.program_act(z,command('take',payer,1)).startswith('not done:')
                    assert payer.has[E]==old
        w.audit()
        rows.append((before-payer.has[E],payee.has[E]-initial,
                     0 if mode=='direct' else z.has[E],w.used[E]))
    return rows


if __name__=='__main__':
    assert (PLACE,RUN)==(100,15)
    for fuel in (105,114,115,120):
        # Only the first payment is due in this boundary control.
        relay = case('relay',fuel,0,True)
        safe = case('verified',fuel,0,True)
        paid = 100 if fuel>=115 else 0
        assert relay[0]==(0,paid,fuel-RUN-paid,PLACE+RUN)
        assert all(r[:2]==(0,0) for r in safe)
        print(fuel,relay[0],safe[0])
    for stop in (False,True):
        for mode in ('direct','relay','verified'):
            rows = case(mode,revoke=stop)
            last = 100 if stop else 200
            assert [r[0] for r in rows]==[100,last-100,0]
            assert [r[1] for r in rows]==([0,100,last] if mode=='verified' else [100,last,last])
            assert rows[-1][2:]==(0,0 if mode=='direct' else 145)
            print(stop,mode,rows)
