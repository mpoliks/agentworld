"""Post hoc sensitivity. Reweight only the existing four physical outcomes."""
from feedback_value import STATES,TAILS,settle,Fraction

def check():
    cells={(s,t):settle((180,80),s,t,0) for s in STATES for t in TAILS}
    for i in range(101):
        q=Fraction(i,100)
        weights={s:(q if s[0] else 1-q)/2 for s in STATES}
        def value(t,group):
            return sum(weights[s]*cells[s,t][1][0] for s in group)
        def best(group):
            return max(value(t,group) for t in TAILS)
        keys={cells[s,'WW'][0] for s in STATES}
        blind=best(STATES)
        own=sum(best([s for s in STATES if cells[s,'WW'][0]==k]) for k in keys)
        perfect=sum(best([s]) for s in STATES)
        assert own-blind==max(0,18-45*q)-max(0,18-72*q)
        assert perfect-blind==18*(1-q)-max(0,18-72*q)
        if i in (0,25,40,50,100): print(q,own-blind,perfect-blind)
if __name__=='__main__': check()
