"""Synthetic localhost-only amount selection."""
from check_j26_http import HTTPConnection, ThreadPoolExecutor, clean, re, service, urlencode
from amount_week import AmountWeek


def request(s,html='',choice=None,status=200):
    c=HTTPConnection(s.host,timeout=4)
    try:
        if choice is None:
            c.request('GET','/')
        else:
            tokens=set(re.findall(r'name="token" value="([^"]+)"',html))
            assert len(tokens)==1
            if status==200:
                assert f'value="{choice}"' in html
            c.request('POST','/',urlencode(dict(token=tokens.pop(),choice=choice)),
                      {'Origin':'http://'+s.host,'Content-Type':'application/x-www-form-urlencoded'})
        r=c.getresponse()
        text=r.read().decode()
        assert r.status==status and r.getheader('Cache-Control')=='no-store'
        clean(text)
        return text
    finally:
        c.close()


def run(s,inh,cents):
    try:
        d=s.review
        page=request(s)
        if inh:
            page=request(s,page,'switch')
        assert '<option value="">Choose amount</option>' in page and ' selected' not in page
        assert 'Try giving' not in page
        assert re.findall(r'<option value="amount-(\d+)">([0-9.]+)</option>',page)==[
            (str(i),f'{i/100:.2f}') for i in range(1,101)]
        for bad in ('amount-0','amount-01','amount-101','amount-1.0','amount-','give-0'):
            request(s,page,bad,409)
        assert page==request(s) and not d.records
        old=request(s,page,'amount-50')
        key,name=next(iter(d.day.targets.items()))
        stale=request(s,old,key)
        page=request(s,stale,'change')
        page=request(s,page,f'amount-{cents}')
        request(s,old,key,409)
        page=request(s,page,key)
        request(s,stale,'approve',409)
        assert not d.day.approved and not d.records
        assert f'Try giving {name} {cents/100:.2f} energy' in page
        previous=request(s,page,'approve')
        page=request(s,previous,'revoke')
        request(s,previous,'resolve',409)
        page=request(s,page,'change')
        page=request(s,page,key)
        approved=request(s,page,'approve')
        request(s,approved,'amount-50',409)
        page=request(s,approved,'resolve')
        request(s,approved,'resolve',409)
        assert len(d.records)==1 and f'You gave {name} {cents/100:.2f} energy' in page
        assert dict(d.records[0][2][0])['units']==cents/100
        for _ in range(6):
            page=request(s,page,'next')
            assert d.day.cents is None and not d.day.targets
            for action in ('wait','approve','resolve'):
                page=request(s,page,action)
        assert page.count('<summary>Day ')==7 and f'units={cents/100} ' in page
        assert '<form' not in page and request(s)==page
    finally:
        s.shutdown()


def exercise(desk,fn,*args):
    with service(0,two_days=True,desk_type=desk) as s, ThreadPoolExecutor(1) as pool:
        assert s.server_address[0]=='127.0.0.1'
        task=pool.submit(fn,s,*args)
        s.serve_forever(poll_interval=.03)
        task.result()


if __name__=='__main__':
    for inh in (False,True):
        for cents in (1,29,100):
            exercise(AmountWeek,run,inh,cents)
            print('inherited' if inh else 'Genesis',cents,'passed')
