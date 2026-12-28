from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from urllib.parse import urlencode
import re
from preview import service, Review


def client(s):
    def request(token=None,choice=None,status=200,origin=None):
        c=HTTPConnection(s.host,timeout=3)
        if token is None:
            c.request('GET','/')
        else:
            c.request('POST','/',urlencode(dict(token=token,choice=choice)),
                      {'Origin':origin or 'http://'+s.host,'Content-Type':'application/x-www-form-urlencoded'})
        r=c.getresponse()
        html=r.read().decode()
        c.close()
        assert r.status==status and 'invented_private' not in html
        assert r.getheader('Cache-Control')=='no-store'
        if status==200:
            assert 'invented_mail' in html
            if 'Delivered once' in html:
                assert '<form' not in html
                return None
            return re.search('name="token" value="([^"]+)"',html)[1]
    try:
        first=request()
        assert first==request()
        request(first,'send',409)
        request(first,'approve',403,'https://example.invalid')
        refused=request(first,'refuse')
        request(first,'approve',409)
        second=request(refused,'review')
        approved=request(second,'approve')
        assert approved==request()
        revoked=request(approved,'revoke')
        request(approved,'send',409)
        assert not s.review.fixture.mock.received
        final=request(request(revoked,'review'),'approve')
        assert request(final,'send') is None
        request(final,'send',409)
        assert request() is None
    finally:
        s.shutdown()


if __name__=='__main__':
    r=Review()
    r.choose(r.token,'approve')
    r.fixture.game.views[r.item.seat]['view']+=' updated'
    try:
        r.choose(r.token,'send')
    except ValueError:
        assert not r.fixture.mock.received
    else:
        raise AssertionError('changed payload accepted')
    with service() as s, ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(client,s)
        s.serve_forever(poll_interval=.05)
        future.result()
        assert s.review.fixture.mock.received==[s.review.item.body]
        assert s.review.fixture.game.w.day==1
    print('J8 loopback checks passed')
