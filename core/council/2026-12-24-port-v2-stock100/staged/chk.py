exec(open('/tmp/st/blend.py').read().split("designs={")[0])
sg=[(252,-0.15,-0.05),(252,-0.20,-0.10),(252,-0.25,-0.15)]
for s in ['BG','BG-TLT','BG-IEF','BG-LQD','BG-TIP','BG-GLD']:
    r=run(sg,4,s,0,0); print(s, *[f"{x:.1f}" for x in mdd(r)], '10~26', *[f"{x:.1f}" for x in mdd(r,dt.date(2010,1,4))])
# 평시 낙폭
Fs=[fl(w,b,o) for w,b,o in sg]; f=np.mean(Fs,axis=0)
for wd in range(5):
    r=run(sg,wd,'BG',0,0); i0=next(i for i,x in enumerate(D) if x>=dt.date(2007,1,3))
    c=np.cumprod(1+r[i0:]); dd=c/np.maximum.accumulate(c)-1; ff=f[i0:]
    print('요일',wd,'평시(단계 0) 최악',f"{dd[ff==0].min()*100:.1f}",'전체',f"{dd.min()*100:.1f}", '최악일',D[i0+int(dd.argmin())])
# 단계 기간
for k,(w,b,o) in enumerate(sg):
    F=Fs[k]; on=None; seg=[]
    for i,x in enumerate(D):
        if x<dt.date(2007,1,1): continue
        if F[i] and on is None: on=x
        if not F[i] and on is not None: seg.append(f"{on}~{x}"); on=None
    print(f"단계{k+1}({int(b*100)}%):", ' '.join(seg))
for c in (0.0015,0.003):
    pass
