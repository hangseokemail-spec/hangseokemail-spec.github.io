"""점수: 판정(rules.py)을 0~100점으로 옮겨 순서를 매긴다. 근거와 배점은 research/score_check.py → score.json.

사는 점수: 70점부터 '사도 됩니다', 40점부터 '기다리세요', 그 아래는 '사지 마세요'.
파는 점수: 70점부터 '파세요', 그 아래는 '계속 보유'.
높을수록 크게 다칠 위험이 낮다(사는 점수)·높다(파는 점수)는 뜻이지, 많이 오른다는 뜻이 아니다.
"""
import bisect
import json
import os

import rules as R

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'score.json'), encoding='utf-8') as f:
    FIT = json.load(f)
VERSION = FIT['version']
BASE = {R.BUY: 70, R.WAIT: 40, R.EDGE: 40, R.AVOID: 0}


def place(x, knots):
    """x가 과거 분포에서 몇 번째 자리인가(0~1). knots는 같은 간격의 분위수."""
    k = bisect.bisect_right(knots, x)
    if k == 0:
        return 0.
    if k == len(knots):
        return 1.
    lo, hi = knots[k - 1], knots[k]
    return (k - 1 + (x - lo) / (hi - lo)) / (len(knots) - 1)


def parts(state, gap, vol, days):
    """(사는 점수 항목, 파는 점수 항목). 항목은 [이름, 점수, 만점]. gap은 종가÷파는 선−1, vol은 60일 하루 변동, days는 선 아래로 지낸 날."""
    v = place(vol, FIT['vol'])
    under = state == R.AVOID
    g = place(gap, FIT['under' if under else 'over'])
    calm, near = (20, 10) if state in (R.BUY, R.AVOID) else (19, 10)          # 노란불은 70점에 닿지 않는다
    buy = [['상승세 조건', BASE[state], 70], ['조용한 움직임', calm * (1 - v), calm], ['선 바로 아래' if under else '파는 선까지 가까움', near * (g if under else 1 - g), near]]
    sell = [['파는 선 이탈', 70, 70], ['거친 움직임', 20 * v, 20], ['선 아래에 머문 기간', 10 * min(days, 60) / 60, 10]] if under else \
           [['파는 선 이탈', 0, 70], ['거친 움직임', 20 * v, 20], ['파는 선까지 가까움', 19 * (1 - g), 19]]
    return [[n, round(p, 1), m] for n, p, m in buy], [[n, round(p, 1), m] for n, p, m in sell]


def total(p):
    return round(sum(x[1] for x in p), 1)


def scores(a, vol):
    """analyze() 결과 → 공통 형식의 scores."""
    gap, days = a['close'] / a['sell'] - 1, a['since_days'] if a['state'] == R.AVOID else 0
    b, s = parts(a['state'], gap, vol, days)
    k, move = sum(a['checks']), f'하루에 보통 {vol * 100:.1f}% 움직입니다.'
    far = f'종가가 파는 선보다 {abs(gap) * 100:.1f}% {"위" if gap >= 0 else "아래"}입니다.'
    tx = {'상승세 조건': f'네 조건 가운데 {k}가지가 맞습니다.', '조용한 움직임': move, '거친 움직임': move, '파는 선까지 가까움': far, '선 바로 아래': far,
          '파는 선 이탈': far, '선 아래에 머문 기간': f'선 아래로 내려온 지 {days}거래일째입니다.'}
    f = lambda p: dict(value=total(p), rank=None, of=None, parts=[dict(name=n, points=v, max=m, text=tx[n]) for n, v, m in p])
    return dict(buy=f(b), sell=f(s))
