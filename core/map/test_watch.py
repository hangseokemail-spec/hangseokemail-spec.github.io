#!/usr/bin/env python3
"""일부러 빠뜨리고 멈춰 본다. 점검(watch.py)이 잡는지, 건네준 것을 만드는 쪽(feed.py)이 싣는지. python3 core/map/test_watch.py"""
import datetime as dt, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import feed as F   # noqa: E402

NOW = dt.datetime(2026, 12, 26, 15, 0, tzinfo=F.KST)
ago = lambda m: (NOW - dt.timedelta(minutes=m)).isoformat(timespec='seconds')   # noqa: E731


def put(root, f, t):
    p = os.path.join(root, f)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as o:
        o.write(t if isinstance(t, str) else json.dumps(t, ensure_ascii=False))


def commit(root, msg, m):
    e = dict(os.environ, GIT_AUTHOR_DATE=ago(m), GIT_COMMITTER_DATE=ago(m), GIT_AUTHOR_NAME='t', GIT_COMMITTER_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_EMAIL='t@t')
    subprocess.run(['git', '-C', root, 'add', '-A'], check=True, env=e)
    subprocess.run(['git', '-C', root, '-c', 'commit.gpgsign=false', 'commit', '-qm', msg], check=True, env=e)


class World:
    def __init__(self):
        self.d = tempfile.mkdtemp()
        self.hub, self.led = self.d + '/hub', self.d + '/led'
        for r in (self.hub, self.led):
            subprocess.run(['git', 'init', '-q', '-b', 'main', r], check=True)
            put(r, 'README', 'x')
            commit(r, '처음', 5000)
        self.st, self.prev = {}, None
        self.beat(5)

    def beat(self, m, by='서버 finance-map'):   # 노선도가 m분 전에 만들어짐
        put(self.led, 'finance-map/out.json', dict(built=ago(m)[:16] + '+09:00', nodes=[]))
        put(self.led, 'finance-map/state.json', self.st)
        commit(self.led, '금융 앱 노선도(%s)' % by, m)

    def build(self):   # 만드는 쪽 한 회차
        out = F.collect(self.hub, self.led, {}, self.st, [], NOW)
        put(self.led, 'finance-map/state.json', self.st)
        return out

    def watch(self, late=0):   # late분 뒤에 도는 점검
        o, let = self.d + '/w.json', self.d + '/let'
        subprocess.run([sys.executable, HERE + '/watch.py', '--hub', self.hub, '--ledger', self.led, '--out', o, '--late', self.led + '/finance-map/late.json', '--letters', let, '--now', (NOW + dt.timedelta(minutes=late)).isoformat(), *(['--prev', o] if self.prev else [])], check=True, stdout=subprocess.DEVNULL)
        self.prev = json.load(open(o, encoding='utf-8'))
        return self.prev

    def mail(self):
        return sorted(f for _, _, fs in os.walk(self.d + '/let') for f in fs)


L = '# %s\n\n- 보낸 곳: 시험 · 급함: 즉시\n'


def test_ok():
    w = World()
    put(w.hub, 'core/signal/finance/inbox/20261226-1400-hq-시험.md', L % '석스 콜 기준을 바꿈')
    commit(w.hub, '편지', 50)
    assert any(x['what'] == '석스 콜 기준을 바꿈' and x['kind'] == '보고' and x['id'] == 'pb' for x in w.build())
    r = w.watch()
    assert r['missing'] == 0 and not r['stop'] and not w.mail(), r


def test_gone_letter():   # 노선도가 읽기 전에 지워진 편지
    w = World(); f = 'core/signal/hq/inbox/20261226-1400-금융-시험.md'
    put(w.hub, f, L % '펀더멘털 저울의 계산을 바꿈'); commit(w.hub, '편지', 60)
    os.remove(os.path.join(w.hub, f)); commit(w.hub, '편지 닫음', 58)
    w.build(); r = w.watch()
    assert r['missing'] == 1 and r['miss'][0]['what'] == '펀더멘털 저울의 계산을 바꿈' and not w.mail(), (r, w.mail())   # 처음 본 때는 건네기만 한다
    w.watch(10); assert not w.mail()
    w.watch(16); assert len(w.mail()) == 2, w.mail()   # 건넸는데도 안 실리면 알린다
    w.watch(18); assert len(w.mail()) == 2   # 같은 일로 또 보내지 않는다
    assert any(x['what'] == '펀더멘털 저울의 계산을 바꿈' for x in w.build())   # 건네준 것을 싣는다
    assert w.watch()['missing'] == 0


def test_back():   # 이틀 쉬다 켠 점검. 건네준 것이 다음 회차에 실리면 편지는 없다(12/31 09:03)
    w = World(); w.st['feed_head'] = {}
    for i in range(3):
        put(w.led, 'frames/%d.md' % i, '1'); commit(w.led, '고리 점검 %d\n\nCo-Authored-By: x' % i, 2000 - i)
    assert w.watch()['missing'] == 3 and not w.mail()
    w.build(); r = w.watch(16)
    assert r['missing'] == 0 and not r['first'] and not w.mail(), (r, w.mail())


def test_late_merge():   # 다섯 시간 전에 쓴 편지가 이제야 main에 합쳐진 것. 커밋의 때는 옛것이다(1/1 03:04)
    w = World(); w.build(); w.watch()
    put(w.hub, 'core/signal/hq/inbox/20261225-0859-b-결과.md', L % 'B 결과: 지메일 매일 정리'); commit(w.hub, '편지', 305)
    assert w.watch()['missing'] == 1 and not w.mail(), w.mail()
    w.build(); assert w.watch(16)['missing'] == 0 and not w.mail(), w.mail()


def test_wrong_filter():   # 만드는 쪽이 금융이 아니라고 잘못 거른 커밋
    w = World()
    put(w.hub, 'core/pb/policy.py', 'x=1'); commit(w.hub, '문턱값 0.3에서 0.4로\n\nCo-Authored-By: x', 60)
    w.build(); assert list(w.st['passed'].values())[0][1] == '앱을 알 수 없음'
    r = w.watch(); assert r['missing'] == 1, r
    assert any(x['id'] == 'pb' for x in w.build()) and w.watch()['missing'] == 0


def test_ledger():   # 비공개 장부의 보고. 공개 결과에는 제목이 나가지 않고, 계좌 이야기는 노선도에도 옮기지 않는다
    w = World()
    put(w.led, 'frames/a.md', '1'); commit(w.led, '고리 점검 결과\n\nCo-Authored-By: x', 60)
    put(w.led, 'wealth/acct/b.md', '1'); commit(w.led, 'ABC 10으로 고친 안\n\nCo-Authored-By: x', 60)
    put(w.led, 'wealth/bigview/view_log.jsonl', json.dumps(dict(at=ago(60), day='2026-12-26', key='k', **{'from': .1, 'to': .2})) + '\n'); commit(w.led, '뷰', 60)
    r = w.watch()
    put(w.led, 'frames/c.md', '1'); commit(w.led, '고리에 든 보유 비중 12%\n\nCo-Authored-By: x', 60)
    r = w.watch()
    assert r['missing'] == 4 and r['veil'] == 2 and '고리 점검' not in json.dumps(r, ensure_ascii=False) and 'ABC' not in json.dumps(r), r
    o = w.build()
    assert 'ABC' not in json.dumps(o) and '12%' not in json.dumps(o, ensure_ascii=False) and any(x['what'] == '고리 점검 결과' for x in o) and w.watch()['missing'] == 0, o


def test_stop():   # 만드는 일이 멈춤
    w = World(); w.beat(0); r = w.watch(); assert not r['stop'] and not r['off']
    w = World()
    subprocess.run(['git', '-C', w.led, 'update-ref', 'HEAD', 'HEAD~1']); w.beat(70)
    r = w.watch(); assert r['stop'] and r['off'] and any('멈춤' in f for f in w.mail()), r
    w.beat(3, '깃허브'); r = w.watch(); assert not r['stop'] and r['off'], r   # 대신 만들어도 서버가 멈춘 것은 남는다


def test_auto():   # 정해진 시각의 자동 저장과 게임 편지는 세지 않는다
    w = World()
    put(w.hub, 'core/data/a.json', '1'); commit(w.hub, '시세 2026-12-26 14:00(서버 prices)', 60)
    put(w.hub, 'core/signal/hq/inbox/20261226-1400-x-게임.md', L % '우르릉 새 판'); commit(w.hub, '편지', 60)
    w.build(); assert w.watch()['missing'] == 0


def test_mixed():   # 금융과 게임이 한 제목에 있는 편지(12/25 20:14에 거르기와 점검이 서로 달라 끝나지 않던 것)
    import watch
    assert F.FIN.pattern == watch.WORDS.pattern
    t, f = '알림 — B가 하던 금융 일을 멈추고 두 게임부터 합니다', 'core/signal/hq/inbox/20261226-1400-x-알림.md'
    w = World()
    put(w.hub, f, L % t); commit(w.hub, '편지', 60)
    assert any(x['what'] == t for x in w.build()) and w.watch()['missing'] == 0
    w = World()   # 읽기 전에 닫혀 점검이 건네준 때
    put(w.hub, f, L % t); commit(w.hub, '편지', 60)
    os.remove(os.path.join(w.hub, f)); commit(w.hub, '편지 닫음', 58)
    assert w.watch()['missing'] == 1
    assert any(x['what'] == t for x in w.build()) and w.watch()['missing'] == 0


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f(); print('통과', k)
