#!/usr/bin/env python3
"""상황실 노선도가 서버 작업표를 그대로 따르는지 본다. python3 core/workroom/test_map_state.py"""
import copy, datetime as D, json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); HUB = os.path.join(H, '..', '..')
sys.path.insert(0, H)
import extra as X, map_state as M
read = lambda *p: json.load(open(os.path.join(HUB, 'core', *p), encoding='utf-8'))  # noqa: E731
JL, now = read('runner', 'jobs.json')['jobs'], D.datetime(2026, 12, 30, 5, 40, tzinfo=X.KST)
FIN = {x['name'] for x in read('ops', 'fin_stop', '20261228.json')['server']}
mine = [n for s in M.STOPS for _, js in s[6] for n in js.split()]
assert len(mine) == len(set(mine)) and set(mine) <= {j['name'] for j in JL}, set(mine) - {j['name'] for j in JL}   # 이름이 바뀐 작업이 있으면 여기서 걸린다


def go(jobs=None, st=None, run=(), hours=0):
    s = {n: {'last_status': 'ok', 'last_ok': (now - D.timedelta(minutes=5)).isoformat()} for n in mine}
    s.update(st or {})
    return M.build(jobs or BASE, {'checked_at': (now - D.timedelta(hours=hours)).isoformat(), 'jobs': s}, set(run), now, X.missed, X.cron_times, FIN)


def turn(names, on):
    J = copy.deepcopy(BASE)
    for j in J:
        if j['name'] in names:
            j['enabled'] = on
    return J


stop = lambda m, i: next((s for s in m['stops'] if s['id'] == i), None)  # noqa: E731
one = lambda m, i: {a['name']: a['s'] for a in stop(m, i)['apps']}  # noqa: E731
way = lambda m: {(a, b): s for a, b, s, _ in m['links']}  # noqa: E731
BASE = copy.deepcopy(JL)
for j in BASE:   # 시험의 바탕: 지도에 적힌 작업만 켬. 실제 작업표가 바뀌어도 시험은 같다
    j['enabled'] = j['name'] in mine
if sys.argv[1:2] == ['show']:   # look.js가 쓰는 보기 자료: 0 평소와 도는 중, 1 고장과 늦음, 2 자산관리까지 여섯
    now = D.datetime.now(X.KST)
    old = {'last_status': 'ok', 'last_ok': (now - D.timedelta(days=5)).isoformat(), 'last_end': (now - D.timedelta(days=5)).isoformat()}
    print(json.dumps([lambda: go(run=['nd-telegram', 'brief-lock']), lambda: go(st={'filings-pull': {'last_status': 'fail', 'last_ok': old['last_ok']}, 'yf-est': old, 'tech-build': old}),
                      lambda: go(turn(['wealth-daily', 'wealth-co-need'], True))][int(sys.argv[2])](), ensure_ascii=False)); sys.exit()
m = go()
assert [s['id'] for s in m['stops']] == ['data', 'daily', 'radar', 'tech', 'top100'] and m['live'], m['stops']
assert set(way(m).values()) == {'on'} and {('data', 'daily'), ('data', 'radar'), ('data', 'top100'), ('radar', 'top100')} == set(way(m)), way(m)
off = go(turn([n for n in mine if n.startswith(('brief-', 'daily-'))], False))
assert one(off, 'daily') == {'Seoks Daily': 'off'} and ('data', 'daily') not in way(off)       # 끄면 쉼이 되고 길이 사라진다
assert '브리프' not in one(go(turn([n for n in mine if n.startswith('brief-')], False)), 'daily')  # 멈춘 브리프는 보이지 않는다
assert ('data', 'wealth') in way(go(turn(['wealth-daily'], True))) and len(go(turn(['wealth-daily'], True))['stops']) <= 6   # 화면 자리는 여섯
assert 'wealth' in [s['id'] for s in go(turn(['wealth-daily'], True))['stops']]                  # 켜면 정거장이 생긴다
assert ('top100', 'wealth') in way(go(turn(['wealth-co-need'], True))) and ('top100', 'wealth') not in way(go(turn(['wealth-daily'], True)))   # TOP100 자료를 받아 쓰는 작업이 켜질 때만 길이 생긴다
assert one(go(turn(['prices-daily'], True)), 'data')['그 밖의 자료'] == 'rest'                     # 적어 두지 않은 금융 작업도 빠지지 않는다
bad = go(st={'filings-pull': {'last_status': 'fail'}})
assert one(bad, 'data')['공시'] == 'bad' and way(bad)['data', 'top100'] == 'bad' and way(bad)['data', 'radar'] == 'on', way(bad)   # 그 자료를 기다리는 앱의 길만 막힌다
oom = go(st={'filings-pull': {'last_status': 'oom'}})
assert one(oom, 'data')['공시'] == 'bad' and way(oom)['data', 'top100'] == 'bad', way(oom)   # 메모리 부족으로 끊겨도 고장
assert one(go(run=['radar-api-card']), 'radar')['새 실적 읽기'] == 'run'
lateT = go(st={'yf-est': {'last_status': 'ok', 'last_ok': '2026-12-25T09:00:00+09:00', 'last_end': '2026-12-25T09:00:00+09:00'}})
assert one(lateT, 'data')['시장 예상'] == 'late', one(lateT, 'data')
old = {'last_status': 'ok', 'last_ok': '2026-12-25T09:00:00+09:00', 'last_end': '2026-12-25T09:00:00+09:00'}
fine = {'last_status': 'ok', 'last_ok': (now - D.timedelta(minutes=5)).isoformat()}
back = lambda p: one(go(turn(['top100-daily', 'top100-daily-late'], True), st={'top100-daily-late': old, 'top100-daily': p}), 'top100')['그 밖의 일']  # noqa: E731
assert back(fine) != 'late' and back(old) == 'late', (back(fine), back(old))              # 본 작업이 그 뒤 성공했으면 예비는 늦음이 아니다
# 아침에 보는 전날 예비 차례(1/1): daily는 그날 성공했으면 늦음이 아니고, 자정 넘어 주운 앞날 몫은 그날 성공이 아니다
at = lambda d, h, mi=0: D.datetime(2026, 12, d, h, mi, tzinfo=X.KST)
miss = lambda cron, ok: X.missed([{'name': 'a', 'daily': True, 'late_ok_min': 90, 'cron': cron}], {'a': {'last_ok': ok.isoformat(), 'last_end': ok.isoformat()}}, at(31, 9, 40))
assert not miss(['40 15 * * *', '10 18 * * *'], at(30, 15, 45))          # 그날 성공 뒤의 예비 차례
assert miss(['40 15 * * *', '10 18 * * *'], at(29, 15, 45))              # 그날 성공이 없으면 늦음
assert miss(['40 23 * * *'], at(30, 0, 10))                               # 29일 몫을 30일 0시 10분에 함
assert not go(hours=3)['live']                                                                # 서버 기록이 끊기면 정상이라고 하지 않는다
real = M.build(JL, read('ops', 'runner_status.json'), set(), D.datetime.now(X.KST), X.missed, X.cron_times, FIN)
print('통과. 지금:', ', '.join(f"{s['name']} {len(s['apps'])}" for s in real['stops']), '| 길', real['links'])
print('  적어 두지 않은 작업:', [j['name'] for j in JL if j.get('enabled', True) and j['name'] not in mine and M.home(j['name'], FIN) and (j.get('cron') or j.get('after'))])
