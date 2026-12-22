#!/usr/bin/env python3
"""열 규칙의 오늘. frozen.json에 못 박은 연합이 오늘 종가에서 사겠다는 종목을 ../data/team.json(화면)과
../log/team-<연도>.jsonl(앞날의 기록)에 남긴다(서버에서 매일, engine.py build가 부름).
  python3 ta/trend/live.py [--asof 날짜] [--out 폴더] [--print]
문과 순위는 시험장과 같은 land.py의 계산을 쓴다. 다른 점 하나: 대상이 시험장은 거래대금 상위 600곳, 여기는 타점이 날마다 보는 회사들이다."""
import argparse
import json
import os
import sys
import types
import warnings

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'research')]
DAYS = 520                                                    # 1년 고점과 200일 평균의 기울기까지 보고도 넉넉한 날수
NAMES = ['무작위', '55일 최고가', '1년 최고가', '200일선 되찾기', '하락 뒤 첫 60일 최고가', '오름세를 갖춘 첫날', '50일선이 200일선 위로', '오래 쉰 뒤 최고가', '좁아진 뒤 돌파', '지수보다 먼저 최고가',
         '30주선 돌파와 거래량', '눌림 뒤 다시 오름', '저점이 높아지고 앞 고점 넘음', '거래량 터진 큰 상승', '돌파 뒤 첫 눌림', '30주선이 돌아선 뒤 최고가', '저점과 고점이 함께 높아짐', '역사상 최고가']


def land():
    """numba가 없는 서버에서는 같은 코드를 느리게 돌린다"""
    try:
        import numba  # noqa: F401
    except ImportError:
        m = types.ModuleType('numba')
        m.njit = lambda *a, **k: a[0] if a and callable(a[0]) else (lambda f: f)
        m.prange = range
        sys.modules['numba'] = m
    import land as L
    return L


def off(c):
    """시장이 하락 국면인가(12개월과 1개월이 모두 −, 5거래일 이어져야 바꿈). sim.py의 스위치 6"""
    cur, run, was = 0, 0, None
    for i in range(252, len(c)):
        raw = (0 if c[i] > c[i - 21] else 1) if c[i] > c[i - 252] else (3 if c[i] > c[i - 21] else 2)
        run = run + 1 if raw == was else 1
        was = raw
        cur = raw if run >= 5 else cur
    return cur == 2


def today(asof=None, tickers=None):
    warnings.filterwarnings('ignore')
    sys.path.insert(0, os.path.join(HERE, '..', 'evo'))
    import data as D
    import engine
    import stage
    import importlib.util as iu
    s = iu.spec_from_file_location('evo_live', os.path.join(HERE, '..', 'evo', 'live.py'))
    ev = iu.module_from_spec(s)
    s.loader.exec_module(ev)
    ev.DAYS = 100000
    B, day = ev.load(tickers or sorted(engine.companies()), asof)
    T, d = list(B), sorted({x for b in B.values() for x in b['date'][-DAYS:]})[-DAYS:]
    at, X = {x: i for i, x in enumerate(d)}, [np.full((len(T), len(d)), np.nan, 'f4') for _ in range(5)]
    for i, t in enumerate(T):
        k = [(at[x], j) for j, x in enumerate(B[t]['date']) if x in at]
        a, j = map(list, zip(*k))
        for x, n in zip(X, ('open', 'high', 'low', 'close', 'volume')):
            x[i, a] = B[t][n][j]
    C, L = X[3], land()
    r = np.clip(C[:, 1:] / C[:, :-1] - 1, -.5, 1)
    P, E = L.feats(*X, np.cumprod(np.r_[1, 1 + np.nan_to_num(np.nanmean(r, 0))]).astype('f8'))
    E, P = E[:, :, -1], P[:, :, -1]
    E[17] = [B[t]['close'][-1] >= B[t]['close'].max() for t in T]                     # 역사상 최고가는 가진 자료 전체로
    rank = lambda v: np.where(np.isfinite(v), np.argsort(np.argsort(np.where(np.isfinite(v), v, -np.inf))) - (~np.isfinite(v)).sum(), np.nan) / max(np.isfinite(v).sum() - 1, 1)
    rs, cl, vr = rank(P[8]), rank(P[9]), rank(P[0] / C[:, -1])
    m = next(b for b in (D.bars(t, asof) for t in ('^GSPC', 'SPY')) if b and len(b['close']) >= 300)['close']
    on = {0: True, 4: stage.market_on(m)['on'], 6: not off(m)}
    with open(os.path.join(HERE, 'frozen.json'), encoding='utf-8') as f:
        team = json.load(f)['team']
    pick = []
    for g in team:
        ok = (E[g['door']] | (E[g['door2']] if g['door2'] >= 0 else False)) & (rs >= g['rs']) & (cl >= g['cl']) & (vr <= g['vol']) & on[g['sw']]
        key = {0: rs, 1: -vr, 3: cl}.get(g['key'], rs)                                   # 제비뽑기(2)는 화면과 기록에서는 힘 순으로 적는다
        pick.append([T[i] for i in sorted(np.where(ok)[0], key=lambda i: -key[i])])
    why = lambda i, k: NAMES[team[k]['door']] if E[team[k]['door'], i] else NAMES[team[k]['door2']]
    ix = {t: i for i, t in enumerate(T)}
    rows = [[t, [k for k, p in enumerate(pick) if t in p], round(float(rs[ix[t]]) * 100)] for t in {t for p in pick for t in p}]
    rows = [[t, k, h, sorted({why(ix[t], x) for x in k})] for t, k, h in sorted(rows, key=lambda x: (-len(x[1]), -x[2], x[0]))]
    return dict(d=day, of=len(T), on=[bool(on[g['sw']]) for g in team], pick=pick), dict(asof=day, rules=len(team), on=[bool(on[g['sw']]) for g in team], doors=[[NAMES[g['door']], NAMES[g['door2']]] for g in team], rows=rows)


def main(a):
    log, view = today(a.asof)
    if a.print:
        print(log['d'], log['of'], '곳', log['on'], [len(p) for p in log['pick']])
        for r in view['rows'][:20]:
            print(r)
        return
    with open(os.path.join(a.out, 'team.json'), 'w', encoding='utf-8') as f:
        json.dump(view, f, ensure_ascii=False, separators=(',', ':'))
    p = os.path.join(HERE, '..', 'log', f"team-{log['d'][:4]}.jsonl")
    old = [x for x in open(p, encoding='utf-8') if json.loads(x)['d'] != log['d']] if os.path.exists(p) else []
    with open(p, 'w', encoding='utf-8') as f:
        f.writelines(sorted(old + [json.dumps(log, separators=(',', ':')) + '\n'], key=lambda x: json.loads(x)['d']))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--asof')
    p.add_argument('--out', default=os.path.join(HERE, '..', 'data'))
    p.add_argument('--print', action='store_true')
    main(p.parse_args())
