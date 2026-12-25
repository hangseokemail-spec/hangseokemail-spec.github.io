#!/usr/bin/env python3
"""미루는 시각·지금 줄 상태·기록 나누기·밤 감시 시험(12/22 오퍼스 5.6 점검 나). 네트워크 없음.  python3 core/runner/test_defer_state_log.py"""
import argparse
import datetime as dt
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R  # noqa: E402

at = lambda s: dt.datetime.fromisoformat(s + '+09:00')
N = 0


def ok(c, why):
    global N
    assert c, why
    N += 1


T = tempfile.mkdtemp()
try:
    os.makedirs(os.path.join(T, 'state', 'log'))
    R.A = argparse.Namespace(root=T, jobs=None, now=None, no_pull=False, no_push=True, secrets='/dev/null', branch=None, wait=False)
    two = ['08:45', '21:00']
    ok(R.defer_time(two, at('2026-12-22T07:08')) == at('2026-12-22T08:45'), '아침에 끊기면 08:45')
    ok(R.defer_time(two, at('2026-12-22T08:40')) == at('2026-12-22T21:00'), '5분 뒤면 다음 시각')
    ok(R.defer_time('21:00', at('2026-12-22T07:08')) == at('2026-12-22T21:00'), '글자 하나도 됨')
    ok(R.defer_time(two, at('2026-12-22T22:00')) == at('2026-12-22T22:10'), '다 지났으면 다음 날로 넘기지 않음')
    R.load_jobs()
    ok(R.heavy_cut({'heavy': True}, at('2026-12-22T06:38')) == (30.0, two) and R.heavy_cut({'heavy': True, 'defer_to': '10:05'}, at('2026-12-22T06:38'))[1] == '10:05', '작업표 목록·작업 칸')

    # 지금 줄의 상태만
    R.jdump({'jobs': {'b': {'last_ok': '2026-12-22'}, 'gone': {'last_end': '1', 'x': 1}}}, R.state_path('brief'))
    R.jdump({'jobs': {'b': {'init': '2026-12-01'}, 'gone': {'last_end': '2', 'x': 2}}}, R.state_path('main'))
    jobs = {'b': {'name': 'b', 'lane': 'brief'}, 'none': {'name': 'none'}}
    ok(R.job_states(jobs)['b'] == {'last_ok': '2026-12-22'} and R.job_states(jobs)['gone']['x'] == 2, '옛 줄 빈 칸이 안 덮음')
    ok(R.all_job_state('b', jobs) == {'last_ok': '2026-12-22'} and R.all_job_state('none', jobs) == {} and R.all_job_state('gone', jobs)['x'] == 2, '뒤잇기도 같은 상태')

    # 밤 감시
    J = {'name': 'c', 'cron': ['35 6 * * *', '45 7 * * *'], 'daily': True, 'daily_recheck': True, 'watch': [{'paths': ['x']}], 'watch_after_ok': '21:00'}
    R.watch_check = lambda lane, job, js, heads: heads
    js = {'init': '2026-12-01', 'last_ok_date': '2026-12-22', 'last_slot': at('2026-12-22T06:35').isoformat()}
    ok(R.due('main', J, js, ['w'], at('2026-12-22T07:10')) is None and js['pending']['night'], '오늘 성공했으면 밤으로')
    r = R.due('main', J, js, [], at('2026-12-22T07:46'))
    ok(r and r[0] == 'cron', '정시 칸은 막지 않음')
    st = {'jobs': {'c': js}}
    R.wr_beat = lambda *a, **k: None
    R.rec_start(st, J, r[1])
    ok('pending' not in js and js['night_watch']['night'], '도는 동안 맡아 둠')
    R.jdump(st, R.state_path('main'))
    R.rec_finish('main', J, 'cron', r[1], [], {'ok': True, 'status': 'skip'}, at('2026-12-22T07:46'))
    js = R.read_state('main')['jobs']['c']
    ok(js['pending']['not_before'] == at('2026-12-22T21:00').isoformat() and 'night_watch' not in js, '건너뛴 회차면 밤 몫을 되살림')
    ok(R.due('main', J, js, [], at('2026-12-22T10:16')) is None and R.due('main', J, js, [], at('2026-12-22T21:01'))[0] == 'watch', '낮엔 안 돌고 밤에 돎')
    js = {'init': '2026-12-01', 'last_ok_date': '2026-12-21', 'last_slot': at('2026-12-22T07:45').isoformat()}
    ok(R.due('main', J, js, ['w'], at('2026-12-22T10:16'))[0] == 'watch', '오늘 성공이 없으면 바로')

    # 기록 나누기
    to = os.path.join(T, 'runner_log.jsonl')
    L = [json.dumps({'job': 'a', 'start': f'{d}T01:00:00+09:00'}) for d in ('2026-11-29', '2026-12-01', '2026-12-13', '2026-12-14', '2026-12-22')] + ['깨진 줄']
    open(to, 'w').write('\n'.join(L) + '\n')
    m = os.path.join(T, 'runner_log', '2026-12.jsonl')
    ok(R.split_log(to, at('2026-12-22T23:57')) == 3 and open(to).read().splitlines() == L[3:] and open(m).read().splitlines() == L[1:3], '8일 넘은 줄은 달 파일로')
    ok(R.split_log(to, at('2026-12-23T00:37')) == 0, '하루치만 묵으면 그대로')
    open(to, 'w').write('\n'.join(L) + '\n')
    R.split_log(to, at('2026-12-22T23:57'))
    ok(len(open(m).read().splitlines()) == 2, '다시 해도 겹치지 않음')
finally:
    shutil.rmtree(T, ignore_errors=True)
print('통과', N)
