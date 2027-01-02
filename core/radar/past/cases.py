#!/usr/bin/env python3
"""지금과 비슷했던 과거를 코드로 세기(1/1 석스님 "기업 top100에도 과거 사례랑 엮어서 지금을 말하니까 좀 더 근거가 탄탄한 느낌").

회사마다 이번 분기에 어떤 흐름이 걸렸는지 보고, 같은 회사의 옛 분기에서 같은 흐름이 시작된 때를 모두 찾아 1년 뒤를 견준다.
- 흐름의 뜻(RULES)은 결과를 보기 전에 정해 두고 회사마다 바꾸지 않는다
- 숫자는 그때 처음 발표된 값(quarters.py)
- 그대로 된 때와 아닌 때를 함께 적고, 같은 회사의 아무 분기 뒤와도 견준다
- 1년이 겹치지 않게 센다: 앞서 센 때에서 네 분기가 지나야 새로 센다
- 묶는 것은 같은 업종의 경쟁 회사까지만
AI를 부르지 않는다.
"""
import bisect

from quarters import day, margin, series, yoy

NEED = 3            # 제 회사의 옛 사례가 이보다 적으면 싣지 않는다
FRESH = 4           # 시작된 지 한 해가 넘은 흐름은 새 소식이 아니다
HOLD = 120          # 발표 다음 첫 종가에서 이만큼 거래일 뒤의 주가


def prepare(cfs):
    q = series(cfs)
    for i, o in enumerate(q):
        o.update(g=yoy(o, 'rev'), om=margin(o, 'op'), ig=yoy(o, 'inv'), cg=yoy(o, 'capex'), og=yoy(o, 'op'), cr=margin(o, 'capex'))
    return q


def step(q, i, n):
    """n분기 떨어진 분기. 사이가 비어 있으면 None"""
    j = i + n
    if not 0 <= j < len(q):
        return None
    return q[j] if abs((day(q[j]['end']) - day(q[i]['end'])).days - 91 * n) <= 25 else None


def back(q, i, n, k):
    """지난 n분기의 값. 하나라도 비면 None"""
    v = [step(q, i, -j) for j in range(n)]
    v = [x and x[k] for x in v]
    return None if any(x is None for x in v) else v


def faster(q, i):
    g = back(q, i, 4, 'g')
    return bool(g) and g[0] > g[1] > g[2] > g[3] and g[0] >= 10


def slower(q, i):
    g = back(q, i, 4, 'g')
    return bool(g) and g[0] < g[1] < g[2] < g[3] and g[3] - g[0] >= 5 and g[0] > 0


def stock(q, i):
    o = q[i]
    return o['g'] is not None and o['ig'] is not None and o['ig'] > 0 and o['ig'] - o['g'] >= 10


def peak(q, i):
    o, p = q[i], [x['om'] for x in q[max(0, i - 20):i] if x['om'] is not None]
    return o['om'] is not None and o['om'] > 0 and len(p) >= 12 and o['om'] >= max(p)


def thin(q, i):
    o = q[i]
    return o['g'] is not None and o['g'] >= 5 and o['og'] is not None and o['og'] < 0


def drop(q, i):
    g = back(q, i, 2, 'g')
    return bool(g) and g[0] < 0 <= g[1]


def again(q, i):
    g = back(q, i, 2, 'g')
    return bool(g) and g[1] <= 0 < g[0]


def build(q, i):
    o, p = q[i], [x['cr'] for x in q[max(0, i - 12):i] if x['cr'] is not None]
    return o['cg'] is not None and o['cg'] >= 50 and len(p) >= 8 and o['cr'] >= max(p)


# 이름: (거는 조건, 1년 뒤 보는 것, 그대로 됐나, 무엇이 걸렸나, 그대로 된 때의 말, 아닌 때의 말)
RULES = {
    'faster': (faster, 'g', lambda a, b: b['g'] >= 10, '매출 증가율이 세 분기 이어 빨라졌다', '1년 뒤에도 두 자릿수로 늘었다', '1년 뒤 증가율이 10%에 못 미쳤다'),
    'slower': (slower, 'g', lambda a, b: b['g'] < a['g'], '매출 증가율이 세 분기 이어 낮아졌다', '1년 뒤 증가율이 더 낮아졌다', '1년 뒤 증가율이 되살아났다'),
    'stock': (stock, 'g', lambda a, b: b['g'] < a['g'], '재고가 매출보다 훨씬 빨리 늘었다', '1년 뒤 매출 증가율이 낮아졌다', '1년 뒤 매출이 더 빨리 늘었다'),
    'peak': (peak, 'om', lambda a, b: b['om'] is not None and b['om'] < a['om'], '영업이익률이 5년 새 가장 높다', '1년 뒤 영업이익률이 낮아졌다', '1년 뒤에도 더 높아졌다'),
    'thin': (thin, 'og', lambda a, b: b['og'] is not None and b['og'] > 0, '매출은 느는데 영업이익은 줄었다', '1년 뒤 영업이익이 다시 늘었다', '1년 뒤에도 영업이익이 늘지 못했다'),
    'drop': (drop, 'g', lambda a, b: b['g'] < 0, '늘던 매출이 줄기 시작했다', '1년 뒤에도 매출이 줄고 있었다', '1년 뒤에는 다시 늘었다'),
    'again': (again, 'g', lambda a, b: b['g'] > 0, '줄던 매출이 다시 늘었다', '1년 뒤에도 늘고 있었다', '1년 뒤 다시 줄었다'),
    'build': (build, 'om', lambda a, b: b['om'] is not None and b['om'] < a['om'], '설비투자가 크게 뛰어 매출에서 차지하는 몫이 3년 새 가장 크다', '1년 뒤 영업이익률이 낮아졌다', '1년 뒤 영업이익률이 높아졌다'),
}


def starts(q, rule):
    """흐름이 시작된 분기의 자리. 앞서 센 때에서 네 분기가 안 지났으면 같은 흐름으로 본다"""
    f, out, on = RULES[rule][0], [], False
    for i in range(len(q)):
        h = f(q, i)
        if h and not on and (not out or i - out[-1] >= 4):
            out.append(i)
        on = h
    return out


def alike(a, b):
    """두 분기의 이익률을 견줘도 되나. 1년 뒤 보고서가 옛 매출을 크게 고쳐 실었으면(사업을 떼어 냄) 다른 회사를 견주는 셈이라 세지 않는다"""
    return bool(a['rev'] and b['rev0']) and 0.9 <= b['rev0'] / a['rev'] <= 1.1


def outcome(q, i, rule):
    """→ (1년 뒤 분기, 그대로 됐나). 아직 1년이 안 지났거나 숫자가 없으면 None"""
    _, k, ok, *_ = RULES[rule]
    a, b = q[i], step(q, i, 4)
    if not b or a[k] is None or b[k] is None:
        return None
    if k == 'om' and not alike(a, b):
        return None
    return b, bool(ok(a, b))


def count(q, rule):
    """→ 사례 목록"""
    out = []
    for i in starts(q, rule):
        r = outcome(q, i, rule)
        if r:
            out.append((i, r[0], r[1]))
    return out


def base(q, rule):
    """같은 회사의 아무 분기 뒤. (그대로 된 수, 모두). 그 흐름이 걸린 분기는 뺀다"""
    f = RULES[rule][0]
    r = [outcome(q, i, rule) for i in range(len(q)) if not f(q, i)]
    r = [x[1] for x in r if x]
    return sum(r), len(r)


def now(q):
    """지금 걸려 있는 흐름 → {이름: 시작한 뒤 몇 분기째}. 오래된 흐름은 뺀다"""
    out, last = {}, len(q) - 1
    for k, (f, *_) in RULES.items():
        n = 0
        while last - n >= 0 and f(q, last - n):
            n += 1
        if 1 <= n <= FRESH:
            out[k] = n
    return out


def after_px(p, when):
    """발표 뒤 첫 종가에서 HOLD 거래일 뒤까지 %. when은 접수 시각(UTC), 장이 닫힌 뒤(20시부터)에 나왔으면 다음 날이 첫 종가다"""
    if not p or p[0][0] > when[:10]:
        return None
    ds, v = p
    i = bisect.bisect_right(ds, when[:10]) if when[11:13] >= '20' else bisect.bisect_left(ds, when[:10])
    return None if i + HOLD >= len(ds) else (v[i + HOLD] / v[i] - 1) * 100


def said(filed, end, ann):
    """그 분기의 실적 발표 시각. 분기 끝과 보고서 제출 사이의 첫 8-K(2.02)"""
    c = [a for a in ann if end < a[:10] <= filed]
    return c[-1] if c else None
