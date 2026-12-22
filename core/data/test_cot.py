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
# 12/22 다8 두 번째(아스트라) — 3년 위치는 달력 3년·주마다 한 표본, 1주 변화 경계
ok(M.week_prev([('2026-12-11', 1), ('2026-12-07', 2), ('2026-12-16', 3)][::1]) is None, '5일·9일 앞만 있으면 빈칸')
ok(M.week_prev([('2026-12-28', 1), ('2026-12-30', 2), ('2027-01-04', 3)])[0] == '2026-12-28', '해가 바뀌어도 7일 앞')
W = M.cot_weeks
ok(W([('2026-12-29', 1), ('2026-12-31', 2), ('2027-01-01', 3), ('2027-01-04', 4), ('2027-01-06', 5)]) == [3, 5], '연말 ISO 주(2026-W53은 12/28~1/3) — 주마다 마지막 보고')
ok(W([('2024-02-29', 9), ('2024-03-01', 9), ('2024-03-04', 1), ('2027-03-01', 2)]) == [1, 2], '윤일 없는 3년: 2027-03-01 → 하한 2024-03-01 당일은 뺌(1096일 컷은 넣었음)')
ok(W([('2025-02-28', 9), ('2025-03-03', 1), ('2028-02-29', 2)]) == [1, 2], '2월 29일의 3년 앞 대응일은 2월 28일(그날은 뺌)')
ok(W([('2025-02-28', 9), ('2025-03-03', 1), ('2028-02-28', 2)]) == [1, 2] and W([('2025-02-27', 9), ('2025-02-28', 1), ('2028-02-27', 2)]) == [1, 2], '윤일을 낀 3년')
# 주 1회 2년(낮은 값) + 주 2회 1년(높은 값): 두 배로 세면 위치가 낮게 나온다
E = dt.date(2028, 12, 20)
S = [((E - dt.timedelta(days=7 * k)).isoformat(), 0.0 if k >= 52 else 10.0) for k in range(155, -1, -1)]
S2 = sorted(S + [((E - dt.timedelta(days=7 * k + 2)).isoformat(), 10.0) for k in range(52)])
S, S2 = S[:-1] + [(E.isoformat(), 5.0)], S2[:-1] + [(E.isoformat(), 5.0)]
ok(M.COT_3Y == 'v1' and M.cot_card(S2)['pos_3y'] < M.cot_card(S)['pos_3y'], '1/21까지 공식은 옛 방식(보고 건마다)')
M.COT_3Y = 'v2'
ok(len(S2) == len(S) + 52 and M.cot_card(S2)['pos_3y'] == M.cot_card(S)['pos_3y'] == round(100 * 105 / 156, 1), f"주 2회가 섞여도 3년 위치가 같음 ({M.cot_card(S2)['pos_3y']})")
ok(M.cot_card(S[-51:])['pos_3y'] is None and M.cot_card(S[-52:])['pos_3y'] is not None, '52주가 안 되면 3년 위치를 비움')
M.COT_3Y = 'v1'
if '--live' in sys.argv:
    b = M.b_cot('2023-01-01')['board']
    for k, v in b.items():
        x = v['lev_net_pct']
        print(k, x['date'], x['value'], x['chg_1w'], x['chg_from'], x['pos_3y'])
print(f'COT 시험 {n}개 통과')
