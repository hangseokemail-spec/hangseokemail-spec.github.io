#!/usr/bin/env python3
"""빠졌던 종목을 채운 자료로 못 박은 규칙을 다시 잰다(RECHECK.md).
  python3 recheck.py prep <ta_full_*.npz 폴더> <옛 B.npz> <새 폴더>   한 자료로 합치고 새 종목 이름을 적는다
  python3 recheck.py lights|score|rules <새 폴더>                      앞서 못 박은 순서대로. rules는 build.py를 BT_EDGES와 함께 먼저 돌린다"""
import glob
import json
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TA = os.path.dirname(HERE)
sys.path[:0] = [HERE, TA, os.path.join(TA, 'research')]


ETF = set('SPY QQQ RSP IWM MDY DIA QQQM TQQQ EEM DBMF BTAL VOO VIG SOXX VTI SOXL EFA SCHD USO SLV USMV IEF GLD TLT SMH LQD IBIT XLY XLK XLU XLB XLC XLF XLE XLI XLV XLP XLRE'.split())


def prep(src, old, out):
    parts = [np.load(p) for p in sorted(glob.glob(os.path.join(src, 'ta_full_*.npz')))]
    D, T = parts[0]['dates'].astype(str), np.concatenate([z['tick'].astype(str) for z in parts])
    first = np.sort(np.unique(T, return_index=True)[1])
    P = {k: np.concatenate([z[k] for z in parts])[first] for k in ('O', 'H', 'L', 'C', 'DV')}
    T, keep = T[first], []
    for s in range(len(T)):
        ok = np.isfinite(P['C'][s]) & np.isfinite(P['O'][s])
        bad = np.where(ok & (np.minimum(np.nan_to_num(P['C'][s], nan=1), np.nan_to_num(P['O'][s], nan=1)) <= 0))[0]
        if len(bad):
            ok[:bad[-1] + 1] = False
        ix = np.where(ok)[0]
        r = P['C'][s][ix][1:] / P['C'][s][ix][:-1] - 1
        cut = np.where((r > 2) | (r < -.8))[0]
        if len(cut):
            ok[:ix[cut[-1] + 1]] = False
        for k in P:
            P[k][s, ~ok] = np.nan
        P['H'][s], P['L'][s] = np.fmax(P['H'][s], np.fmax(P['O'][s], P['C'][s])), np.fmin(P['L'][s], np.fmin(P['O'][s], P['C'][s]))
        if ok.sum() >= 500 and T[s] not in ETF:
            keep.append(s)
    had = set(np.load(old)['tick'].astype(str))
    m = json.load(open(os.path.join(TA, 'data', 'members.json')))
    T = T[keep]
    new = sorted((set(m['sp500']) | set(m['ndx100'])) & set(T) - had)
    P = {k: v[keep] for k, v in P.items()}
    os.makedirs(out, exist_ok=True)
    with np.errstate(all='ignore'):
        np.savez(os.path.join(out, 'B.npz'), dates=D, tick=T, O=P['O'], H=P['H'], L=P['L'], C=P['C'], V=P['DV'] / P['C'])
    json.dump(new, open(os.path.join(out, 'new.json'), 'w'))
    print('종목', len(T), '새 종목', len(new), D[0], D[-1])


def lights(d):
    import verify2 as v2
    z, new, univ = np.load(os.path.join(d, 'B.npz')), set(json.load(open(os.path.join(d, 'new.json')))), v2.univ
    T = z['tick'].astype(str)
    v2.load = lambda n: (z['dates'].astype(str), T, [z[k] for k in 'OHLCV'])
    is_new = np.array([t in new for t in T])
    os.chdir(d)
    for name, a in (('new', '2018-01-01'), ('new', '2021-12-01'), ('all', '2018-01-01'), ('all', '2021-12-01')):
        v2.univ = lambda C, V, m=is_new if name == 'new' else np.ones(len(T), bool): univ(C, V) & m[:, None]
        r = v2.test(name, a, '2026-12-12')
        w, x = r['dd20_buy_vs_wait'], r['dd20_buy_vs_rest']
        print(name, a[:4], r['stocks'], '곳 | −20%:', {k: round(r['states'][k]['dd20'], 3) for k in ('buy', 'wait', 'edge', 'avoid')}, '전체', round(r['all']['dd20'], 3),
              f"| 초록−노랑 {w['diff']:+.3f} t {w['t']:.1f} | 초록−나머지 {x['diff']:+.3f} t {x['t']:.1f} | 20일 수익 초록−노랑 {r['buy_vs_wait'][20]['diff']:+.4f} t {r['buy_vs_wait'][20]['t']:.1f}", flush=True)


def score(d):
    import score as sc
    import score_check as ck
    new = set(json.load(open(os.path.join(d, 'new.json'))))
    x = ck.table(os.path.join(d, 'B.npz'))
    p = [sc.parts(*r) for r in zip(x.st, x.gap, x.vol, x.days)]
    x['buy'], x['sell'] = [sc.total(r[0]) for r in p], [sc.total(r[1]) for r in p]
    old = (x.half == 1) & (x.date >= '2024-10-01')
    for name, ch in (('새 종목', x[x.tick.isin(new)]), ('옛 확인을 온전한 자료로', x[old])):
        print(name, ch.tick.nunique(), '곳', ch.date.min(), ch.date.max(), '전체 −20%', round(ch.dd.mean(), 3), '오름', round((ch.r60 > 0).mean(), 3))
        for col in ('buy', 'sell'):
            print(' ', col, [(lo, len(g), round(g.dd.mean(), 3), round((g.r60 > 0).mean(), 3)) for lo, hi in ((90, 101), (80, 90), (70, 80), (40, 70), (15, 40), (0, 15)) for g in [ch[(ch[col] >= lo) & (ch[col] < hi)]] if len(g)])
            pc = ch.groupby('date')[col].rank(pct=True)
            for y in ('dd', 'r60'):
                v = (ch[pc > .8].groupby('date')[y].mean() - ch[pc <= .2].groupby('date')[y].mean()).dropna().values
                u = v - v.mean()
                var = (u @ u + 2 * sum((1 - k / 60) * (u[k:] @ u[:-k]) for k in range(1, 60))) / len(u)
                print('    위 20% − 아래 20%', y, round(v.mean(), 4), 't', round(v.mean() / (var / len(u)) ** .5, 1), flush=True)


def publish(d):
    """바로잡은 숫자를 화면이 읽는 파일에 넣고, 전과 후를 recheck.json에 남긴다. 점수의 눈금은 건드리지 않는다."""
    import score as sc
    import score_check as ck
    new, load = set(json.load(open(os.path.join(d, 'new.json')))), lambda p: json.load(open(p))
    old_s, old_p = load(os.path.join(HERE, 'before.stats.json')), load(os.path.join(HERE, 'before.score.json'))['proof']
    x = ck.table(os.path.join(d, 'B.npz'))
    p = [sc.parts(*r) for r in zip(x.st, x.gap, x.vol, x.days)]
    x['buy'], x['sell'] = [sc.total(r[0]) for r in p], [sc.total(r[1]) for r in p]
    x['x60'] = x.r60 - x.groupby('date').r60.transform('mean')
    fix, fresh = ck.proof(x[(x.half == 1) & (x.date >= '2024-10-01')]), ck.proof(x[x.tick.isin(new)])
    J = load(os.path.join(TA, 'score.json'))
    J['proof'] = fix
    json.dump(J, open(os.path.join(TA, 'score.json'), 'w'), indent=1)
    st, nw, r = load(os.path.join(TA, 'stats.json')), load(os.path.join(d, 'result2_new_2018.json')), load(os.path.join(d, 'rules.json'))
    dd = lambda s: {k: round(s['states'][k]['drop20'], 4) for k in ('buy', 'wait', 'edge', 'avoid')} | {'all': round(s['all']['drop20'], 4), 'win': round(s['states']['buy']['win60'], 4), 'win_all': round(s['all']['win60'], 4)}
    row = lambda v: dict(ex=v['year_ex'], crash=v['crash'], all=v['crash_all'])
    was = load(os.path.join(HERE, 'opened.json'))['result']
    who = [k for k in was if k != '팔 때']
    json.dump(dict(at='2026-12-22', missing=len(new), lights=dict(before=dd(old_s), after=dd(st)),
                   score=dict(before={k: old_p[k] for k in ('base_drop', 'buy', 'sell')}, after={k: fix[k] for k in ('base_drop', 'buy', 'sell')}),
                   fresh=dict(stocks=nw['stocks'], start=nw['start'], end=nw['end'], states={k: round(nw['states'][k]['dd20'], 4) for k in ('buy', 'wait', 'edge', 'avoid')}, all=round(nw['all']['dd20'], 4),
                              wait=nw['dd20_buy_vs_wait'], rest=nw['dd20_buy_vs_rest'], win=round(nw['states']['buy']['60']['win'], 4), win_all=round(nw['all']['60']['win'], 4), score=fresh),
                   rules=dict(before={k: row(was[k]) for k in who}, after={k: row(r['졸업 시험을 온전한 자료로'][k]) for k in who}, fresh={k: row(r['새 종목'][k]) for k in who},
                              sell={k: v['팔 때']['gain'] for k, v in (('before', was), ('after', r['졸업 시험을 온전한 자료로']), ('fresh', r['새 종목']))})),
              open(os.path.join(HERE, 'recheck.json'), 'w'), ensure_ascii=False, indent=1, default=float)


def rules(d):
    import grad
    import world as W
    z = dict(np.load(os.path.join(d, 'genes.npz')))
    new, sub = set(json.load(open(os.path.join(d, 'new.json')))), os.path.join(d, 'new')
    os.makedirs(sub, exist_ok=True)
    z['half'] = np.array([int(t in new) for t in z['tick'].astype(str)])
    np.savez(os.path.join(sub, 'genes.npz'), **z)
    json.dump(json.load(open(os.environ['BT_EDGES'])), open(os.path.join(sub, 'edges.json'), 'w'))
    shutil.copy(os.path.join(HERE, 'scale.json') if os.path.exists(os.path.join(HERE, 'scale.json')) else os.path.join(d, 'scale.json'), sub)      # 적합도의 자, 처음 정한 그대로
    del z
    years = [(f'{y}-01-01', f'{y}-12-31') for y in range(2022, 2027)]
    out = {}
    for name, g, folds in (('새 종목', sub, years), ('졸업 시험을 온전한 자료로', d, W.GRAD)):
        print('==', name, flush=True)
        grad.GENES = g
        out[name] = grad.exam(folds)
    json.dump(out, open(os.path.join(d, 'rules.json'), 'w'), ensure_ascii=False, indent=1, default=float)


if __name__ == '__main__':
    dict(prep=prep, lights=lights, score=score, rules=rules, publish=publish)[sys.argv[1]](*sys.argv[2:])
