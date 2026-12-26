#!/usr/bin/env python3
"""API 실행기가 계정 B 정기 예약만 대신하는지 — 돈 안 드는 시험(호출·선점·푸시 없음)."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_exec as X  # noqa: E402

K = X.KST
CLAIM, T = {}, [None]
X.now = lambda: T[0]
X.claim_rec = lambda k: CLAIM.get(k)
X.b_recent = lambda n, minutes=15: False
X.b_limited = lambda: False
TXT = '- 할 때: {} KST 이후\n- 실행: B 먼저(…)\n'
M, N = '20261225-2130-해석실-miss-20261225', '20261225-2240-해석실-night-20261225'
S = '20261226-0930-예약대타-석코노미제작-20261226'


def why(name, t, text=''):
    T[0] = dt.datetime.fromisoformat(t).replace(tzinfo=K)
    return X.why_take(name, text)


ok = []
ok.append(not why(M, '2026-12-25T21:55'))                       # 30분 전 — B 몫
ok.append(bool(why(M, '2026-12-25T22:01')))                     # 밤 30분 지나도 B가 안 잡음 → 대신
ok.append(bool(why(N, '2026-12-25T23:11')))
CLAIM['b-' + N] = {'by': 'B 실행기(즉시) 22:41', 'until': '2026-12-25T23:41+09:00'}
ok.append(not why(N, '2026-12-25T23:20'))                       # B가 하는 중
ok.append(not why(N, '2026-12-25T23:45'))                       # 만료 직후 10분
ok.append(bool(why(N, '2026-12-25T23:55')))                     # B가 하다 끊김 → 대신
ok.append(not why(S, '2026-12-26T10:50') and bool(why(S, '2026-12-26T11:01')))   # 낮 90분
ok.append(not why('20261225-1900-금융-어떤일', '2026-12-25T23:55', '- 실행: API\n'))   # 예약이 아닌 일은 12월 동안 그대로 멈춤
T[0] = dt.datetime(2026, 12, 25, 22, 1, tzinfo=K)
ok.append(X.due(TXT.format('2026-12-25 21:30')) and not X.due(TXT.format('2026-12-25 22:40')))
ok.append(not X.due('- 실행: B만\n'))
print('예약 대신하기 시험', '통과' if all(ok) else f'실패 {ok}')
sys.exit(0 if all(ok) else 1)
