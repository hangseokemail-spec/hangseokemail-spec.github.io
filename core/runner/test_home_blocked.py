#!/usr/bin/env python3
"""집 PC에 다시 묻기 시험 — 꺼진 PC에 되묻느라 되찾은 시각이 새로 적혀 굶음 규칙(120분)에 못 닿던 것(12/26). python3 core/runner/test_home_blocked.py"""
import datetime as dt, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R

NOW = dt.datetime(2026, 12, 26, 11, 0, tzinfo=dt.timezone(dt.timedelta(hours=9)))
JOB, n = {'name': 'macro-eia', 'home_first': True}, 0


def back(m, why='no_claim'):
    return {'pending': {'why': 'cron', 'home_tried': True, 'back_why': why, 'took_back': (NOW - dt.timedelta(minutes=m)).isoformat()}}


def ck(name, got, want):
    global n
    assert got is want, (name, got)
    n += 1


for alive in ([], [{'device': 'pc'}]):
    R.home_alive = lambda now, a=alive: a
    ck('처음은 묻는다', R.home_blocked({'pending': {'why': 'cron'}}, NOW), False)
    ck('집에서 실패한 것은 서버', R.home_blocked(back(45, 'home_failed'), NOW), True)
    ck('되찾은 지 10분은 아직', R.home_blocked(back(10), NOW), True)
    ck('되찾은 지 45분은 켜진 PC가 있을 때만 다시', R.home_blocked(back(45), NOW), not alive)
    ck('120분 넘으면 서버 맨 앞', R.home_blocked(back(130), NOW), True)
ck('120분 넘으면 굶은 차례', R.starved(JOB, back(130), NOW), True)
ck('120분 전에는 보통 차례', R.starved(JOB, back(100), NOW), False)

# 꺼진 PC로 시간 흐름: 되찾은 뒤 5분마다 봐도 다시 묻지 않고 120분 뒤 굶은 차례가 된다
R.home_alive = lambda now: []
js = back(0); t = NOW; asked = 0
while not R.starved(JOB, js, t):
    t += dt.timedelta(minutes=5)
    asked += not R.home_blocked(js, t)
    assert t < NOW + dt.timedelta(hours=4), '굶은 차례에 못 닿음'
ck('다시 묻지 않음', asked == 0, True)
# 아스트라 검토(12/26)에서 빠졌다고 짚은 경우: 꺼졌다 다시 켜진 PC, 30분·120분 정각, 이유가 없는 옛 기록
R.home_alive = lambda now: [{'device': 'pc'}]
ck('다시 켜지면 묻는다', R.home_blocked(back(45), NOW), False)
ck('30분 정각', R.home_blocked(back(30), NOW), False)
ck('120분 정각', R.home_blocked(back(120), NOW), False)
old = {'pending': {'why': 'cron', 'home_tried': True, 'at': (NOW - dt.timedelta(minutes=45)).isoformat()}}
ck('옛 기록은 at으로', R.home_blocked(old, NOW), False)
R.home_alive = lambda now: []
ck('옛 기록도 꺼진 PC에는 안 묻는다', R.home_blocked(old, NOW), True)
print(f'home_blocked 시험 통과 {n}')
