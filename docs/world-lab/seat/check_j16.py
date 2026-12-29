"""Loopback integration fixture. No permanent server."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from urllib.parse import urlencode
import re
from integrated import service
from forks import state
from check_j9_reference import reference


def client(s,mode,plan,inherited=False,shorten=False):
    def submit(token=None,choice=None,status=200):
        c=HTTPConnection(s.host,timeout=4)
        if token is None:
            c.request('GET','/')
        else:
            c.request('POST','/',urlencode(dict(token=token,choice=choice)),
                      {'Origin':'http://'+s.host,'Content-Type':'application/x-www-form-urlencoded'})
        r=c.getresponse()
        html=r.read().decode()
        c.close()
        assert r.status==status and 'invented_private' not in html
        if status!=200:
            return
        assert html.count('Collector script')==6 and ('Manual fixture' in html or (plan=='delegate' and 'Delegated collector' in html)) and 'Local mock' in html
        if '<form' not in html:
            assert ('Scripted projection' in html)==(mode=='ok')
            assert ('One scripted comparison' in html)==(mode=='ok')
            settled='Day 5 settled' if inherited else 'Day 1 settled'
            assert (settled if mode=='ok' else 'No day committed') in html
            return
        return re.search('name="token" value="([^"]+)"',html)[1]
    try:
        start=submit()
        if inherited:
            old=start
            start=submit(old,'switch')
            submit(old,'wait',409)
        review=submit(start,'note')
        new=submit(review,'change')
        submit(review,'approve',409)
        refused=submit(submit(new,'wait'),'decline')
        changed=submit(refused,'change')
        ok=submit(submit(changed,plan),'approve')
        revoked=submit(ok,'revoke')
        submit(ok,'resolve',409)
        assert not s.review.day.mock.received
        ready=submit(submit(revoked,'change'),plan)
        if shorten:
            old=ready
            ready=submit(old,'count-1')
            submit(old,'approve',409)
        final=submit(ready,'approve')
        if shorten:
            submit(final,'count-2',409)
        assert final==submit()
        assert submit(final,'resolve') is None
        submit(final,'resolve',409)
        assert submit() is None
    finally:
        s.shutdown()


if __name__=='__main__':
    for mode,plan in [('ok','note'),('ok','wait'),('invalid','note'),('timeout','wait')]:
        with service(mode=mode) as s, ThreadPoolExecutor(max_workers=1) as pool:
            day=s.review.day
            before=state(day)
            task=pool.submit(client,s,mode,plan)
            s.serve_forever(poll_interval=.05)
            task.result()
            assert day.mock.received==[s.review.ticket.body]
            if mode=='ok':
                assert day.game.w.day==2 and day.status=='settled'
                if plan=='note':
                    assert state(day)==state(reference())
                else:
                    assert not day.game.w.people[day.game.name].memory
            else:
                assert day.status=='stopped' and state(day)==before
    with service() as s, ThreadPoolExecutor(max_workers=1) as pool:
        task=pool.submit(client,s,'ok','wait',True)
        s.serve_forever(poll_interval=.05)
        task.result()
        assert s.review.day.game.w.day==6
        assert s.review.day.mock.received==[s.review.ticket.body]
    print('Four Genesis and one inherited loopback checks passed')
