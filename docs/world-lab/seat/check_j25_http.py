"""Disposable loopback. Follow only controls shown in the page."""
from check_j16 import service,ThreadPoolExecutor,HTTPConnection,re,urlencode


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
        assert r.status==status and 'invented_private' not in text
        return text
    try:
        page=request()
        if inherited:
            page=request(page,'switch')
        for action in ('delegate','approve','resolve'):
            page=request(page,action)
        assert 'Authority expired' in page
        second=request(page,'next')
        request(page,'next',409)
        assert 'Second playable day' in second and 'value="switch"' not in second
        for action in ('wait','approve','resolve'):
            second=request(second,action)
        assert '<form' not in second and 'receipt' in second
        assert ('Day 6 settled' if inherited else 'Day 2 settled') in second
    finally:
        s.shutdown()


if __name__=='__main__':
    for inherited in (False,True):
        with service(two_days=True) as s, ThreadPoolExecutor(max_workers=1) as pool:
            task=pool.submit(play,s,inherited)
            s.serve_forever(poll_interval=.05)
            task.result()
    print('Both two-day loopback flows passed')
