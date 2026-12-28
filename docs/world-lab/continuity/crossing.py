"""Post hoc timing and initial stock sensitivity of the C2 reversal."""
from reentry import process, np
_, _, p, r = process(3, 1, 0)
v = np.zeros_like(r)
starts = [0,5,10,15]
for t in range(1,1001):
    v = r + p@v
    dif = (v[2]-v[0]).mean(axis=1)
    if t>1 and (np.sign(dif[starts])!=np.sign(last[starts])).any():
        print('sign change at', t, 'for initial stocks', [i for i,j in enumerate(starts)
              if np.sign(dif[j])!=np.sign(last[j])])
    if t in (64,128,512,1000):
        print(t,'gain pp by starting stock',np.round(100*dif[starts]/t,6))
    last=dif
