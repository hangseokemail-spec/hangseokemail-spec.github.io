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

# 12/27: 켜졌다는데 잇달아 안 잡는 PC에는 잠시 묻지 않는다
import json, tempfile
tmp = tempfile.mkdtemp()
os.makedirs(os.path.join(tmp, 'state', 'log'))
R.root = lambda *a: os.path.join(tmp, *a)


def quiet(*rows):
    with open(R.root('state', 'log', 'home-takeback.jsonl'), 'w', encoding='utf-8') as f:
        for m, w in rows:
            f.write(json.dumps({'job': 'x', 'took_back': (NOW - dt.timedelta(minutes=m)).isoformat(), 'why': w}) + '\n')
    R._QUIET['at'] = None
    return R.home_quiet(NOW)


N3 = [(12, 'no_claim'), (9, 'no_claim'), (5, 'no_claim')]
ck('기록이 없으면 묻는다', quiet(), False)
ck('잇달아 세 번이면 쉰다', quiet(*N3), True)
ck('두 번은 아직', quiet(*N3[1:]), False)
ck('그 사이 잡아서 끝냈으면 묻는다', quiet(N3[0], N3[1], (7, 'home_done'), N3[2]), False)
ck('집에서 실패한 것은 안 잡은 것이 아니다', quiet(N3[0], N3[1], (5, 'home_failed')), False)
ck('마지막에서 30분이 지나면 다시 묻는다', quiet((40, 'no_claim'), (35, 'no_claim'), (31, 'no_claim')), False)
ck('한 시간 넘게 벌어진 세 번은 세지 않는다', quiet((90, 'no_claim'), (9, 'no_claim'), (5, 'no_claim')), False)
quiet(*N3)
R.home_window, R.home_alive = (lambda now: True), (lambda now: [])
ck('쉬는 동안은 home_first도 서버가 바로', R.home_wanted(JOB, NOW), False)
quiet()
ck('쉬지 않을 때는 전처럼 묻는다', R.home_wanted(JOB, NOW), True)
print(f'home_blocked 시험 통과 {n}')
