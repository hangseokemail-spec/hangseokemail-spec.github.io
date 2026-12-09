import sys, datetime as dt, types, os, tempfile
sys.path.insert(0, 'core/runner')
import runner as R
R.A = types.SimpleNamespace(jobs=None, root=tempfile.mkdtemp())
_, jobs = R.load_jobs()
K = R.KST
def T(hm): h, m = map(int, hm.split(':')); return dt.datetime(2026, 12, 11, h, m, 5, tzinfo=K)
ok = True
def chk(label, got, want):
    global ok
    g = got.strftime('%H:%M') if got else None
    flag = 'OK' if g == want else 'FAIL'; ok &= flag == 'OK'
    print(f'{flag} {label}: {g} (기대 {want})')
# 1) 긴 작업은 창 안에서 미룸, 브리프·배포는 그대로
for n, hm, want in [('yf-est', '08:10', '08:35'), ('api-exec', '08:10', '08:35'), ('hq-letter-api', '08:19', '08:35'),
                    ('stock-data', '08:12', '08:35'), ('api-exec', '07:54', None), ('api-exec', '08:04', '08:35'), ('yf-est', '08:45', '08:48'),
                    ('brief-lock', '08:20', None), ('brief-release', '08:27', None), ('deploy-site', '08:22', None),
                    ('feed-macro', '08:16', None), ('fresh-gate-brief', '08:15', None)]:
    chk(f'hold {n} @{hm}', R.hold_until(jobs[n], T(hm)), want)
# 일요일·월요일(발행 없음)은 안 막음
chk('hold yf-est 12/13(일) 08:10', R.hold_until(jobs['yf-est'], dt.datetime(2026, 12, 13, 8, 10, tzinfo=K)), None)
# 2) 08:20 회차가 못 돌았을 때 08:24에 brief-lock이 차례가 되고, deploy-site 감시보다 앞
now = T('08:24')
js = {'init': T('07:00').isoformat(), 'last_slot': dt.datetime(2026, 12, 11, 8, 17, tzinfo=K).isoformat()}
r = R.due('signal', jobs['brief-lock'], js, {}, now, None)
print('due brief-lock @08:24:', r[0], r[1].strftime('%H:%M') if r and r[1] else None)
ok &= bool(r) and r[0] == 'cron' and r[1].strftime('%H:%M') == '08:23'
def key(n, why, slot):
    return (R.morning_rank(now, n), 0 if why != 'cron' else 1, -jobs[n].get('priority', 0), slot, n)
c = sorted([key('deploy-site', 'watch', ''), key('brief-lock', 'cron', r[1].isoformat()), key('card-sync', 'watch', '')])
print('차례:', [x[-1] for x in c]); ok &= c[0][-1] == 'brief-lock'
# 3) 08:20 회차가 돌다 실패하면 retry가 08:23 뒤로 다시 줄 세움
js2 = {'init': T('07:00').isoformat()}
rec = {}
gave = R.retry_plan(jobs['brief-lock'], js2, {'ok': False}, 'cron', T('08:20'), [], T('08:20'), rec)
r2 = R.due('signal', jobs['brief-lock'], js2, {}, T('08:24'), None)
print('실패 뒤 재시도:', rec.get('retry_at'), '→ 08:24 차례', r2 and r2[0])
ok &= (not gave) and rec.get('retry_at') == '2026-12-11T08:23+09:00' and js2['pending'].get('retry') == 'retry 1'
# cron 없는 시험용 작업으로 재시도 pending만 차례를 만드는지
jt = dict(jobs['brief-lock']); jt.pop('cron'); js3 = {'init': T('07:00').isoformat()}
R.retry_plan(jt, js3, {'ok': False}, 'cron', T('08:20'), [], T('08:20'), {})
ok &= R.due('signal', jt, js3, {}, T('08:22'), None) is None and bool(R.due('signal', jt, js3, {}, T('08:24'), None))
# 경계: 08:04에 시작하는 20분 작업도 막힘, 다른 저장소 작업은 안 막힘, 08:40 판 없으면 더 미룸
chk('hold 20분 작업 @07:57', R.hold_until(dict(jobs['yf-est'], cron=[], est_min=20), T('07:57')), None)
chk('hold 20분 작업 @08:04', R.hold_until(dict(jobs['yf-est'], est_min=20), T('08:04')), '08:35')
other = next(j for j in jobs.values() if j.get('repo') not in (None, 'hangseokemail-spec.github.io') and not j.get('checkouts') and j.get('timeout_min', 30) > 10)
chk(f"hold 다른 저장소 {other['name']} @08:10", R.hold_until(other, T('08:10')), None)
chk('hold yf-est @08:40 판 없음', R.hold_until(jobs['yf-est'], T('08:40')), '08:43')
os.makedirs(os.path.join(R.A.root, 'hub/core/brief/locked'), exist_ok=True); open(os.path.join(R.A.root, 'hub/core/brief/locked/2026-12-11.json'), 'w').write('{}')
chk('hold yf-est @08:40 판 있음', R.hold_until(jobs['yf-est'], T('08:40')), None)
print('결과:', '모두 통과' if ok else '실패 있음'); sys.exit(0 if ok else 1)
