#!/usr/bin/env python3
"""「지금 사도 되나」 화면의 자료. 코드만 돌고 AI를 부르지 않는다. 지금은 엔비디아 견본만 만든다(서버 작업 아님).

    python3 tech/now.py <야후 일봉 json> tech/data/now/NVDA.json
    python3 tech/now.py selftest

정의
- 사건: 종가가 직전 252거래일 최고 종가보다 40% 넘게 아래로 처음 내려온 날. 20% 안쪽으로 올라오면 끝난 것으로 본다.
- 지난 사건마다 오늘과 같은 날수가 지난 날의 종가로 판단하고 다음 거래일 시가에 산다(배당과 분할 반영).
- 가장 깊을 때, 되찾은 날, 1년 뒤는 모두 종가로 본다. 되찾은 날은 1년 안 가장 깊은 날 뒤에 산 값 이상으로 끝난 첫날(504거래일까지).
- 견줌: 같은 회사를 같은 방법으로 아무 날에나 산 것.
"""
import datetime as dt
import json
import statistics as st
import sys

HI, YEAR, TWO, DROP, OVER = 252, 252, 504, -.40, -.20


def read(path):
    r = json.load(open(path, encoding='utf-8'))['chart']['result'][0]
    q, adj = r['indicators']['quote'][0], r['indicators']['adjclose'][0]['adjclose']
    return [(dt.datetime.fromtimestamp(t - 18000, dt.timezone.utc).date().isoformat(), o * a / c, a, c)
            for t, o, c, a in zip(r['timestamp'], q['open'], q['close'], adj) if o and c and a]


def drops(C):
    return [None if i < HI else C[i] / max(C[i - HI + 1:i + 1]) - 1 for i in range(len(C))]


def events(D):
    out, on = [], False
    for i, x in enumerate(D):
        if x is None:
            continue
        if not on and x <= DROP:
            on = True
            out.append(i)
        if on and x > OVER:
            on = False
    return out, on


def buy(O, C, i):
    """i일 종가로 판단하고 다음 날 시가에 산 결과. 1년이 안 찼으면 None."""
    if i + YEAR >= len(C):
        return None
    b, y = O[i + 1], C[i + 1:i + 1 + YEAR]
    k = min(range(YEAR), key=y.__getitem__)
    f = C[i + 1:i + 1 + TWO]
    back = 0 if y[k] >= b else next((j + 1 for j in range(k, len(f)) if f[j] >= b), None)
    return {'low': min(0, y[k] / b - 1), 'back': back, 'known': len(f) == TWO or back is not None,
            'end': C[i + YEAR] / b - 1, 'cheaper': O[i + 22] < b}


def group(X):
    return {'n': len(X), 'up': round(100 * sum(x['end'] > 0 for x in X) / len(X)), 'mid': round(100 * st.median(x['end'] for x in X)),
            'low': round(100 * st.median(x['low'] for x in X)), 'cheaper': round(100 * sum(x['cheaper'] for x in X) / len(X))}


def build(rows):
    d, O, C = [r[0] for r in rows], [r[1] for r in rows], [r[2] for r in rows]
    D = drops(C)
    ev, on = events(D)
    last = len(C) - 1
    if not on:
        return None
    k = last - ev[-1]
    cases, res = [], []
    for e in ev[:-1]:
        i = e + k
        x = buy(O, C, i)
        if not x:
            continue
        res.append(x)
        b = O[i + 1]
        cases.append({'d': d[i], 'dd': round(100 * D[i]), 'low': round(100 * x['low']), 'end': round(100 * x['end']), 'back': x['back'], 'cheaper': x['cheaper'],
                      'f': [1] + [round(C[j] / b, 3) for j in range(i + 3, i + YEAR + 1, 3)]})
    every = [x for x in (buy(O, C, i) for i in range(HI, len(C))) if x]
    still = [x for x, c in zip(res, cases) if c['dd'] <= 100 * DROP]
    return {'asof': d[last], 'px': round(rows[last][3], 2), 'since': d[ev[-1]], 'k': k, 'dd': round(100 * D[last]), 'from': d[0][:4],
            'pre': [round(C[j] / C[last], 3) for j in range(last - 126, last + 1, 3)], 'cases': cases,
            'same': group(res), 'every': group(every), 'still': group(still)}


def selftest():
    C = [100.] * 260 + [59.] * 5 + [50.] * 5 + [120.] * 300
    D = drops(C)
    assert events(D) == ([260], False)
    x = buy(C, C, 262)
    assert round(x['low'], 3) == round(50 / 59 - 1, 3) and round(x['end'], 3) == round(120 / 59 - 1, 3)
    assert x['back'] == 270 - 262          # 262일 종가로 판단, 270일째 종가에서 되찾음
    assert buy(C, C, len(C) - 10) is None
    print('통과')


if __name__ == '__main__':
    if sys.argv[1] == 'selftest':
        selftest()
    else:
        out = build(read(sys.argv[1]))
        try:
            old = json.load(open(sys.argv[2], encoding='utf-8'))
        except OSError:
            old = {}
        old.update(out)                    # 실적 칸(firm)과 반도체 견줌(peers)은 다른 셈이 넣는다
        json.dump(old, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
