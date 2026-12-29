"""Two disposable participant flows."""
from check_j16 import service,ThreadPoolExecutor,HTTPConnection,re,urlencode
from check_j26 import clean,Participant


def play(s,inherited):
    def request(html='',action='',status=200):
        c=HTTPConnection(s.host,timeout=4)
        if action:
            assert f'value="{action}"' in html
            token=re.search('name="token" value="([^"]+)"',html)[1]
            c.request('POST','/',urlencode(dict(token=token,choice=action)),
                      {'Origin':'http://'+s.host,'Content-Type':'application/x-www-form-urlencoded'})
        else:
            c.request('GET','/')
        r=c.getresponse()
        text=r.read().decode()
        c.close()
        assert r.status==status
        clean(text)
        return text
    try:
        page=request()
        if inherited:
            page=request(page,'switch')
        assert 'form="orders" type="submit" name="choice" value="site-4-0"' in page
        page=request(page,'site-4-0')
        assert 'form="orders"' not in page
        page=request(page,'change')
        d=s.review
        d.day.game.views[list(d.day.game.views)[1]]['view']='SENTINEL'
        d.initial='SENTINEL'
        for action in ('delegate','approve','revoke','change','delegate','approve','resolve'):
            page=request(page,action)
        assert 'Last action report' in page
        second=request(page,'next')
        request(page,'next',409)
        for action in ('wait','approve','resolve'):
            second=request(second,action)
        assert '<form' not in second and 'Rehearsal complete' in second
    finally:
        s.shutdown()


if __name__=='__main__':
    for inherited in (False,True):
        with service(two_days=True,desk_type=Participant) as s, ThreadPoolExecutor(max_workers=1) as pool:
            task=pool.submit(play,s,inherited)
            s.serve_forever(poll_interval=.05)
            task.result()
    print('Participant HTML passed both flows')
