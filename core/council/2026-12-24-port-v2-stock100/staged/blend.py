import pickle, numpy as np, itertools, datetime as dt
S=pickle.load(open('/tmp/st/sl.pkl','rb')); D=S['D']; tr=S['TR']; N=len(D)
def flag(win, bin, bout):
    on=False; F=np.zeros(N,bool)
    for i in range(N):
        w=tr[max(0,i-win):i+1]; w=w[~np.isnan(w)]
        if not len(w) or np.isnan(tr[i]): F[i]=on; continue
        dd=tr[i]/w.max()-1
        if not on and dd<=bin: on=True
        elif on and dd>bout: on=False
        F[i]=on
    return F   # 종가 i 기준
cache={}
def fl(win,bin,bout):
    k=(win,round(bin,3),round(bout,3))
    if k not in cache: cache[k]=flag(win,bin,bout)
    return cache[k]
def run(sigs, wd, safe, lag, shift):
    Fs=[fl(w,b+shift,o+shift) for w,b,o in sigs]
    f_now=np.mean(Fs,axis=0)
    if lag: f_now=np.r_[np.zeros(lag),f_now[:-lag]]
    fri=S['FRI'][wd]; E=S[('E',wd)]; B=S[(safe,wd)]
    f=np.zeros(N); cur=0.0; pend=None
    r=np.zeros(N)
    for i in range(N):
        if pend is not None and i==pend[0]: 
            r_cost=abs(pend[1]-cur)*2*0.0005; cur=pend[1]; pend=None
        else: r_cost=0
        r[i]=(1-cur)*E[i]+cur*B[i]-r_cost
        if fri[i]: pend=(i+2,f_now[i]) if i+2<N else None
    return r
def mdd(r,a=dt.date(2007,1,3)):
    i0=next(i for i,x in enumerate(D) if x>=a); c=np.cumprod(1+r[i0:]); yrs=(D[-1]-D[i0]).days/365.25
    return (c[-1]**(1/yrs)-1)*100,(c/np.maximum.accumulate(c)-1).min()*100
def fiveyr(r): return mdd(r,dt.date(2021,12,22))
designs={
 '한 번에(−20)':[(252,-0.20,-0.10)],
 '세 단계(−15·−20·−25)':[(252,-0.15,-0.05),(252,-0.20,-0.10),(252,-0.25,-0.15)],
 '네 단계(−15·−20·−25·−30)':[(252,-0.15,-0.05),(252,-0.20,-0.10),(252,-0.25,-0.15),(252,-0.30,-0.20)],
 '두 창 세 단계(252·126일)':[(252,-0.15,-0.05),(252,-0.20,-0.10),(252,-0.25,-0.15),(126,-0.15,-0.05),(126,-0.20,-0.10),(126,-0.25,-0.15)],
 '두 단계(−15·−25)':[(252,-0.15,-0.05),(252,-0.25,-0.15)],
}
print('v2', *[f"{x:.1f}" for x in mdd(S['v2'])], '5y', *[f"{x:.1f}" for x in fiveyr(S['v2'])])
for nm,sg in designs.items():
    for safe in ('BO','BG'):
        res=[]
        for wd,lag,sh in itertools.product(range(5),(0,10,20),(-0.02,0,0.02)):
            r=run(sg,wd,safe,lag,sh); res.append(mdd(r)[1])
        r0=run(sg,4,safe,0,0); c,m=mdd(r0); c5,m5=fiveyr(r0)
        res=np.array(res)
        print(f"{nm:24s} {safe} | 기본 {c:.1f}/{m:.1f} 5y {c5:.1f}/{m5:.1f} | 45조합 중앙 {np.median(res):.1f} 최악 {res.min():.1f} −40넘음 {np.mean(res<-40)*100:.0f}% −50넘음 {np.mean(res<-50)*100:.0f}%",flush=True)
