"""Synthetic localhost-only participant checks. No external listeners."""
from check_j26_http import play, service, ThreadPoolExecutor
from reviewed_week import ReviewedWeek


class Fixture(ReviewedWeek):
    def prepare(self):
        if self.previous is None:
            views = self.day.game.views
            views[list(views)[1]]['view'] = 'SENTINEL'
            self.initial = 'SENTINEL'
        super().prepare()


if __name__=='__main__':
    for inherited in (False,True):
        for case in ('delegate','give','speak','prefix','changed'):
            with service(0,two_days=True,desk_type=Fixture) as server, ThreadPoolExecutor(1) as pool:
                assert server.server_address[0]=='127.0.0.1'
                task=pool.submit(play,server,inherited,case=='give',case=='speak',
                                 reviewed=True,case=case if case in ('prefix','changed') else None)
                server.serve_forever(poll_interval=.03)
                task.result()
                print('inherited' if inherited else 'Genesis',case,'passed')
