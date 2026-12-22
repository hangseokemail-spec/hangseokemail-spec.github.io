#!/usr/bin/env python3
"""COT 1주 변화·3년 위치 시험(12/22 다8) — python3 core/data/test_cot.py [--live]"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import macro_us as M  # noqa: E402

n = 0


def ok(c, what):
    global n
    assert c, what
    n += 1


# 2026-12 실제 줄(S&P500 레버리지 펀드): 12/14 다음이 12/16 — CFTC 주 2회 공개 시작
R = [('2026-12-01', -11.86), ('2026-12-08', -10.61), ('2026-12-14', -6.28), ('2026-12-16', -6.66)]
c = M.cot_card(R)
ok((c['chg_1w'], c['chg_from']) == (3.95, '2026-12-08'), c)
c = M.cot_card(R[:3])
ok((c['chg_1w'], c['chg_from']) == (4.33, '2026-12-08'), c)          # 6일 앞
c = M.cot_card(R + [('2026-12-21', -5.0)])
ok((c['chg_1w'], c['chg_from']) == (1.28, '2026-12-14'), c)          # 월요일은 지난 월요일과(7일 — 5일 앞 12/16 아님)
c = M.cot_card([R[0], R[3]])
ok(c['chg_1w'] is None and c['chg_from'] is None, c)                 # 빠진 주는 2주 변화를 1주로 적지 않음
ok(M.cot_card(R[:1])['chg_1w'] is None and M.cot_card([]) is None, '줄 하나·없음')
ok(M.week_prev([('2026-12-08', 1), ('2026-12-10', 2), ('2026-12-16', 3)])[0] == '2026-12-08', '6일·8일이 같은 거리면 더 앞선 쪽')
# 3년 위치는 줄 수가 아니라 날짜로 — 3년보다 앞선 큰 값은 안 셈, 주 2회가 되어도 3년치를 다 봄
d0 = dt.date(2026, 12, 16)
L = [((d0 - dt.timedelta(days=7 * k)).isoformat(), 100.0 if 7 * k > 1096 else float(-k)) for k in range(200, -1, -1)]
ok(M.cot_card(L)['pos_3y'] == M.pct_rank([v for d, v in L if v < 100], 0.0), '3년 앞 값이 섞이지 않음')
if '--live' in sys.argv:
    b = M.b_cot('2023-01-01')['board']
    for k, v in b.items():
        x = v['lev_net_pct']
        print(k, x['date'], x['value'], x['chg_1w'], x['chg_from'], x['pos_3y'])
print(f'COT 시험 {n}개 통과')
