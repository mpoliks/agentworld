"""Two disposable participant flows."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from urllib.parse import urlencode
import re
from integrated import service
from check_j26 import clean,Participant
from participant import Week


def play(s,inherited,transfer=False,speech=False):
    def request(html='',action='',status=200,path='/'):
        c=HTTPConnection(s.host,timeout=4)
        if action:
            assert f'value="{action}"' in html
            token=re.search('name="token" value="([^"]+)"',html)[1]
            c.request('POST','/',urlencode(dict(token=token,choice=action)),
                      {'Origin':'http://'+s.host,'Content-Type':'application/x-www-form-urlencoded'})
        else:
            c.request('GET',path)
        r=c.getresponse()
        text=r.read().decode()
        c.close()
        assert r.status==status and r.getheader('Cache-Control')=='no-store'
        clean(text)
        return text
    try:
        page=request()
        for path in ('/operator','/atlas','/replay','/ventures','/observatory'):
            assert 'Choice unavailable' in request(status=403,path=path)
        assert page==request()
        if inherited:
            page=request(page,'switch')
        assert 'form="orders" type="submit" name="choice" value="site-4-0"' in page
        page=request(page,'site-4-0')
        assert 'form="orders"' not in page
        page=request(page,'change')
        d=s.review
        d.day.game.views[list(d.day.game.views)[1]]['view']='SENTINEL'
        d.initial='SENTINEL'
        plan=next(iter(d.day.targets)) if transfer else 'delegate'
        if speech:
            plan='speak'
        for action in (plan,'approve','revoke','change',plan,'approve','resolve'):
            page=request(page,action)
        assert 'Last action report' in page and 'Your two decisions' not in page
        if transfer:
            assert 'You gave' in page and 'gave you' not in page
        if speech:
            assert 'heard you.' in page and 'ignore messages' in page and 'said to all near' not in page
        assert 'Hypothetical' not in page
        second=request(page,'next')
        request(page,'next',409)
        for action in ('wait','approve','resolve'):
            second=request(second,action)
        if isinstance(d,Week):
            for _ in range(5):
                assert 'Local replay' not in second and 'Hypothetical' not in second
                for action in ('next','wait','approve','resolve'):
                    second=request(second,action)
        assert second.count('<summary>Day ')==d.limit
        assert ('Delegated collector' in second)==(not transfer and not speech)
        assert 'Hypothetical · What would' in second
        assert second==request()
        assert '<form' not in second and 'Rehearsal complete' in second
    finally:
        s.shutdown()


if __name__=='__main__':
    for inherited in (False,True):
        with service(two_days=True,desk_type=Participant) as s, ThreadPoolExecutor(max_workers=1) as pool:
            task=pool.submit(play,s,inherited)
            s.serve_forever(poll_interval=.05)
            task.result()
        with service(two_days=True,desk_type=Participant) as s, ThreadPoolExecutor(max_workers=1) as pool:
            task=pool.submit(play,s,inherited,True)
            s.serve_forever(poll_interval=.05)
            task.result()
        with service(two_days=True,desk_type=Participant) as s, ThreadPoolExecutor(max_workers=1) as pool:
            task=pool.submit(play,s,inherited,False,True)
            s.serve_forever(poll_interval=.05)
            task.result()
        with service(two_days=True,desk_type=Week) as s, ThreadPoolExecutor(max_workers=1) as pool:
            task=pool.submit(play,s,inherited)
            s.serve_forever(poll_interval=.05)
            task.result()
    print('Participant HTML passed two and seven decisions on both openings')
