import os, sys, json, datetime as dt, numpy as np, copy, time
H='/home/claude/hangseokemail-spec.github.io'
sys.path.insert(0, H+'/core/criteria/engine')
import port_v2 as P
cfg = json.load(open(H+'/core/criteria/current.json'))['portfolio_v2']
closed = set(json.load(open(H+'/projects.json'))['usMarketClosed'])
NONEQ = {'GLD','SLV','DBC','USO','TLT','IEF','LQD','TIP','HYG','BIL'}
FULL = list(cfg['rotation']['universe']); EQ = [t for t in FULL if t not in NONEQ]
SAFE = {'TLT','IEF','LQD','TIP','GLD'}
d=dt.date
class M(P.Model):
    filler='SPY'; spyfilter=False; samebar=False
    def check(self, i, held):
        bear = self.BL[i]
        self.rot = (EQ + [t for t in FULL if t in self.safe]) if bear else EQ
        r = super().check(i, held); new = r[4]
        if not bear and self.filler!='BIL':
            ok = (not self.spyfilter) or self.TR['SPY'][i] > self.A200['SPY'][i]
            if ok:
                b = new.pop('BIL', 0)
                if b > 1e-12: new[self.filler] = new.get(self.filler, 0) + b
        self.LOG[i] = dict(new); return r
_base=None
def fresh(cls):
    global _base
    if _base is None: _base = P.Model(cfg, closed=closed)
    m = copy.copy(_base); m.__class__ = cls; m.rot=list(_base.rot); return m
def bearflag(m, bin=-0.20, bout=-0.10):
    P.BEAR_IN, P.BEAR_OUT = bin, bout
    m.bear(); P.BEAR_IN, P.BEAR_OUT = -0.20, -0.10
    return m.BEAR.copy()
def mk(lag=0, bin=-0.20, bout=-0.10, safe=SAFE, base=False, cost=0.0005, start=None, wd=None, B=None, **kw):
    m = fresh(P.Model if base else M); m.LOG = {}; m.safe = safe
    for k,v in kw.items(): setattr(m,k,v)
    Bf = bearflag(m, bin, bout) if B is None else B
    m.BEAR = Bf
    m.BL = np.r_[np.zeros(lag, bool), Bf[:len(Bf)-lag]] if lag else Bf
    if wd is not None:
        m.FRI = [dd.weekday()==wd for dd in m.D]
    old=P.START
    if start: P.START=start
    m.run(cost=cost); P.START=old
    return m
def st(m, a, b=None):
    D = m.D; i0 = next(i for i, x in enumerate(D) if x >= a); i1 = len(D) if b is None else next(i for i, x in enumerate(D) if x > b)
    c = np.cumprod(1 + m.rets[i0:i1]); yrs = (D[i1-1] - D[i0]).days / 365.25
    dd = c / np.maximum.accumulate(c) - 1
    return (c[-1] ** (1 / yrs) - 1) * 100, dd.min() * 100
W=[('07-26',d(2007,1,3),None),('10-26',d(2010,1,4),None),('5y',d(2021,12,22),None),
   ('08',d(2007,10,1),d(2009,12,31)),('20',d(2020,1,2),d(2020,12,31)),('22',d(2022,1,3),d(2023,6,30))]
def row(n, m):
    print(f"{n:30s}|", ' | '.join(f"{w} {a:.1f}/{b:.1f}" for w,s,e in W for a,b in [st(m,s,e)]), flush=True)
