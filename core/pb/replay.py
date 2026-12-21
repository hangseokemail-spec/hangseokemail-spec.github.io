#!/usr/bin/env python3
"""세 앱의 과거 판정을 같은 날짜와 종목으로 다시 만들어, 어느 문까지 막는 것이 나은지 견준다.

    python3 core/pb/replay.py --fund 폴더 --ta 폴더 --regime 폴더 --csv 폴더 [--out 파일]

견줄 규칙과 잣대는 결과를 보기 전에 여기 적었다(2026-12-22).
- 날짜: 2012-02부터 달마다 20일 뒤 첫 거래일. 종목: 펀더멘털 앱이 답하는 미국 회사. 값: 판정 다음 거래일 종가부터, 배당 포함.
- 규칙: 회사만 / 회사+차트 / 회사+차트+시장(사지 않을 장만 막음, 지금 규칙) / 회사+차트+시장(기다릴 장도 막음) / 차트+시장만 / 모든 회사
- 잣대: ① 회사가 '사세요'인 날마다, 바로 산 것과 문이 열릴 때까지 기다렸다 산 것을 같은 끝 날(252거래일 뒤)로 견준 차이
        ② 60거래일 안에 20% 넘게 빠진 비율 ③ 252거래일 수익에서 같은 날 모든 회사 평균을 뺀 값 ④ 1년 안 가장 크게 빠진 폭의 평균
- 불확실함: 같은 날 종목들은 함께 움직이므로 날짜를 열두 달 묶음으로 다시 뽑아 90% 구간을 잰다.
- 한계: 세 앱의 규칙은 이 기간의 일부를 보고 만들어졌고, 회사 목록은 지금 살아남은 큰 회사다. 여기서 나온 수익 자체를 믿지 말고
  규칙끼리의 차이만 본다. 표본 밖 확인이 아니다.
"""
import argparse
import bisect
import json
import os
import random
import statistics
import sys

START, HORIZON, SHORT = '2012-02', 252, 60
RULES = {
    '회사만': lambda f, t, m: f == 'buy',
    '회사+차트': lambda f, t, m: f == t == 'buy',
    '회사+차트+시장(지금 규칙)': lambda f, t, m: f == t == 'buy' and m != 'avoid',
    '회사+시장': lambda f, t, m: f == 'buy' and m != 'avoid',
    '회사+차트+시장(기다릴 장도 막음)': lambda f, t, m: f == t == m == 'buy',
    '차트+시장만': lambda f, t, m: t == 'buy' and m != 'avoid',
    '모든 회사': lambda f, t, m: True,
}
WAITERS = [k for k in RULES if k.startswith('회사+')]


def macro_stances(folder, csv):
    sys.path.insert(0, os.path.join(folder, 'core', 'regime'))
    import engine as E
    spx, data, _ = E.from_csv(csv)
    spx, data = E.clean(spx), {k: E.clean(v, k != 'T10Y3M') for k, v in data.items()}
    days, px = [r[0] for r in spx], [r[1] for r in spx]
    ma, st = E.sma(px, 200), None
    st = E.machine(px, ma)
    raw = [E.judge(days, px, data, i, st, ma) for i in range(250, len(px))]
    ids = E.names([r['raw'] for r in raw], [st[i][0] for i in range(250, len(px))])
    out = {r['date']: E.stance(k, r['n_alarm'])[0] for r, k in zip(raw, ids)}
    del sys.modules['engine']
    sys.path.pop(0)
    return out


def one(args):
    """한 회사 → 판정일마다 {s, i, f} 와 날마다의 차트 상태, 총수익 지수"""
    t, dates = args
    p = pool.px(t)
    d, dv, x = p['d'], dict(p['dv']), [1.0]
    for i in range(1, len(p['c'])):
        x.append(x[-1] * (p['c'][i] + dv.get(d[i], 0)) / p['c'][i - 1])
    rows = []
    for s in dates:
        i = bisect.bisect_left(d, s)
        if i >= len(d) or d[i] != s:
            continue
        a = engine.analyze(t, s, lib=LIB)
        if 'entry' in a:
            rows.append((s, i, a['entry']))
    return t, d, x, ta.states(p['c']), rows


def boot(by_date, n=2000, block=12):
    """날짜별 평균의 평균과 90% 구간. 이어진 열두 달을 한 묶음으로 뽑는다."""
    ds = sorted(by_date)
    v = [statistics.mean(by_date[s]) for s in ds]
    rnd, out = random.Random(1), []
    for _ in range(n):
        z = []
        while len(z) < len(v):
            k = rnd.randrange(len(v))
            z += [v[(k + j) % len(v)] for j in range(block)]
        out.append(statistics.mean(z[:len(v)]))
    out.sort()
    return [round(statistics.mean(v), 4), round(out[n // 20], 4), round(out[-n // 20], 4)]


def main():
    global pool, engine, ta, LIB
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ('fund', 'ta', 'regime', 'csv'):
        ap.add_argument('--' + k, required=True)
    ap.add_argument('--out')
    ap.add_argument('--obs', help='판정 한 줄씩을 모두 적을 파일')
    o = ap.parse_args()
    macro = macro_stances(o.regime, o.csv)
    sys.path[:0] = [os.path.join(o.fund, 'engine'), os.path.join(o.ta, 'ta')]
    import engine
    import pool
    import rules as ta
    LIB = engine.library()
    days = sorted(macro)
    months = sorted({x[:7] for x in days if x[:7] >= START})
    dates = [next((x for x in days if x[:7] == m and x[8:] >= '20'), None) for m in months]
    dates = [x for x in dates if x]
    names = [t for t in sorted(pool.fund()['t']) if pool.px(t)]
    from multiprocessing import get_context
    with get_context('fork').Pool() as mp:
        got = mp.map(one, [(t, dates) for t in names], chunksize=2)

    obs, delay = [], {k: {} for k in WAITERS}
    waited = {k: [] for k in WAITERS}
    for t, d, x, st, rows in got:
        fund_at = {s: f for s, _, f in rows}
        for s, i, f in rows:
            a, e = i + 1, i + 1 + HORIZON
            if e >= len(x) or st[i] is None:
                continue
            c = 'buy' if st[i] == 'buy' else 'avoid' if st[i] == 'avoid' else 'wait'
            path = x[a:e + 1]
            top, dd = path[0], 0.0
            for v in path:
                top = max(top, v)
                dd = min(dd, v / top - 1)
            obs.append({'s': s, 't': t, 'f': f, 'c': c, 'm': macro[s], 'r': path[-1] / path[0] - 1, 'crash': min(path[:SHORT + 1]) / path[0] - 1 < -.2, 'dd': dd})
            if f != 'buy':
                continue
            for k in WAITERS:
                # 문이 열리는 첫날의 다음 종가에 산다. 회사 판정은 달마다 새로 본 것을 그대로 쓴다. 끝까지 안 열리면 현금
                did, ff, when = 0.0, f, None
                for j in range(i, e - 1):
                    ff = fund_at.get(d[j], ff)
                    if d[j] in macro and RULES[k](ff, 'buy' if st[j] == 'buy' else 'x', macro[d[j]]):
                        did, when = x[e] / x[j + 1] - 1, j - i
                        break
                delay[k].setdefault(s, []).append(did - obs[-1]['r'])
                waited[k].append(when)
    base = {}
    for q in obs:
        base.setdefault(q['s'], []).append(q['r'])
    base = {s: statistics.mean(v) for s, v in base.items()}
    res = {'since': min(base), 'until': max(base), 'companies': len({q['t'] for q in obs}), 'asked': len(obs), 'rules': {}, 'waiting': {}}
    for k, fn in RULES.items():
        z = [q for q in obs if fn(q['f'], q['c'], q['m'])]
        ex = {}
        for q in z:
            ex.setdefault(q['s'], []).append(q['r'] - base[q['s']])
        res['rules'][k] = {'n': len(z), 'share': round(len(z) / len(obs), 3), 'months': len(ex), 'crash60': round(statistics.mean(q['crash'] for q in z), 3),
                           'dd252': round(statistics.mean(q['dd'] for q in z), 3), 'median252': round(statistics.median(q['r'] for q in z), 3), 'excess252': boot(ex)}
    for k in WAITERS:
        w = waited[k]
        late = [v for v in w if v]
        res['waiting'][k] = {'n': len(w), 'same_day': round(sum(v == 0 for v in w) / len(w), 3), 'never': round(sum(v is None for v in w) / len(w), 3),
                             'median_days': statistics.median(late) if late else None, 'vs_buy_now': boot(delay[k])}
    if o.obs:
        with open(o.obs, 'w', encoding='utf-8') as f:
            json.dump(obs, f)
    text = json.dumps(res, ensure_ascii=False, indent=1)
    print(text)
    if o.out:
        with open(o.out, 'w', encoding='utf-8') as f:
            f.write(text + '\n')


if __name__ == '__main__':
    main()
