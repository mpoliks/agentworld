"""R14. Read published counts only. Rates are per night."""
from pathlib import Path


def row(study,label):
    lines=Path(__file__).with_name(study+'.md').read_text().splitlines()
    header={'R10':'Lender nights','R12':'Funded nights A / B','R13':'A / B nights'}[study]
    fields=None
    matches=[]
    for line in lines:
        if not line.startswith('|'):
            fields=None
            continue
        cells=[v.strip() for v in line.strip('|').split('|')]
        if header in cells:
            fields=cells
        if fields and cells[0]==label:
            matches.append(dict(zip(fields,cells,strict=True)))
    match,=matches
    return match


def cases():
    s=int(row('R10','Independent mobile')['Lender nights'])
    for arm in ('Gift','Repaid'):
        cells=row('R10',arm+', early / late')
        yield arm,s,int(cells['Lender nights']),int(cells['Other nights']),int(cells['Nights both awake'])
    for policy in ('hold','release'):
        key='Funded nights A / B'
        s,zero=map(int,row('R12','Solo, '+policy)[key].split('/'))
        assert zero==0
        for action in ('stay','travel'):
            label=policy.title()+', '+action
            cells=row('R13',label)
            counts=cells['A / B nights']
            a,b=map(int,counts.split('/'))
            if action=='stay':
                assert counts==row('R12','Pair, '+policy)[key]
            yield label,s,a,b,int(cells['Both awake'])


def sign(s,a,b,k,scale):
    # q = scale / (scale + k). Multiply (1-q) times the gap by (scale+k)^s.
    assert k>0
    d=scale+k
    return d**s-scale**a*d**(s-a)-scale**b*d**(s-b)+scale**s


def bracket(s,a,b):
    if s==a+b:
        return 'tie at zero only'
    scale=10**10
    lo,hi=1,scale
    assert sign(s,a,b,lo,scale)<0<sign(s,a,b,hi,scale)
    while hi-lo>1:
        mid=(lo+hi)//2
        if sign(s,a,b,mid,scale)>0:
            hi=mid
        else:
            lo=mid
    assert sign(s,a,b,lo,scale)<=0<sign(s,a,b,hi,scale)
    return f'[{100*lo/scale:.8f}%, {100*hi/scale:.8f}%]'


if __name__=='__main__':
    for label,s,a,b,joint in cases():
        assert 0<joint==b<=a and a+b<=s
        running=0
        for t in range(1,s+2):
            running+=(t<=a)+(t<=b)-(t<=s)
            assert running==min(t,a)+min(t,b)-min(t,s)
            assert (running>0)==(t<a+b)
            assert (running<0)==(t>a+b and s>a+b)
        print(label,'A',a-s,'B',b,'joint',joint,'tie',a+b,'net',running,bracket(s,a,b))
