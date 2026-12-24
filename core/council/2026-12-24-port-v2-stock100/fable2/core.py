import sys, json, datetime as dt, numpy as np, copy, pickle, itertools, time
H='/home/claude/hangseokemail-spec.github.io'
sys.path.insert(0, H+'/core/criteria/engine')
import port_v2 as P
cfg = json.load(open(H+'/core/criteria/current.json'))['portfolio_v2']
closed = set(json.load(open(H+'/projects.json'))['usMarketClosed'])
NONEQ = {'GLD','SLV','DBC','USO','TLT','IEF','LQD','TIP','HYG','BIL'}
FULL = list(cfg['rotation']['universe']); EQ = [t for t in FULL if t not in NONEQ]
BG = ['TLT','IEF','LQD','TIP','GLD']
base = P.Model(cfg, closed=closed); N=base.N; D=base.D
TK = sorted(base.R); TI={t:k for k,t in enumerate(TK)}
RM = np.array([base.R[t] for t in TK]).T   # N x T
tr = base.TR['SPY']
def vec(d):
    v=np.zeros(len(TK))
    for t,w in d.items(): v[TI[t]]+=w
    return v
def checkdays(wd):
    if wd=='wl': return list(base.FRI)
    return [x.weekday()==wd for x in D]
def boards(rot, filler, fri, start='2006-06-01'):
    """continuous shadow board: target vector per check day (own held state)"""
    m=copy.copy(base); m.rot=list(rot)
    i0=next(i for i,x in enumerate(D) if x>=dt.date.fromisoformat(start))
    held=[]; T={}
    for i in range(i0,N):
        if not fri[i]: continue
        ax,elig,up,keep,new,b=m.check(i,held); held=keep
        if filler!='BIL':
            x=new.pop('BIL',0)
            if x>1e-12: new[filler]=new.get(filler,0)+x
        T[i]=vec(new)
    return i0,T
def flag(win, bin, bout):
    on=False; F=np.zeros(N,bool)
    for i in range(N):
        w=tr[max(0,i-win):i+1]; w=w[~np.isnan(w)]
        if not len(w) or np.isnan(tr[i]): F[i]=on; continue
        dd=tr[i]/w.max()-1
        if not on and dd<=bin: on=True
        elif on and dd>bout: on=False
        F[i]=on
    return F
_c={}
def stage(shift=0.0, lag=0, sig=((-.15,-.05),(-.20,-.10),(-.25,-.15))):
    k=(round(shift,3),lag,sig)
    if k not in _c:
        f=np.mean([flag(252,a+shift,b+shift) for a,b in sig],axis=0)
        if lag: f=np.r_[np.zeros(lag),f[:-lag]]
        _c[k]=f
    return _c[k]
def run(i0, TE, TD, f, fri, cost=0.0005, fill=1, always=False):
    """single portfolio; target=(1-f)*E+f*D on check days; rebalance only when target changes; fill at close i+fill"""
    cur=vec({'BIL':1.0}); tgt=cur.copy(); pend=None; r=np.zeros(N); turn_tot=0; ntr=0
    for i in range(i0,N):
        rr=float(cur@RM[i]); r[i]=rr
        cur=cur*(1+RM[i])/(1+rr)
        if pend is not None and i==pend[0]:
            t=np.abs(pend[1]-cur).sum(); r[i]-=t*cost; cur=pend[1].copy(); pend=None; turn_tot+=t; ntr+=1
        if not fri[i]: continue
        new=(1-f[i])*TE[i]+f[i]*TD[i]
        if always or np.abs(new-tgt).max()>1e-9:
            tgt=new
            if i+fill<N: pend=(i+fill,new)
    return r, turn_tot, ntr
def mdd(r,a=dt.date(2007,1,3),b=None):
    i0=next(i for i,x in enumerate(D) if x>=a); i1=N if b is None else next(i for i,x in enumerate(D) if x>b)
    c=np.cumprod(1+r[i0:i1]); yrs=(D[i1-1]-D[i0]).days/365.25
    dd=c/np.maximum.accumulate(c)-1
    return (c[-1]**(1/yrs)-1)*100, dd.min()*100, D[i0+int(dd.argmin())]
