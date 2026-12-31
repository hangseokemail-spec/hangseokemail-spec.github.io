#!/usr/bin/env python3
"""앞줄 시험(12/26 듀엣 A) — 오래 밀린 작업이 끝까지 밀리지 않고, 무더기가 감시·깨움을 막지도 않는지. python3 core/runner/test_front.py"""
import datetime as dt, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import runner as R
import checks as C

K, n = R.KST, 0
NOW = dt.datetime(2026, 12, 26, 12, 30, tzinfo=K)
ago = lambda m: (NOW - dt.timedelta(minutes=m)).isoformat()
T = tempfile.mkdtemp()
R.root = lambda *p: os.path.join(T, *p)
R.SERVER.clear()
R.SERVER.update(json.load(open(os.path.join(HERE, 'jobs.json'), encoding='utf-8'))['server'])


def ck(name, got, want=True):
    global n
    assert got == want, (name, got, want)
    n += 1


def J(name, **k):
    return dict({'name': name, 'mem_mb': 150}, **k)


CR = lambda m: ('cron', NOW - dt.timedelta(minutes=m), [])
# 기다린 분
ck('정시', R.waited(J('a'), {}, CR(200), NOW), 200.0)
ck('감시는 처음 기다린 때부터', R.waited(J('a'), {'pending': {'why': 'after', 'at': ago(5), 'since': ago(170)}}, ('after', None, []), NOW), 170.0)
ck('미룬 시간은 뺌', R.waited(J('a'), {'pending': {'why': 'cron', 'at': ago(300), 'not_before': ago(100)}}, CR(300), NOW), 100.0)
ck('시작했으면 그 뒤부터', R.waited(J('a'), {'last_start': ago(20), 'pending': {'why': 'after', 'at': ago(170)}}, ('after', None, []), NOW), 20.0)
ck('최소 간격은 뺌', R.waited(J('a', min_gap_min=30), {'last_start': ago(120), 'pending': {'why': 'after', 'at': ago(119)}}, ('after', None, []), NOW), 90.0)
ck('밤 미룸이 있는 정시', R.waited(J('a'), {'pending': {'why': 'watch', 'night': True, 'at': ago(300)}}, CR(40), NOW), 40.0)
os.makedirs(os.path.join(T, 'state', 'queue'))
q = os.path.join(T, 'state', 'queue', 'k'); open(q, 'w').close(); t = NOW.timestamp() - 150 * 60; os.utime(q, (t, t))
ck('깨움은 줄 세움 파일 시각', round(R.waited(J('k'), {}, ('queue', None, []), NOW)), 150)
ck('못 읽는 시각은 0', R.waited(J('a'), {'pending': {'why': 'after', 'at': 'x'}}, ('after', None, []), NOW), 0.0)
every = J('e', cron=['*/10 * * * *'], late_ok_min=5)
ck('자주 도는 정시는 놓친 첫 칸부터', R.waited(every, {'last_end': ago(133), 'last_slot': ago(140)}, CR(0), NOW), 130.0)
ck('방금 돈 것은 그대로', R.waited(every, {'last_end': ago(9), 'last_slot': ago(10)}, CR(0), NOW), 0.0)
# 앞줄 문턱
ck('90분 아래는 아님', R.front_due(J('a', late_ok_min=240), {}, CR(89), NOW), None)
ck('90분부터', R.front_due(J('a', late_ok_min=240), {}, CR(90), NOW), 90.0)
ck('줍는 창이 짧으면 사라지기 전에', R.front_due(J('a', late_ok_min=60), {}, CR(48), NOW), 48.0)
ck('*/5 작업은 창으로 안 당김', R.front_due(J('a', late_ok_min=5), {}, CR(4), NOW), None)
# 정렬
W = ('watch', None, [])
def order(cs, light=False, turn=True):
    return [k[4] for k in sorted(R.cand_key(j, js, r, NOW, light, turn) for j, js, r in cs)]
old, older, hi, starve, pub, lite = J('old'), J('older'), J('hi', priority=9), J('st', priority=8, starve_min=60), J('brief-lock', mem_mb=20), J('lite', mem_mb=50)
P = lambda m: {'pending': {'why': 'watch', 'at': ago(m)}, 'last_end': ago(10)}
cs = [(old, P(100), W), (older, {'last_end': ago(10)}, CR(230)), (hi, P(3), W), (starve, {'last_end': ago(70), 'pending': {'why': 'watch', 'at': ago(5)}}, W), (pub, {}, CR(4)), (lite, P(240), W)]
ck('앞줄 차례(큰 자리)', order(cs), ['brief-lock', 'older', 'old', 'lite', 'st', 'hi'])
ck('앞줄 차례(작은 자리)', order(cs, light=True)[:3], ['brief-lock', 'lite', 'older'])
ck('보통 차례', order(cs, turn=False)[:2], ['st', 'hi'])
am = NOW.replace(hour=6, minute=30)
ck('아침 순서가 앞', R.cand_key(J('prices-daily'), {}, ('cron', am, []), am, False, True) < R.cand_key(J('x'), {'pending': {'why': 'watch', 'at': ago(900)}}, W, am, False, True))
ck('잘못된 칸도 끊지 않음', R.cand_key(J('a', late_ok_min='x', priority=None), {}, CR(500), NOW, False, True)[1], -2)
R.SERVER['cron_age_boost'].pop('front_min')
ck('front_min이 없으면 예전대로', order(cs)[:2], ['st', 'hi'])
R.SERVER['cron_age_boost']['front_min'] = 90


# 흐름 모형: 큰 자리 하나, 밀린 정시 스무 개 + 우선 높은 감시가 끝없이 옴 — 오늘 낮과 같은 모양
def flow(front):
    R.SERVER['cron_age_boost']['front_min'] = front
    now, done, last, hot = NOW, {}, False, 0
    back = [(J(f'b{i}'), {'pending': {'why': 'cron', 'at': (NOW - dt.timedelta(minutes=5 * i)).isoformat()}, 'last_end': ago(10)}, CR(5 * i)) for i in range(20)]
    while now < NOW + dt.timedelta(hours=10) and back:
        c = [(j, js, r) for j, js, r in back] + [(J('hot', priority=9), {'pending': {'why': 'watch', 'at': (now - dt.timedelta(minutes=1)).isoformat()}, 'last_end': now.isoformat()}, W)]
        k = min(R.cand_key(j, js, r, now, False, not last) for j, js, r in c)
        last = k[1] == -2
        now += dt.timedelta(minutes=8)
        if k[4] == 'hot':
            hot += 1
        else:
            done[k[4]] = (now - NOW).total_seconds() / 60 + 5 * int(k[4][1:])
            back = [b for b in back if b[0]['name'] != k[4]]
    return done, len(back), hot
d0, left0, _ = flow(None)
d1, left1, hot1 = flow(90)
ck('예전: 하나도 못 돎', (len(d0), left0), (0, 20))
ck('앞줄: 모두 돎', left1, 0)
ck('감시도 번갈아 돎', hot1 >= 15)

# due: 새 변화가 와도 처음 기다린 때를 지킴 · 코드 감시는 밤으로
cd = {'name': 'chart-daily', 'cron': ['35 6 * * 2-6', '45 7 * * 2-6'], 'daily': True, 'daily_recheck': True, 'late_ok_min': 90, 'watch_after_ok': '21:00', 'watch': [{'paths': ['x']}]}
R.watch_check = lambda *a: ['x']
js = {'pending': {'why': 'watch', 'changed': [], 'at': ago(80)}}
r = R.due('main', J('w', watch=[{}]), js, {}, NOW)
ck('since 물려받음', (r[0], js['pending']['since']), ('watch', ago(80)))
js = {'last_ok': ago(15 * 60), 'last_ok_date': '2026-12-25', 'last_slot': NOW.replace(hour=7, minute=45).isoformat()}
ck('정시 칸 있는 날 코드 푸시는 밤으로', (R.due('main', cd, js, {}, NOW), js['pending']['not_before'][11:16]), (None, '21:00'))
slot = NOW.replace(hour=6, minute=35)
js = {'last_ok': ago(15 * 60), 'last_ok_date': '2026-12-25', 'pending': {'why': 'cron', 'at': ago(20), 'slot': slot.isoformat(), 'home_tried': True}}
r = R.due('main', cd, js, {}, NOW)
ck('기다리던 정시 몫이 먼저, 코드 몫은 따로', (r[0], r[1], js['night_watch']['night']), ('cron', slot, True))
js = {'last_ok': ago(60 * 60), 'last_ok_date': '2026-12-24'}
ck('이틀 가까이 성공이 없으면 바로', R.due('main', cd, js, {}, NOW)[0], 'watch')
sun = NOW + dt.timedelta(days=1)
js = {'last_ok': ago(60), 'last_ok_date': '2026-12-26'}
ck('정시 칸이 없는 날은 예전대로', R.due('main', cd, js, {}, sun)[0], 'watch')
# 집 PC: 켜져 있어도 안 잡으면 두 시간 뒤 서버
R.home_alive = lambda now: [{'device': 'pc'}]
p = {'pending': {'why': 'cron', 'home_tried': True, 'back_why': 'no_claim', 'took_back': ago(40), 'since': ago(130)}}
ck('되묻기 끝', R.home_blocked(p, NOW))
p['pending']['since'] = ago(100)
ck('아직은 되물음', R.home_blocked(p, NOW), False)

# 휴장 다음 날 건너뜀
hub = os.path.join(T, 'hub'); os.makedirs(os.path.join(hub, 'core'))
json.dump({'us': {'closed': {'2026-12-25': 'x'}}}, open(os.path.join(hub, 'core', 'calendar.json'), 'w'))
C.HUB = hub
f = os.path.join(T, 'f.json')
def skip(now, slot='09:05', at=None):
    os.environ.update(FAKE_NOW=now, RUNNER_SLOT=slot)
    if at:
        json.dump({'at': at}, open(f, 'w'))
    return C.us_no_new_close(*((f, 'at') if at else ())) == 0
ck('휴장 다음 날 토', skip('2026-12-26T11:10+09:00'))
ck('거래일 다음 날 금', skip('2026-12-25T09:10+09:00'), False)
ck('저녁 칸은 돎', skip('2026-12-26T17:55+09:00', '17:50'), False)
ck('깨움은 돎', skip('2026-12-26T11:10+09:00', ''), False)
ck('앞 회차가 있으면 건너뜀', skip('2026-12-26T11:10+09:00', at='2026-12-25 09:08 KST'))
ck('앞 회차가 실패했으면 돎', skip('2026-12-26T11:10+09:00', at='2026-12-24T18:41+09:00'), False)
ck('시각을 못 읽으면 돎', skip('2026-12-26T11:10+09:00', at='?'), False)
json.dump({}, open(os.path.join(hub, 'core', 'calendar.json'), 'w'))
ck('휴장일 표가 없으면 돎', skip('2026-12-26T11:10+09:00'), False)
# 12/27 아스트라 검토 일곱 가지
ck('시간대 없는 칸', R.waited(every, {'last_end': ago(133), 'last_slot': ago(140)}, ('cron', NOW.replace(tzinfo=None), []), NOW), 130.0)
two = J('t', cron=['0 7,12 * * *'], late_ok_min=30)
ck('사라진 칸은 안 셈', R.waited(two, {'last_end': ago(360)}, ('cron', NOW.replace(hour=12, minute=0), []), NOW), 30.0)
ck('집에 물어본 것은 시작이 아님', R.waited(J('a'), {'last_start': ago(5), 'pending': {'why': 'watch', 'at': ago(0), 'since': ago(150), 'home_tried': True}}, W, NOW), 150.0)
os.utime(q, (NOW.timestamp() - 1800,) * 2)
ck('깨움은 밤 예약과 따로', round(R.waited(J('k'), {'pending': {'why': 'watch', 'night': True, 'at': ago(300), 'not_before': (NOW + dt.timedelta(hours=8)).isoformat()}}, ('queue', None, []), NOW)), 30)
b = {}; R.keep_since(b, {'at': ago(500), 'not_before': ago(5)}); ck('미룬 시간은 안 물려받음', b['since'], ago(5))
R.SERVER['cron_age_boost']['off'] = True
ck('앞줄을 끄면 발행도 보통 차례', R.cand_key(pub, {}, CR(4), NOW, False, True)[1] >= -1)
R.SERVER['cron_age_boost'].pop('off')
nb = NOW.replace(hour=21, minute=0)
js = {'last_ok': ago(60 * 60), 'last_ok_date': '2026-12-24', 'pending': {'why': 'watch', 'changed': [], 'at': ago(100), 'night': True, 'not_before': nb.isoformat()}}
R.due('main', cd, js, {}, NOW)
ck('밤 예약은 새 푸시에도 그대로', (js['pending'].get('night'), js['pending'].get('not_before')), (True, nb.isoformat()))
nw = {'why': 'watch', 'night': True}
js = {'night_watch': dict(nw), 'pending': {'why': 'cron', 'retry': 'oom'}}; R.night_back(js, 'cron', 'fail'); ck('재시도 중에는 밤 감시를 지키고', js.get('night_watch'), nw)
js.pop('pending'); R.night_back(js, 'cron', 'skip'); ck('그 회차가 이미 됨이면 되살림', js.get('pending'), nw)
js = {'night_watch': dict(nw)}; R.night_back(js, 'cron', 'ok'); ck('성공하면 버림', js, {})
os.environ['RUNNER_SLOT_DATE'] = '2026-12-25'
json.dump({'us': {'closed': {'2026-12-25': 'x'}}}, open(os.path.join(hub, 'core', 'calendar.json'), 'w'))
ck('자정을 넘겨 주운 25일 칸은 돎', skip('2026-12-26T01:10+09:00'), False)
os.environ['RUNNER_SLOT_DATE'] = ''
ck('시간대 없는 시각은 한국 시각', skip('2026-12-26T11:10'))
# 12/27 두 번째 검토
ck('집에서 되찾은 깨움', R.waited(J('nofile'), {'last_start': ago(5), 'pending': {'why': 'queue', 'home_tried': True, 'since': ago(60), 'at': ago(50)}}, ('queue', None, []), NOW), 60.0)
ck('발행 다음은 오래 밀린 작업', order(cs, turn='aged')[0], 'older')
two40 = J('t4', cron=['0,40 * * * *'], late_ok_min=90)
R.SERVER['cron_age_boost']['front_min'] = 30
a, b = (R.waited(two40, {'last_end': '2026-12-26T09:30:00+09:00', 'last_slot': '2026-12-26T09:00:00+09:00'}, ('cron', NOW.replace(hour=10, minute=0), []), NOW.replace(hour=10, minute=m)) for m in (29, 30))
ck('기다린 시간이 줄지 않음', (a, b), (49.0, 50.0))
R.SERVER['cron_age_boost']['front_min'] = 90
ck('밤 예약이 있어도 정시는 창의 8할', R.front_due(J('a', late_ok_min=60), {'pending': {'why': 'watch', 'night': True}}, CR(48), NOW), 48.0)
ck('시간대 없는 성공 기록', R.slot_day_ok(cd, {'last_ok': '2026-12-25T08:00:00'}, NOW))
# 12/31: 지키려는 발행 작업이 꺼져 있으면 그 창도 쉰다(멈춘 브리프의 판을 09:30까지 기다리지 않음)
R.SERVER['brief_window'] = dict(R.SERVER['brief_window'], needs_job='brief-lock')
R.SERVER['hold_windows'], big, at = [], J('긴작업', timeout_min=30, repo=R.HUB_REPO), dt.datetime(2027, 1, 1, 8, 40, tzinfo=K)
R.JOBS['brief-lock'] = {'name': 'brief-lock', 'enabled': False}
ck('꺼진 브리프는 기다리지 않음', R.brief_hold(big, at), None)
R.JOBS['brief-lock'] = {'name': 'brief-lock'}
ck('켜지면 다시 기다림', R.brief_hold(big, at), at + dt.timedelta(minutes=3))
# 12/31: Seoks Daily 저녁 창(실제 작업표): 긴 작업은 21:20으로, daily-와 짧은 작업, 배포는 그대로
R.SERVER['hold_windows'], ev = [w for w in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'jobs.json'), encoding='utf-8'))['server']['hold_windows'] if w.get('needs_job') == 'daily-soje'], lambda h, m: dt.datetime(2026, 12, 31, h, m, tzinfo=K)
ck('저녁 창: 긴 작업은 21:20에', R.brief_hold(big, ev(20, 50)), ev(21, 20))
ck('저녁 창: 20:45 전에 끝날 때는 그대로', R.brief_hold(big, ev(20, 10)), None)
ck('저녁 창: 21:20부터 풀림', R.brief_hold(big, ev(21, 20)), None)
ck('저녁 창: daily-는 그대로', R.brief_hold(J('daily-soje', timeout_min=30, repo=R.HUB_REPO), ev(21, 3)), None)
ck('저녁 창: 짧은 작업은 그대로', R.brief_hold(J('짧은작업', timeout_min=3, repo=R.HUB_REPO), ev(21, 3)), None)
print(f'앞줄 시험 통과 {n}')
