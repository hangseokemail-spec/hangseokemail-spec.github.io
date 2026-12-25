import sys; sys.path.insert(0,'/tmp/fable2')
from core import *
def flag(win, bin, bout):   # 고침: 오늘 포함 252개(i-251..i)
    on=False; F=np.zeros(N,bool)
    for i in range(N):
        w=tr[max(0,i-win+1):i+1]; w=w[~np.isnan(w)]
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
def run2(i0, TE, TD, f, fri, cost=0.0005, daily=True):
    """한 포트: 점검일엔 두 판 새로, 단계는 daily면 날마다 확인. 체결은 판정 다음 날 종가(i+1). 대기는 날짜별 큐(덮어쓰기 없음)."""
    cur=vec({'BIL':1.0}); tgt=cur.copy(); q={}; r=np.zeros(N); E=Dd=None; fk=None
    for i in range(i0,N):
        rr=float(cur@RM[i]); r[i]=rr; cur=cur*(1+RM[i])/(1+rr)
        if i in q:
            t=np.abs(q[i]-cur).sum(); r[i]-=t*cost; cur=q.pop(i).copy()
        if fri[i]: E,Dd=TE[i],TD[i]
        if E is None: continue
        if fri[i] or (daily and f[i]!=fk):
            fk=f[i]; new=(1-fk)*E+fk*Dd
            if np.abs(new-tgt).max()>1e-9:
                tgt=new
                if i+1<N: q[i+1]=new
    return r
def mdd(r,a=dt.date(2007,1,3),b=None):   # 고침: 시작값 1.0도 고점에 넣음
    i0=next(i for i,x in enumerate(D) if x>=a); i1=N if b is None else next(i for i,x in enumerate(D) if x>b)
    c=np.r_[1.0,np.cumprod(1+r[i0:i1])]; yrs=(D[i1-1]-D[i0]).days/365.25
    dd=c/np.maximum.accumulate(c)-1
    return (c[-1]**(1/yrs)-1)*100, dd.min()*100, D[max(i0,i0+int(dd.argmin())-1)]
