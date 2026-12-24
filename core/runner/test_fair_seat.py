#!/usr/bin/env python3
"""차례 공정 시험(12/24 신선도 — 석스님 "코드로 진행되는 것들은 멈추면 심각한거야..제대로 고쳐") — python3 core/runner/test_fair_seat.py → '통과 14'
오래 기다린 작업 우선 올리기(wait_boost)·잠금 맡아 두기(reserve_try·reserve_live). 네트워크·저장소 안 씀."""
import os, sys, tempfile, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import runner as R
K = R.KST; now = dt.datetime(2026, 12, 24, 11, 0, tzinfo=K)
R.SERVER.clear(); R.say = lambda *a, **k: None
assert R.wait_boost(('cron', now - dt.timedelta(minutes=61), []), {}, now) == 0   # 기본은 꺼짐
R.SERVER['wait_boost'] = {'on': True}
assert R.wait_boost(('cron', now - dt.timedelta(minutes=10), []), {}, now) == 0
assert R.wait_boost(('cron', now - dt.timedelta(minutes=61), []), {}, now) == 3
assert R.wait_boost(('cron', now - dt.timedelta(hours=9), []), {}, now) == 8            # 상한
assert R.wait_boost(('watch', None, []), {'pending': {'at': (now - dt.timedelta(minutes=45)).isoformat()}}, now) == 2
assert R.wait_boost(('watch', None, []), {'pending': {'at': 'x'}}, now) == 0             # 잘못된 값은 0
R.SERVER['wait_boost'] = {'off': True}; assert R.wait_boost(('cron', now - dt.timedelta(hours=3), []), {}, now) == 0
R.SERVER.clear()
# 잠금 맡아 두기 — 잠금 폴더를 임시로
tmp = tempfile.mkdtemp()
class _A: root = tmp; secrets = None; now = None
R.A = _A(); os.makedirs(os.path.join(tmp, 'locks'), exist_ok=True)
job = {'name': 'bu', 'repo': 'hangseokemail-spec.github.io', 'checkouts': [{'repo': 'seoks-ledger', 'link': '{tmp}/l'}]}
sched = {}
c_fresh = (0, 1, -4, '', 'bu', ('cron', now - dt.timedelta(minutes=5), []))
assert R.reserve_try({}, None, (0, 0, -4, '', 'bu', ('cron', now - dt.timedelta(minutes=40), [])), job, now) is None   # 90분 전엔 맡지 않음
assert R.reserve_try(sched, None, c_fresh, job, now) is None and 'reserve' not in sched   # 갓 밀린 정시 칸은 맡지 않음
c_old = (0, 0, -4, '', 'bu', ('cron', now - dt.timedelta(minutes=95), []))
rv = R.reserve_try(sched, None, c_old, job, now)
assert rv and sched['reserve']['keys'] == ['hangseokemail-spec.github.io@main', 'seoks-ledger@main']
assert R.reserve_try(sched, rv, c_old, dict(job, name='x'), now) is None                   # 한 번에 하나
jobs = {'bu': job}; sts = {'main': {'jobs': {'bu': {}}}}
R.lane_of = lambda j: 'main'
assert R.reserve_live(sched, sts, jobs, now + dt.timedelta(minutes=5))                     # 아직 유효
sts['main']['jobs']['bu']['last_start'] = (now + dt.timedelta(minutes=6)).isoformat()
assert R.reserve_live(sched, sts, jobs, now + dt.timedelta(minutes=7)) is None and 'reserve' not in sched   # 시작했으면 지움
R.reserve_try(sched, None, c_old, job, now)
sts['main']['jobs']['bu'].pop('last_start')
assert R.reserve_live(sched, sts, jobs, now + dt.timedelta(minutes=31)) is None             # 30분 지나면 지움
assert R.reserve_try({}, None, (0, -1, -4, '', 'bu', ('watch', None, [])), job, now)        # 굶은 작업은 바로 맡음
lk = R.take_locks(['job-bu'])
assert R.reserve_try({}, None, c_old, job, now) is None                                    # 이미 도는 중이면 맡지 않음
R.drop_locks(lk)
# 옛 자료(fresh_if)·기본 재시도
import io
lg = io.StringIO()
assert R.fresh_bad({}, tmp, dict(os.environ), lg) is None
assert R.fresh_bad({'fresh_if': 'exit 0'}, tmp, dict(os.environ), lg) is None
assert R.fresh_bad({'fresh_if': 'echo 늦은 종목 15; exit 3'}, tmp, dict(os.environ), lg) == '늦은 종목 15'
assert R.fresh_bad({'fresh_if': 'sleep 3', 'fresh_if_timeout': 1}, tmp, dict(os.environ), lg) is None   # 검사가 멈추면 성공 그대로
t1 = now; rec = {}
js = {}; res = {'ok': False, 'status': 'stale'}
assert R.retry_plan({'name': 's', 'cron': ['52 6 * * *']}, js, res, 'cron', t1, [], t1, rec) is False and js['pending']['retry'] == 'retry 1'
js = {'retry_n': 3}; assert R.retry_plan({'name': 's', 'cron': ['52 6 * * *']}, js, res, 'cron', t1, [], t1, {}) is True   # 3번 뒤 편지
js = {}; res = {'ok': False, 'status': 'fail'}
assert R.retry_plan({'name': 'f', 'cron': ['0 6 * * *']}, js, res, 'cron', t1, [], t1, {}) is False and js['pending']['not_before'] == (t1 + dt.timedelta(minutes=20)).isoformat()
js = {'retry_n': 1}; assert R.retry_plan({'name': 'f', 'cron': ['0 6 * * *']}, js, res, 'cron', t1, [], t1, {}) is False and 'pending' not in js   # 한 번 뒤엔 편지 없이(연달아 실패 회신이 맡음)
js = {}; assert R.retry_plan({'name': 'f', 'cron': ['*/10 * * * *']}, js, res, 'cron', t1, [], t1, {}) is False and 'pending' not in js   # 다음 칸이 곧이면 안 함
js = {}; assert R.retry_plan({'name': 'f', 'cron': ['0 6 * * *']}, js, res, 'watch', t1, [], t1, {}) is False and 'pending' not in js     # 감시 실패는 예전대로
js = {}; assert R.retry_plan({'name': 'f', 'cron': ['0 6 * * *'], 'no_retry': True}, js, res, 'cron', t1, [], t1, {}) is False and 'pending' not in js
print('통과 27')
