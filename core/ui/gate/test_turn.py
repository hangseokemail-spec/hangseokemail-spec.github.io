#!/usr/bin/env python3
"""집 PC에 맡길지 정하는 것의 시험. python3 core/ui/gate/test_turn.py"""
import datetime as dt, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hold as h, tell, turn as t

at = lambda m: (dt.datetime.now(t.KST) + dt.timedelta(minutes=m)).isoformat(timespec='minutes')
W = 'home-시험'
claim = lambda start=-2, end=48, by=W: dict(key='gate-home-x', by=by, at=at(start), until=at(end))
on, good, bad = [dict(device=W, rank=1, at=at(-3))], [dict(by=W, ok=True)], [dict(by=W, ok=False, why='브라우저를 못 깖')]
say = lambda claims=(), last=good, alive=on: t.home(dict(claims=list(claims), last=last, alive=alive))[0]

assert say([claim()]) == '맡김', '재는 중이면 맡긴다'
assert say([claim()], [dict(by=W, done=['pb'])]) == '맡김', '몇 앱을 이미 적은 중간이면 맡긴다'
assert say() == '기다림', '켜져 있으면 잡을 때까지 기다린다'
assert say(alive=[]) == '깃허브', '꺼져 있으면 깃허브가 한다'
assert say(alive=[dict(on[0], at=at(-20))]) == '깃허브', '켜짐 기록이 오래되면 꺼진 것으로 본다'
assert say([claim()], bad) == '깃허브' and say([], bad) == '깃허브', '지난번에 실패한 PC에는 맡기지 않는다'
assert say([claim()], []) == '깃허브', '한 번도 재지 못한 PC에는 맡기지 않는다'
assert say([claim(-30, 20)]) == '깃허브', '잡은 채 꺼진 PC를 끝없이 기다리지 않는다'
assert say([claim(-12, 38), claim()]) == '깃허브', '풀리지 않은 선점이 쌓이면 죽은 것으로 본다'
assert say([claim(-60, -10)]) == '기다림' and say([claim(-60, -10)], alive=[]) == '깃허브', '시한이 지난 선점은 없는 것이다'
fin = [dict(by=W, ok=True, sha='x', end=True)]
assert say([claim()], fin) == '깃허브', '끝난 회차의 선점만 남았으면 맡기지 않는다(12/25 13:47)'
assert say([claim()], [dict(by=W, ok=True, sha='x', apps=['map', 'brief'], done=['map', 'brief'], deploy='배포함')]) == '깃허브', 'end 표가 없던 옛 기록도 다 적고 배포까지 했으면 끝난 것'
assert say([claim()], [dict(by=W, ok=True, sha='x', apps=['map', 'brief'], done=['map'], deploy='배포함')]) == '맡김', '아직 남은 앱이 있으면 맡긴다'
assert say([claim(by='다른 세션')], alive=[]) == '깃허브', '집 PC가 아닌 선점은 보지 않는다'

T = tempfile.mkdtemp(); site, led = os.path.join(T, 'site'), os.path.join(T, 'led')
for a in h.UNITS:
    os.makedirs(os.path.join(site, a)); open(os.path.join(site, a, 'index.html'), 'w').write(a)
    h.save(os.path.join(led, 'pass', f'{a}-{h.code_hash(site, a)}.json'), {}); h.keep_good(led, site, a, '시험', 'x')
for a in ('pb', 'ta'):
    open(os.path.join(site, a, 'index.html'), 'w').write('새 판')
last = lambda a, **k: h.save(os.path.join(led, 'last', f'{a}.json'), dict(dict(hash=h.code_hash(site, a), at=at(0), list=[]), **k))
N = lambda: t.need(led, site, rescue=True)
assert N() == ['pb', 'ta'] == t.need(led, site), '아직 재지 않은 앱을 줍는다'
last('pb', ended=True, where='home'); assert N() == ['ta'] and t.need(led, site) == ['pb', 'ta'], '끝까지 재서 막힌 판은 줍기에서 다시 재지 않는다'
last('ta', ended=False, where='home'); assert N() == ['ta'], '집 PC가 끝까지 못 잰 앱은 깃허브가 줍는다'
last('ta', ended=False, where='actions'); assert N() == [], '깃허브도 못 재면 한 시간 쉰다'
last('ta', ended=False, where='actions', at=at(-61)); assert N() == ['ta']

h.HUB, hub = site, h.HUB
shutil.rmtree(os.path.join(led, 'last')); assert tell.blocked(led)[0] == {} and tell.blocked(led)[1] == {'pb', 'ta'}, '아직 재는 중인 앱을 막혔다고 알리지 않는다'
last('pb', ended=True); assert list(tell.blocked(led)[0]) == ['pb'], '끝난 앱만 알린다'
# 앱마다 따로 적기: 조각이 모자라거나 하나도 없으면 통과가 아니고, 다른 앱의 것은 건드리지 않는다
R = os.path.join(T, 'r'); one = lambda i, b=0: h.save(os.path.join(R, str(i), 'result.json'), dict(engine='chromium', infra=False, broken=0, apps={'pb': dict(screens=3, block=b)}, list=[]))
os.environ.update(GATE_APP='pb', GATE_PARTS='6'); h.record(R, led, True); L = lambda a: h.load(os.path.join(led, 'last', f'{a}.json'), None)
assert L('pb')['ok'] is False and L('pb')['ended'] is False and L('ta') is None, '조각이 하나도 안 오면 끝까지 못 잰 것이다'
[one(i) for i in range(5)]; h.record(R, led, True); assert not h.passed(led, site, 'pb'), '다섯 조각으로는 통과가 아니다'
one(5, 1); h.record(R, led, True); assert L('pb')['ended'] and not h.passed(led, site, 'pb'), '한 조각이라도 막히면 통과가 아니다'
one(5); h.record(R, led, True); assert h.passed(led, site, 'pb') and not h.passed(led, site, 'ta') and h.held(led, site)[0] == {'ta'}, '통과한 앱만 먼저 나간다'
h.record(R, led, False); assert h.load(os.path.join(led, 'last-pr', 'pb.json'), None)
h.HUB = hub; shutil.rmtree(T); print('차례 정하기 시험 통과')
