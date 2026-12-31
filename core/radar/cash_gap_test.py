#!/usr/bin/env python3
"""python3 core/radar/cash_gap_test.py [장부 폴더]: 현금 칸의 셈을 손으로 만든 답과 12/30 검증 숫자에 견준다."""
import datetime as D, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cash_gap import FIN, gap, say   # noqa: E402

ENDS = ['2024-12-31', '2025-03-31', '2025-06-30', '2025-09-30', '2025-12-31', '2026-03-31', '2026-06-30', '2026-09-30']


def Q(ni0, ni1, c0, c1, **k):
    return [{'end': e, 'net_income': (ni0 if i < 4 else ni1) / 4 * 1e9, 'op_cash': (c0 if i < 4 else c1) / 4 * 1e9, **k} for i, e in enumerate(ENDS)]


def hand():
    lit = lambda *a, **k: gap(Q(*a), **k)['lit']
    assert lit(10, 11.8, 10, 10.3) is True          # 이미지의 보기: 이익 +18%, 현금 +3%
    assert lit(10, 11.8, 10, 11.0) is False         # 현금도 늘었다
    assert lit(10, 10.9, 10, 9) is False            # 이익이 10%보다 적게 늘었다
    assert lit(10, 12, 10, -3) is True              # 현금이 빠져나갔다
    assert lit(-1, 5, 10, 9) is None and lit(10, 12, -1, 5) is None   # 1년 전이 적자
    assert lit(10, 12, 10, 9, ticker='JPM') is None
    assert lit(10, 12, 10, 9, today='2026-12-31') is True and lit(10, 12, 10, 9, today='2027-06-01') is None
    q = Q(10, 12, 10, 9); q[2]['op_cash'] = None
    assert gap(q)['lit'] is None                    # 빈 칸을 0으로 치지 않는다
    q = Q(10, 12, 10, 9); del q[2]
    assert gap(q)['lit'] is None                    # 분기가 빠졌다
    q = Q(10, 12, 10, 9)
    for x in q: x['net_any'] = x.pop('net_income')
    assert gap(q)['lit'] is True                    # 순이익이 다른 이름으로만 있는 회사(MA)
    s = say(gap(Q(10, 12, 10, 9)))
    assert '100억 달러에서 90.0억 달러로 줄었다' in s['now'] and '팔라는 신호는 아니다' in s['past'] and '68곳' in s['past'], s
    assert '빠져나갔다' in say(gap(Q(10, 12, 10, -3)))['now'] and '비슷하다' in say(gap(Q(10, 12, 10, 10.3)))['now']
    assert say(gap(Q(10, 11, 10, 12))) is None


def backtest():
    """처음 공시한 숫자(stock/data/fund)로 12/30 검증을 다시. 켜짐 738건, 1년 뒤 꺾임 32% 대 20%."""
    F = json.load(open(os.path.join(HERE, '../../stock/data/fund/US_STOCK.next.json'), encoding='utf-8'))['t']
    d = lambda n: D.date(n // 10000, n // 100 % 100, n % 100)
    n, bad = {True: 0, False: 0}, {True: [], False: []}
    for t, v in F.items():
        q = [{'end': d(r[0]), 'filed': d(r[1]), 'net_income': r[4], 'op_cash': r[7]} for r in sorted(v['q']) if r[0] <= 20260930 or r[1] <= 20261222]
        s4 = lambda j: (sum(x['net_income'] for x in q[j - 3:j + 1]) if j is not None and j >= 3 and None not in [x['net_income'] for x in q[j - 3:j + 1]]
                        and 250 < (q[j]['end'] - q[j - 3]['end']).days < 300 else None)
        for i, x in enumerate(q):
            if (x['filed'] - x['end']).days > 120:
                continue
            g = gap(q, t, at=i)
            if g['lit'] is None:
                continue
            n[g['lit']] += 1
            w = x['end'] + D.timedelta(days=round(91.31 * 4))
            f = s4(next((j for j in range(len(q)) if abs((q[j]['end'] - w).days) <= 20), None))
            if f is not None:
                bad[g['lit']].append(f < .8 * g['ni'])
    m = lambda k: sum(bad[k]) / len(bad[k])
    print(f'검증 다시: 켜짐 {n[True]}, 꺼짐 {n[False]}, 1년 뒤 꺾임 {m(True):.1%} 대 {m(False):.1%}')
    assert n[True] == 738 and n[True] + n[False] == 5093 and round(m(True), 3) == .324 and round(m(False), 3) == .198


def now(led):
    d = json.load(open(os.path.join(led, 'radar/v2/numbers.json'), encoding='utf-8')); d = d.get('companies', d)
    G = {t: gap(c.get('quarters'), t, D.date.today()) for t, c in d.items()}
    L = [t for t, g in G.items() if g['lit']]
    print('지금 레이더:', len(d), '곳, 셈됨', sum(g['lit'] is not None for g in G.values()), ', 켜짐', len(L), ' '.join(sorted(L)))
    why = {}
    for g in G.values():
        if g['why']: why[g['why']] = why.get(g['why'], 0) + 1
    print('못 셈:', why)
    for t in sorted(L): print(t, G[t]['end'], '|', say(G[t])['now'])


if __name__ == '__main__':
    hand(); backtest()
    if len(sys.argv) > 1: now(sys.argv[1])
    print('통과')
