#!/usr/bin/env python3
"""집 PC에 맡길지 정하는 것의 시험. python3 core/ui/gate/test_turn.py"""
import datetime as dt, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hold as h, tell, turn as t

at = lambda m: (dt.datetime.now(t.KST) + dt.timedelta(minutes=m)).isoformat(timespec='seconds')
W, FAST = 'home-시험', ['pb', 'map']
claim = lambda start=-2, end=48, by=W, lane='fast', run='r2', ct=100, **apps: dict(key='gate-home-x', by=by, at=at(start), until=at(end), lane=lane, run=run, ct=ct, apps=apps or {'map': 'H'})
res = lambda lane='fast', **k: dict(dict(by=W, lane=lane, lane_apps=FAST if lane == 'fast' else ['brief'], ok=True, run='r1', end=True), **k)
on, good, bad = [dict(device=W, rank=1, at=at(-3))], [res(), res('brief')], [res(ok=False, why='브라우저를 못 깖'), res('brief')]
say = lambda claims=(), last=good, alive=on, app='map', want='H', ct=50: t.home(dict(claims=list(claims), last=last, alive=alive), app, want, ct)[0]

assert say([claim()]) == '맡김', '이 앱의 이 판을 재는 중이면 맡긴다'
assert say([claim()], [res(ok=None, end=None, run='r2', done=['pb']), res('brief')]) == '맡김', '몇 앱을 이미 적은 중간이면 맡긴다'
assert say() == '기다림', '켜져 있으면 잡을 때까지 기다린다(선점을 못 올린 경우도 여기로 와서, 기다린 뒤 깃허브가 잰다)'
assert say(alive=[]) == '깃허브', '꺼져 있으면 깃허브가 한다'
assert say(alive=[dict(on[0], at=at(-20))]) == '깃허브', '켜짐 기록이 오래되면 꺼진 것으로 본다'
assert say([claim()], bad) == '깃허브' and say([], bad) == '깃허브', '지난번에 실패한 줄에는 맡기지 않는다'
assert say([claim(lane='brief', brief='B')], bad, app='brief', want='B') == '맡김', '한 줄의 실패가 다른 줄까지 막지 않는다'
assert say([claim()], []) == '깃허브', '한 번도 재지 못한 PC에는 맡기지 않는다'
assert say([claim(lane='brief', brief='B')]) == '기다림', '브리프를 재는 것이 다른 앱을 맡았다는 뜻은 아니다(12/25 13:47)'
assert say([claim(map='옛 판', ct=10)]) == '바쁨', '같은 앱이라도 옛 판을 재는 중이면 맡긴 것이 아니다'
assert say([claim(map='더 새 판', ct=90)]) == '맡김', '더 새 커밋의 판을 재는 중이면 옛 판은 재지 않아도 된다'
assert say([claim(-16, 34)], alive=[]) == '깃허브', '선점을 새로 적지 않은 지 오래면 재다가 꺼진 것이다'
assert say([claim(-60, -10)]) == '기다림' and say([claim(-60, -10)], alive=[]) == '깃허브', '시한이 지난 선점은 없는 것이다'
assert say([claim()], [res(run='r2')]) == '기다림' and say([claim()], [res(run='r2')], alive=[]) == '깃허브', '끝난 회차의 선점만 남았으면 맡긴 것으로 치지 않는다'
assert say([dict(key='gate-home-x', by=W, at=at(-2), until=at(48))]) == '기다림', '무엇을 재는지 안 적힌 옛 선점은 믿지 않는다'
assert say([claim(run=f'c-{int(t.time.time()) - 16 * 60}')]) == '깃허브' and say([claim(run=f'c-{int(t.time.time()) - 600}')]) == '맡김', '집이 너무 오래 재고 있으면 깃허브도 잰다(12/25 14:41)'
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
last('pb', ended=False, where='home'); last('ta', ended=False, where='home')
clock, state = [0.0], dict(claims=[], alive=on, last=[res(lane_apps=['pb', 'ta'])])
class Clock:
    time, sleep = staticmethod(lambda: clock[0]), staticmethod(lambda n: clock.__setitem__(0, clock[0] + n))
real, t.time, look, t.look = t.time, Clock, t.look, lambda: state
assert t.who_measures(led, False) == ['pb', 'ta'] and t.WAIT_S <= clock[0] < t.WAIT_S + 40, '집이 켜져 있어도 선점이 끝내 안 올라오면 깃허브가 잰다'
clock[0] = 0; state['claims'] = [claim(pb=h.code_hash(site, 'pb'))]
assert t.who_measures(led, False) == ['ta'] and clock[0] >= t.BUSY_S, '집이 적은 앱만 맡기고, 적지 않은 앱은 기다린 뒤 깃허브가 잰다'
clock[0] = 0; state['claims'] = [claim(pb=h.code_hash(site, 'pb'), ta=h.code_hash(site, 'ta'))]
assert t.who_measures(led, False) == [] and clock[0] == 0, '둘 다 적었으면 바로 맡긴다'
t.time, t.look = real, look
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
