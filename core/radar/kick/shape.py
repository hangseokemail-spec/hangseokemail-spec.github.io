#!/usr/bin/env python3
"""회사 숫자의 '꺾이는 자리'를 코드가 가른다(12/30 08:32 석스님 "늘어나는 혹은 줄어드는 크기와 기업에서 차지하는 의미,, 성장의 둔화, 혹은 마이너스의 변곡점 상승 전환.. 하락폭 감소 … 입체적인 분석이 필요해").

읽는 것: 장부 radar/v2/numbers.json(SEC 분기 숫자). AI를 부르지 않는다. 숫자가 없으면 빈칸.
  shape(quarters) -> {rev:{phase, yoy[], qoq, base, clash}, op:{...}, q_rev, y_rev}
  python3 shape.py L [티커,티커]   # 표로 보기
"""
import json, os, sys

NAME = {'faster': '성장 빨라짐', 'steady': '성장 비슷함', 'slower': '성장 둔화', 'to_minus': '감소로 꺾임', 'to_plus': '증가로 돌아섬',
        'less_bad': '감소폭 줄어듦', 'worse': '감소폭 커짐', 'flat_bad': '감소 이어짐', 'to_loss': '적자로 바뀜', 'to_profit': '흑자로 바뀜', 'loss_less': '적자 줄어듦', 'loss_more': '적자 커짐'}
GAP = 2.0   # %포인트. 이보다 작은 차이는 비슷한 것으로 본다


def g(a, b):
    return None if a is None or not b or b < 0 else round((a / b - 1) * 100, 1)


def phase(y0, y1):
    """y1 직전 분기의 1년 전 대비, y0 이번 분기의 1년 전 대비"""
    if y0 is None or y1 is None:
        return None
    if y1 < -.5 and y0 > 0:
        return 'to_plus'
    if y0 < -.5 and y1 >= 0:
        return 'to_minus'
    d = y0 - y1
    gap = max(GAP, abs(y1) * .1)
    if y0 >= 0:
        return 'faster' if d >= gap else 'slower' if d <= -gap else 'steady'
    return 'less_bad' if d >= gap else 'worse' if d <= -gap else 'flat_bad'


def line(Q, k):
    v = [q.get(k) for q in Q]
    n = len(v)
    yoy = [g(v[i], v[i - 4]) if i >= 4 else None for i in range(n)]
    out = {'yoy': [y for y in yoy[-5:]], 'v': v[-1]}
    if n < 6 or v[-1] is None:
        return out
    a, b = v[-1], v[-5]
    if b is not None and (a < 0 or b < 0):   # 적자가 끼면 비율 대신 말로
        p = v[-2]
        out['phase'] = 'to_loss' if a < 0 <= b else 'to_profit' if b < 0 <= a else 'loss_less' if a > b else 'loss_more'
        return out
    out['phase'] = phase(yoy[-1], yoy[-2])
    s = [g(v[i], v[i - 1]) if i else None for i in range(n)]
    out['qoq'], out['qoq_ly'] = s[-1], s[-5] if n > 5 else None
    if n > 8 and v[-9] and v[-10 if n > 9 else -9] and yoy[-2] is not None:   # 착시: 두 해를 이어 본 성장이 반대로 움직이면 작년 숫자 탓
        two = lambda i: (v[i] / v[i - 8]) ** .5 * 100 - 100 if n + i - 8 >= 0 and v[i - 8] and v[i - 8] > 0 and v[i] > 0 else None
        t0, t1 = two(-1), two(-2)
        if t0 is not None and t1 is not None:
            out['two'] = [round(t1, 1), round(t0, 1)]
            d = yoy[-1] - yoy[-2]
            if d <= -GAP and t0 - t1 >= 0:
                out['base'] = '작년 같은 분기가 높아 둔화처럼 보임'
            elif d >= GAP and t0 - t1 <= 0:
                out['base'] = '작년 같은 분기가 낮아 빨라진 것처럼 보임'
    if out['qoq'] is not None and out['qoq_ly'] is not None and yoy[-1] is not None and out['qoq'] * yoy[-1] < 0 and abs(out['qoq'] - out['qoq_ly']) >= 5:   # 해마다 있는 계절 차이는 뺀다
        out['clash'] = f"1년 전보다 {yoy[-1]:+}%, 직전 분기보다 {out['qoq']:+}%"
    return out


def shape(Q):
    Q = [q for q in Q if q.get('revenue')]
    if not Q:
        return None
    r = {'end': Q[-1]['end'], 'rev': line(Q, 'revenue'), 'op': line(Q, 'op_income'), 'q_rev': Q[-1]['revenue'],
         'y_rev': sum(q['revenue'] for q in Q[-4:]) if len(Q) >= 4 else None}
    m = [round(q['op_income'] / q['revenue'] * 100, 1) if q.get('op_income') is not None else None for q in Q[-5:]]
    r['margin'] = m
    return r


def words(s):
    """AI와 화면에 줄 한 줄"""
    if not s:
        return '분기 숫자 없음'
    f = lambda k, n: (f"{n} {NAME.get(s[k].get('phase'), '판단할 숫자 모자람')}, 1년 전 대비 " + ', '.join('?' if y is None else f'{y:+}%' for y in s[k]['yoy'])
                      + (f" ({s[k]['base']})" if s[k].get('base') else '') + (f" [{s[k]['clash']}]" if s[k].get('clash') else ''))
    return f"{s['end']} 분기 매출 ${s['q_rev'] / 1e9:.2f}B, 최근 네 분기 매출 " + (f"${s['y_rev'] / 1e9:.2f}B" if s['y_rev'] else '?') + '. ' + f('rev', '매출') + '. ' + f('op', '영업이익')


def load(L):
    d = json.load(open(os.path.join(L, 'radar/v2/numbers.json'), encoding='utf-8'))
    return {t: shape(c.get('quarters') or []) for t, c in d.items() if isinstance(c, dict)}


if __name__ == '__main__':
    S = load(sys.argv[1])
    for t in (sys.argv[2].split(',') if len(sys.argv) > 2 else S):
        print(t, words(S.get(t)))
