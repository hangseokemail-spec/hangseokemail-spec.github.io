#!/usr/bin/env python3
"""python3 core/ops/test_fresh_map.py — 일부러 멈춘 앱은 고장이 아니라 쉼, 켜진 앱의 진짜 고장은 그대로 잡는다(12/28 금융 멈춤)."""
import datetime as dt
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fresh_map as F  # noqa: E402

NOW = dt.datetime(2027, 1, 6, 12, 0, tzinfo=F.KST)
OFF = {'enabled': False, 'fin_stop': '2026-12-28T20:07+09:00'}
OLD = '2026-12-28T10:00+09:00'      # 멈춘 뒤 아흐레가 지나 낡은 자료
SPEC = {
    'etf':   [dict(n='판', jb='etf-board', f='h:old.json', k='at', age_h=30)],
    'fund':  [dict(n='저울', f='h:old.json', k='at', age_h=30)],                                    # 작업 이름은 RAN에서
    'acct':  [dict(n='화면', mk='wealth-acct', f='h:none.json', k='at', age_h=5), dict(n='계산', j='wealth-acct', age_h=3)],
    's_mac': [dict(n='매크로판', jb='macro-us', f='h:new.json', k='at', age_h=30), dict(n='원유', jb='macro-eia', f='h:old.json', k='at', age_h=30)],
    'wind':  [dict(n='매크로판', jb='macro-us', f='h:new.json', k='at', age_h=30), dict(n='전파', j='fresh-propagate-wind', age_h=30)],
    's_big': [dict(n='공시', jb='feed-sec', f='h:old.json', k='at', age_h=30)],
    'guru':  [dict(n='13F', jb='plain-off', f='h:old.json', k='at', age_h=30)],
}
STOPPED = ('etf-board', 'fund-daily', 'wealth-acct', 'macro-eia', 'fresh-propagate-wind', 'cycle-watch', 'chart-daily')


def hub(stopped):
    H = tempfile.mkdtemp()
    os.makedirs(os.path.join(H, 'core/runner'))
    os.makedirs(os.path.join(H, 'core/ops'))
    jobs = [dict(name=n, cron=['0 * * * *'], **(OFF if n in stopped else {})) for n in STOPPED + ('macro-us', 'feed-sec', 'seat-lag', 'ta-build')]
    jobs.append(dict(name='plain-off', cron=['0 * * * *'], enabled=False))
    json.dump({'jobs': jobs}, open(os.path.join(H, 'core/runner/jobs.json'), 'w'))
    json.dump({'at': OLD}, open(os.path.join(H, 'old.json'), 'w'))
    json.dump({'at': '2027-01-06T10:00+09:00'}, open(os.path.join(H, 'new.json'), 'w'))
    with open(os.path.join(H, 'core/ops/runner_log.jsonl'), 'w') as f:
        for n in ('cycle-watch', 'seat-lag'):
            f.write((json.dumps({'job': n, 'status': 'fail'}) + '\n') * 3)
    json.dump({'day': '2027-01-06', 'expected': '2027-01-05', 'apps': [dict(job=j, app=a, ok=False, late=True, due='08:00', got='2026-12-24')
                                                                    for j, a in (('chart-daily', '차트 시그널'), ('ta-build', '타점'))]},
              open(os.path.join(H, 'core/ops/app_fresh.json'), 'w'))
    return H


def look(H, prev=None, spec=SPEC):
    F.LOG.clear()
    it = F.sweep(H, None, '', NOW, spec)
    iss, done = F.merge_issues(it, F.other_watchers(H, NOW) + F.watcher_issues(H, '', NOW), prev or {}, NOW, H)
    return {x['id']: x for x in it}, {i['key'] for i in iss}, done, iss


on, k_on, _, iss_on = look(hub(()))
st, k_st, done, _ = look(hub(STOPPED), {'issues': iss_on})

# 1. 멈추지 않았으면 옛 판정 그대로
assert all(on[i]['state'] == '고장' for i in ('etf', 'fund', 'acct', 's_mac', 's_big', 'guru')), {i: x['state'] for i, x in on.items()}
assert {'watch-cycle-watch', 'watch-seat-lag', 'app-fresh-chart-daily', 'app-fresh-ta-build'} <= k_on, k_on
# 2. 멈춘 앱은 쉼이고 다음 도는 시각을 말하지 않는다. 언제부터인지는 적는다
for i in ('etf', 'fund', 'acct', 'wind'):
    assert st[i]['state'] == '쉼' and st[i]['next'] is None and '12/28부터 쉬는 중' in st[i]['what'], st[i]
# 3. 섞인 자리는 도는 검사로 정한다
assert st['s_mac']['state'] == '정상' and st['s_mac']['checks'][1]['state'] == '쉼' and st['s_mac']['next'], st['s_mac']
# 4. 켜진 작업의 고장과, 멈춤 표시 없이 꺼진 작업은 그대로 잡는다. 문제 목록에는 그것만 남는다
assert st['s_big']['state'] == st['guru']['state'] == '고장'
assert k_st == {'fresh-s_big-0', 'fresh-guru-0', 'watch-seat-lag', 'app-fresh-ta-build'}, k_st
# 5. 앱은 멈췄어도 켜져 있는 재료가 고장 나면 드러난다
bad = dict(SPEC, wind=[dict(SPEC['wind'][0], f='h:old.json'), SPEC['wind'][1]])
assert look(hub(STOPPED), spec=bad)[0]['wind']['state'] == '고장'
# 6. 멈춰서 빠진 문제는 '풀림'으로 적지 않는다
assert done == [] and not [e for e in F.LOG if e['ev'] == 'close'], done
# 7. 진짜로 풀린 문제는 풀림으로 적는다
assert [d['key'] for d in look(hub(STOPPED), {'issues': [dict(key='fresh-s_mac-0', id='s_mac', what='x', lv='오늘')]})[2]] == ['fresh-s_mac-0']
# 8. 진짜 작업표에 맞는가: 검사마다 만드는 작업 이름이 작업표에 있다
J = F.jobs_of(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
miss = [(i, c['n'], F.maker(i, c)) for i, cs in F.SPEC.items() for c in cs if F.maker(i, c) not in J]
assert not miss, miss
# 9. 하이일드 가산금리는 미국 거래일로 센다. 성탄절과 주말은 늦음이 아니고, 정말 멈추면 잡는다
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
F.pool_last = lambda n: '2026-12-24'
SP = {'s_mac': [c for c in F.SPEC['s_mac'] if 'lag' in c]}
got = [F.sweep(ROOT, None, '', dt.datetime(2026, 12, d, 6, 38, tzinfo=F.KST), SP)[0]['state'] if d < 32 else F.sweep(ROOT, None, '', dt.datetime(2027, 1, d - 31, 12, 0, tzinfo=F.KST), SP)[0]['state'] for d in (29, 30, 31, 33, 43)]
assert got == ['정상', '정상', '정상', '늦음', '고장'], got
# 10. 두 작업에 기대는 칸이 고장이면 '마지막'은 실패한 작업의 마지막 성공이다. 곁의 다른 작업이 성공한 때가 아니다
now10 = dt.datetime(2026, 12, 24, 12, 0, tzinfo=F.KST)
keep = F.job_state, F.rest_since
F.job_state = lambda root, hub, j: ((now10 - dt.timedelta(hours=40 if j == 'report-sync' else 2)), 0)
F.rest_since = lambda hub, j: None
r10 = F.sweep(ROOT, None, '', now10, {'s_rep': F.SPEC['s_rep']})[0]
F.job_state, F.rest_since = keep
assert r10['state'] in ('늦음', '고장') and r10['ran'] == (now10 - dt.timedelta(hours=40)).isoformat(timespec='minutes'), r10
# 11. 저절로 생긴 노선도 칸은 손으로 적지 않아도 만드는 작업을 본다. 모르는 작업 이름은 지어내지 않는다
import tempfile
L = tempfile.mkdtemp(); os.makedirs(L + '/finance-map')
json.dump({'nodes': [dict(id='n1', name='새 앱', by='auto', run=[['prices-daily', '받기'], ['없는작업', '']]), dict(id='brief', name='브리프', by='auto', run=[])]}, open(L + '/finance-map/map.json', 'w'))
g = F.grown(L, ROOT)
assert list(g) == ['n1'] and [c['j'] for c in g['n1']] == ['prices-daily'] and F.grown(None, ROOT) == {}, g
# 12. 앞 회차가 빈손 성공이어도 마지막 회차가 실패면 정상이 아니다(fail_is_late, daily-soje)
R = tempfile.mkdtemp(); os.makedirs(R + '/state')
def soje(status):
    json.dump({'jobs': {'daily-soje': {'last_status': status, 'last_ok': '2026-12-31T21:06:00+09:00', 'last_end': '2026-12-31T21:12:00+09:00', 'fail_streak': int(status != 'ok')}}}, open(R + '/state/state-quick.json', 'w'))
    return F.check_one(dict(n='Daily', j='daily-soje', age_h=30), ROOT, None, R, dt.datetime(2026, 12, 31, 21, 30, tzinfo=F.KST))['state']
assert (soje('ok'), soje('fail')) == ('정상', '늦음')
print('통과')
