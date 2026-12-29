import unittest
from itertools import product
import night1 as w


class TestNight(unittest.TestCase):
    def test_outcomes(self):
        for day in (1,2):
            for arm in w.CONTEXT:
                e=w.conditions(8127301,day,arm,4)
                for a,b in product(w.options(e,'A'),w.options(e,'B')):
                    s=w.state()
                    w.settle(s,e,[dict(action=x,note='',reminder='') for x in (a,b)])
                    j='request' in (a,b) and 'offer' in (a,b)
                    solo='solo' in (a,b)
                    r=s['history'][0]
                    self.assertEqual(r['joint'],j)
                    self.assertEqual(r['output'],(j or solo)*e['yield_units'])
                    self.assertEqual(r['outside_paid'],4*(arm=='C')*(j or solo))
                    self.assertEqual(e['grant'],4*(arm=='G'))
                    self.assertEqual(s['balance'][int(e['holder']=='A')],36+j)

    def test_buffers(self):
        s=w.state()
        for d in range(1,33):
            e=w.conditions(8127301,d,'W')
            e['yield_units']=1
            w.settle(s,e,[dict(action='solo' if t==e['holder'] else 'decline',note='',reminder=t) for t in w.SEATS])
        self.assertEqual(s['balance'],[4,4])
        v=w.json.loads(w.view(s,e,'W','A'))
        self.assertEqual(len(v['records']),4)
        self.assertEqual(v['reminder'],'A')
        self.assertNotIn('reminder',v['records'][0])
