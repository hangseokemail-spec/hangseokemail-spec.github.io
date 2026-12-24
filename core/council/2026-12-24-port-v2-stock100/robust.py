import os, sys, json, datetime as dt, numpy as np, itertools
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../criteria/engine'))
import port_v2 as P
import os; H=os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
cfg = json.load(open(H+'/core/criteria/current.json'))['portfolio_v2']
closed = set(json.load(open(H+'/projects.json'))['usMarketClosed'])
NONEQ = {'GLD','SLV','DBC','USO','TLT','IEF','LQD','TIP','HYG','BIL'}
FULL = list(cfg['rotation']['universe']); EQ = [t for t in FULL if t not in NONEQ]
SAFE = {'TLT','IEF','LQD','TIP','GLD'}   # 채권·금
class M(P.Model):
    def check(self, i, held):
        bear = self.BL[i]
        self.rot = (EQ + [t for t in FULL if t in self.safe]) if bear else EQ
        r = super().check(i, held); new = r[4]
        if not bear:
            b = new.pop('BIL', 0)
            if b > 1e-12: new['SPY'] = new.get('SPY', 0) + b
        self.W[i] = dict(new); return r
def mk(lag=0, bin=-0.20, bout=-0.10, safe=SAFE, base=False):
    P.BEAR_IN, P.BEAR_OUT = bin, bout
    m = (P.Model if base else M)(cfg, closed=closed); m.W = {}; m.safe = safe; m.bear()
    B = m.BEAR.copy(); m.BL = np.r_[np.zeros(lag, bool), B[:len(B)-lag]] if lag else B
    m.run(); P.BEAR_IN, P.BEAR_OUT = -0.20, -0.10; return m
def st(m, a, b=None):
    D = m.D; i0 = next(i for i, d in enumerate(D) if d >= a); i1 = len(D) if b is None else next(i for i, d in enumerate(D) if d > b)
    c = np.cumprod(1 + m.rets[i0:i1]); yrs = (D[i1-1] - D[i0]).days / 365.25
    dd = c / np.maximum.accumulate(c) - 1
    return (c[-1] ** (1 / yrs) - 1) * 100, dd.min() * 100
d=dt.date
W=[('전체07~26',d(2007,1,3),None),('10~26',d(2010,1,4),None),('5년',d(2021,12,22),None),
   ('08위기',d(2007,10,1),d(2009,12,31)),('20코로나',d(2020,1,2),d(2020,12,31)),('22하락',d(2022,1,3),d(2023,6,30))]
def row(n, m):
    print(f"{n:28s}|", ' | '.join(f"{w} {a:.1f}/{b:.1f}" for w,s,e in W for a,b in [st(m,s,e)]), flush=True)
row('v2(지금)', mk(base=True))
for lag in (0,3,5,10,20,40,60): row(f'새안 지연{lag}', mk(lag))
for bi,bo in itertools.product((-0.15,-0.20,-0.25),(-0.05,-0.10,-0.15)):
    if bo<=bi: continue
    row(f'새안 진입{int(bi*100)} 해제{int(bo*100)}', mk(0,bi,bo))
for nm,s in [('채권만(TLT·IEF·LQD·TIP)',{'TLT','IEF','LQD','TIP'}),('국채만(TLT·IEF)',{'TLT','IEF'}),('금만',{'GLD'}),('채권·금 없이 BIL만',set())]:
    row('새안 '+nm, mk(0,safe=s))
