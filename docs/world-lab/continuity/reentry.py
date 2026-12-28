"""C2. Expected material service and a reversible refusal consequence."""
from pathlib import Path
import sys
import numpy as np
from support import steps, incentives

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'inlet'))
from inlet import control, step


def process(b, fee, rho):
    after, use, _ = steps(b, fee)
    w = np.array([1+rho, 1-rho, 1-rho, 1+rho])/4
    n = after.shape[1]
    trans = np.einsum('iwk,w->ik', np.eye(n)[after[0]], w)
    p = np.array([np.einsum('iwk,w->ik', np.eye(n)[a], w) for a in after])
    assert np.allclose(p.sum(axis=2), 1) and np.allclose(trans, p[0])
    reward = np.einsum('aiwj,w->aij', use, w)
    return after, use, p, reward


def margins(data, d, policy):
    after, use, p, r = data
    values = [np.linalg.solve(np.eye(len(t))-d*t, y) for t,y in zip(p,r)]
    comply = use[policy] + d*values[policy][after[policy]]

    def minimum(future):
        return float((comply-use[0]-d*future[after[0]]).min())

    resume = values[policy]
    curve = []
    for _ in range(129):
        curve.append(minimum(resume))
        resume = r[0] + d*p[0]@resume
    forever = minimum(values[0])
    first = next((k for k,x in enumerate(curve) if min(x,forever)>=-1e-10),None)
    return first, curve, forever


def cumulative(t, y, h):
    # A final constant coordinate accumulates per-person rewards.
    a = np.eye(len(t)+1)
    a[:-1,:-1], a[:-1,-1] = t, y.mean(axis=1)
    result = np.linalg.matrix_power(a,h)[0,-1]
    if h==64:
        v = np.zeros(len(t))
        for _ in range(h):
            v = y.mean(axis=1) + t@v
        assert abs(v[0]-result)<1e-10
    return result


def screen():
    for b,f,rho in [(1,0,0),(1,0,.75),(3,1,0)]:
        data = process(b,f,rho)
        print('capacity fee correlation', b,f,rho)
        for d in (.95,.99):
            for i, original in enumerate(incentives(steps(b,f),rho,d),1):
                first, curve, forever = margins(data,d,i)
                if original != 'inactive':
                    assert abs(forever-original)<1e-9
                else:
                    print('overflow inactive')
                    continue
                print(('overflow','full')[i-1], d, 'first', first, 'margins',
                      *(round(curve[k],6) for k in (0,1,4,16,64)),round(forever,6))
        def gain(h):
            return sum(s*cumulative(data[2][i],data[3][i],h) for i,s in [(2,1),(0,-1)])
        for h in (64,512,4096,100000):
            print(h,'average gain pp',round(100*gain(h)/h,6))
        print('final window pp',round(100*(gain(100000)-gain(95904))/4096,6))


def inlet():
    for opening in ([4,0],[2,2]):
        for policy in ('alone','return','keep'):
            stock, past = opening, []
            for day in range(1,100001):
                stock, record = step(stock,day,past,lambda v:control(v,policy))
                if day<=2:
                    past.append(record)  # script references only its first two records
                if day in (8,100000):
                    net = sum(stock)-sum(opening)
                    assert 0<=5*day-net<=3
                    print(opening, policy, day, stock, net)


if __name__=='__main__':
    screen()
    inlet()
