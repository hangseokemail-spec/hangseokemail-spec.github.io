# 룩어헤드 검사: 전체로 계산한 t일 값 = t일까지 자른 자료로 계산한 값 (GPT 제안, 12/13). VA-CCI 주봉 맥락은 끝난 주만 쓰므로 차이가 나는 것이 정상(보수적).
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, 'chart/tools'); import tvpicks as T
D = T.load(['AAPL', 'NVDA', 'SPY'], None, local=True); spy = D['SPY']
bad = []
for tk in ('AAPL', 'NVDA'):
    d = D[tk]
    fns = {'vacci': lambda x: T.ind_vacci(x)['score'], 'kalman': lambda x: T.ind_kalman(x)['score'], 'ttr': lambda x: T.ind_ttr(x)['state'],
           'rsmk': lambda x: T.ind_rsmk(x, spy)['state'], 'dpr': lambda x: T.ind_dpr(x)['score'], 'st': lambda x: T.supertrend(x),
           'ci': lambda x: T.ind_ci(x)['score'], 'gap': lambda x: T.ind_gaps(x)['score'], 'vama': lambda x: T.ind_vama(x)['score'],
           'tvi': lambda x: T.ind_tvi(x)['raw'], 'corr': lambda x: T.ind_corr(x, spy)['score'], 'tsv': lambda x: T.ind_tsv(x)['score'], 'pps': lambda x: T.pivot_supertrend(x)}
    for nm, f in fns.items():
        full = f(d)
        for cut in (220, 260, 300):
            part = f(d.iloc[:cut])
            a, b = full.iloc[cut - 1], part.iloc[-1]
            if not ((pd.isna(a) and pd.isna(b)) or abs(float(a) - float(b)) < 1e-9):
                bad.append((tk, nm, cut, a, b))
print('룩어헤드 의심', bad if bad else '없음')
