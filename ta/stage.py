"""추세의 자리: 이 종목이 지금 추세의 어디에 있고, 어느 값을 넘거나 깨면 무엇을 하나. 표준 라이브러리만 쓴다.

추세는 ta-2 초록불이 (빨간불 뒤) 처음 켜진 날 시작해 파는 선 아래로 마감한 날 끝난다. 규칙과 확률표는 trend/PROTOCOL.md에서
시험한 것과 같은 계산이다(frozen.json). 크게 다칠 위험의 점수(score.py)와 섞지 않는다.
"""
import json
import math
import os

import rules as R

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, 'trend', 'frozen.json'), encoding='utf-8') as _f:
    TABLE = json.load(_f)['table']                       # [시장 꺼짐, 켜짐][파는 선에서 고점까지 열 칸] → 새 고점에 먼저 닿은 비율
SEED, TURN, LOAD, TRIM, HOLD, END = 'seed', 'turn', 'load', 'trim', 'hold', 'end'
NAME = {SEED: '준비 중', TURN: '막 오르기 시작', LOAD: '계속 오르는 중', TRIM: '조정 시작', HOLD: '조정 중', END: '추세 끝남'}
FRESH, CUT, NEW = 20, 5, 10                               # 막 시작한 추세, 덜어 낼 때로 보는 날수, 다시 오름으로 보는 새 고점의 날수
DEEP = 3                                                  # 조정 = 고점에서 ATR 세 배


def atr(h, l, c, n=20):
    out, a = [], h[0] - l[0]
    for i in range(len(c)):
        if i:
            a += (max(h[i], c[i - 1]) - min(l[i], c[i - 1]) - a) / n
        out.append(a)
    return out


def market_on(c):
    """시장 스위치: 지수가 200일 평균 아래로 3% 내려가면 끄고, 위로 1% 올라오면 켠다. (켜짐, 이어진 날, 끄거나 켜는 값)"""
    s, on, k = R.sma(c, 200), None, 0
    for v, m in zip(c, s):
        if m is None:
            continue
        x = v > m if on is None else False if v < .97 * m else True if v > 1.01 * m else on
        k = k + 1 if x == on else 1
        on = x
    return dict(on=on, days=k, flip=s[-1] * (.97 if on else 1.01), sma200=s[-1], close=c[-1])


def chance(close, line, peak, on):
    """새 고점과 파는 선 가운데 새 고점에 먼저 닿은 과거의 비율. 칸 사이는 곧게 잇는다."""
    x = max(0., min(1., (close - line) / (peak - line))) * 10 - .5
    t = TABLE[1 if on else 0]
    i = max(0, min(8, math.floor(x)))
    return max(0., min(1., t[i] + (t[i + 1] - t[i]) * max(0., min(1., x - i))))


def strength(c):
    """추세의 힘: 1년 전에서 한 달 전까지의 오름(힘)과, 90일 동안 곧게 오른 정도(곧음). 순위는 목록을 만들 때 매긴다."""
    n = 90
    y = [math.log(v) for v in c[-n:]]
    mx, my = (n - 1) / 2, sum(y) / n
    sxy, sxx, syy = sum((i - mx) * (v - my) for i, v in enumerate(y)), sum((i - mx) ** 2 for i in range(n)), sum((v - my) ** 2 for v in y)
    b = sxy / sxx
    return dict(mom=c[-21] / c[-252] - 1, slope=math.exp(min(252 * b, 5)) - 1, fit=b * sxy / max(syy, 1e-12) if b > 0 else 0.)


def find(b, on=True):
    """일봉 → 추세의 자리. 마지막 봉의 종가까지만 본다."""
    c, h, l, d = b['close'], b['high'], b['low'], b['date']
    st, s200, hi, a = R.states(c), R.sma(c, 200), R.rolling_max(c, 252), atr(h, l, c)
    start = cor = back = None                              # 추세가 시작한 날, 조정이 시작한 날, 눌림 뒤 다시 오른 날
    pk = dip = 0
    seen = False
    for i in range(R.MIN_BARS, len(c)):
        if start is None and st[i] == R.BUY:
            start, cor, seen = i, None, seen or i > R.MIN_BARS
        if st[i] == R.AVOID:
            start = cor = back = None
            seen = True
        if start is None:
            continue
        if cor is None and c[i] <= hi[i] - DEEP * a[i] and c[i - 1] > hi[i - 1] - DEEP * a[i - 1]:      # 고점 가까이 있다가 내려온 날만
            cor, pk = i, hi[i]
        elif cor is not None and c[i] > pk:
            cor = None
        ten = max(c[i - NEW + 1:i + 1])
        if c[i] < max(c[i - 19:i + 1]) - DEEP * a[i] or c[i] < sum(c[i - 49:i + 1]) / 50:
            dip = i
        if st[i] == R.BUY and c[i] >= ten and i - dip <= NEW and c[i] > c[i - 1]:
            back = i
    i, lv = len(c) - 1, R.next_day_levels(c)
    line, peak = lv['sell'], pk if cor is not None else hi[i]
    out = dict(close=c[i], peak=peak, line=line, atr=a[i], cut=peak - DEEP * a[i], days=i - start + 1 if start is not None else 0, since=d[start] if start is not None else None, more=start is not None and not seen,
               ten=max(c[-(NEW - 1):]), **strength(c))
    if start is None:
        out['stage'] = END if st[i] == R.AVOID else SEED
        k = i
        while k > R.MIN_BARS and (st[k - 1] == R.AVOID) == (st[i] == R.AVOID):
            k -= 1
        out['days'] = i - k + 1
        return out
    out['gain'] = c[i] / c[start] - 1
    if cor is not None:
        out.update(stage=TRIM if i - cor < CUT else HOLD, cor_days=i - cor + 1, drop=c[i] / pk - 1, p=chance(c[i], line, pk, on))
    else:
        out['stage'] = TURN if out['days'] <= FRESH and not out['more'] else LOAD
        out['back'] = back is not None and i - back < 3
    out['room'] = c[i] / line - 1
    return out


def score(r, pct_mom, pct_line):
    """추세 점수 0~100: 힘의 순위 60, 곧음의 순위 40. 추세가 살아 있는 종목끼리 줄 세우는 자이며 오를 확률이 아니다."""
    return round(60 * pct_mom + 40 * pct_line, 1)


def share(r, on, buy):
    """계획한 몫 가운데 오늘 들고 있을 몫. 조정이면 3분의 2, 시장이 꺼지면 절반(둘이 겹치면 적은 쪽), 추세가 없으면 0.
    buy: 지금 새로 사도 되는 초록불인가. (가진 사람, 새로 사는 사람)"""
    if r['stage'] in (SEED, END):
        return 0., 0.
    x = min(1. if on else .5, 2 / 3 if r['stage'] in (TRIM, HOLD) else 1.)
    return x, x if buy else 0.


PART = {1.: '전부', 2 / 3: '3분의 2', .5: '절반'}


def plan(r, on, need, m):
    """미리 정해 두는 값: [방향, 값, 할 일]. 모두 종가 기준이고 다음 장이 열릴 때 움직인다."""
    s, full = r['stage'], '계획한 금액을 모두' if on else '계획한 금액의 절반만'
    sell = ['down', r['line'], '추세가 끝난 것입니다. 남은 것을 모두 팝니다.']
    gone = ['down', r['line'], '상승세가 꺾인 것입니다. 매수 계획을 접고 다시 기다립니다.']
    if s == END:
        return [['up', need, f'매수 조건이 다시 채워지기 시작합니다. "사도 됨"으로 바뀌면 {full} 삽니다.']]
    if s == SEED and need <= r['close'] * 1.0005:
        return [['up', r['close'], f'가격 조건은 채웠습니다. 평균선까지 따라와 "사도 됨"으로 바뀌면 다음 장에 {full} 삽니다.'], gone]
    if s == SEED:
        return [['up', need, f'나머지 조건까지 채워 "사도 됨"으로 바뀌면 다음 장에 {full} 삽니다.'], gone]
    if s in (TRIM, HOLD):
        return [['up', r['peak'], '조정이 끝난 것입니다. ' + ('팔았던 3분의 1을 다시 삽니다.' if on else '팔았던 물량은 시장이 상승 추세로 돌아선 뒤에 다시 삽니다.')], sell]
    x = [['up', r['ten'], '쉬었다가 다시 오르는 구간입니다. 계획보다 덜 샀다면 이때 더 삽니다.']] if not r.get('back') and r['ten'] < r['peak'] else []
    return x + [['down', r['cut'], '조정에 들어선 것입니다. 이익 중이면 3분의 1을 팔고 나머지는 계속 보유합니다.'], sell]


def say(r, on, buy):
    """[없는 사람에게, 가진 사람에게]"""
    s, (h, n) = r['stage'], share(r, on, buy)
    if s == SEED:
        return ['추세가 아직 시작되지 않았습니다. 기다립니다.', '추세가 시작되기 전입니다. 더 사지 않습니다.']
    if s == END:
        return ['추세가 끝난 상태입니다. 사지 않습니다.', '추세가 끝났습니다. 팝니다.']
    a = {TURN: '막 시작한 추세입니다', LOAD: '추세가 이어지고 있습니다', TRIM: '조정에 막 들어섰습니다', HOLD: '조정 중이고, 추세는 아직 살아 있습니다'}[s]
    return [f'{a}. ' + ('채우지 못한 상승세 조건이 있어 새로 사지는 않습니다.' if not n else '계획한 금액을 다 사도 됩니다.' if n == 1 else f'사더라도 계획한 금액의 {PART[n]}만 삽니다.'),
            f'{a}. ' + ('들고 갑니다.' if h == 1 else f'{PART[h]}{"은" if h == .5 else "는"} 들고 {"버팁니다" if s in (TRIM, HOLD) else "갑니다"}.')]
