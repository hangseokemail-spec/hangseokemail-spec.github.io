import sys; sys.path.insert(0,'/tmp/ast'); from eng import *
EPS=1e-9
def flag(win, bin, bout, info=None):
    on=False; F=np.zeros(N,bool)
    for i in range(N):
        w=tr[max(0,i-win+1):i+1]; w=w[~np.isnan(w)]
        if not len(w) or np.isnan(tr[i]): F[i]=on; continue
        dd=tr[i]/w.max()-1
        if not on and dd<=bin+EPS: on=True
        elif on and dd>bout+EPS:
            on=False
            if info is not None:   # 옛 고점이 창에서 빠져 풀린 것인지: 켜진 동안의 최고점 대비
                hi_all=np.nanmax(tr[max(0,i-756):i+1]); info.append((D[i],round(dd*100,1),round((tr[i]/hi_all-1)*100,1)))
        F[i]=on
    return F
_c2={}
def stage(shift=0.0, lag=0, sig=None):
    k=(round(shift,3),lag,sig)
    if k not in _c2:
        f=np.mean([flag(252,a+shift,b+shift) for a,b in sig],axis=0)
        if lag: f=np.r_[np.zeros(lag),f[:-lag]]
        _c2[k]=f
    return _c2[k]
def run2(i0, TE, TD, f, fri, cost=0.0005, daily=True):
    cur=vec({'BIL':1.0}); tgt=cur.copy(); q={}; r=np.zeros(N); E=Dd=None; fk=None
    for i in range(i0,N):
        rr=float(cur@RM[i]); cur=cur*(1+RM[i])/(1+rr); g=1+rr
        if i in q:
            t=np.abs(q[i]-cur).sum(); g*=(1-t*cost); cur=q.pop(i).copy()
        r[i]=g-1
        if fri[i]: E,Dd=TE[i],TD[i]
        if E is None: continue
        if fri[i] or (daily and f[i]!=fk):
            fk=f[i]; new=(1-fk)*E+fk*Dd
            if np.abs(new-tgt).max()>1e-9:
                tgt=new
                if i+1<N: q[i+1]=new
    return r
SB=((-.12,-.04),(-.17,-.08),(-.22,-.12))
SD=((-.13,-.04),(-.18,-.09),(-.23,-.13))
SA=((-.15,-.05),(-.20,-.10),(-.25,-.15))
