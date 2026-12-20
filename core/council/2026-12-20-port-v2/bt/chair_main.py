# 의장 본표: 금요일 점검 · 몫 흘러감 · '권고가 나는 날에만' 모든 자리를 규칙 몫으로 맞춤(only_change) — final.md 2절 숫자
import chair_verify as c, numpy as np, json, datetime as dt
q=c.TR['QQQ']; h20=np.r_[np.nan,[np.nanmax(q[max(0,i-20):i]) for i in range(1,c.N)]]
UP=np.zeros(c.N,bool); on=False; pk=0
for i in range(21,c.N):
    if not on and q[i]>h20[i]: on=True; pk=q[i]
    if on:
        pk=max(pk,q[i])
        if q[i]<pk*.95: on=False
    UP[i]=on
UPR=np.r_[False,UP[:-1]]
def idx(a,z): 
    i0=next(i for i,d in enumerate(c.DATES) if d>=dt.date.fromisoformat(a)); i1=c.N if z is None else next(i for i,d in enumerate(c.DATES) if d>dt.date.fromisoformat(z)); return i0,i1
OUT={}; i7=c.DATES.index(dt.date(2007,1,3))
for nm,K,hr in (('추천 축80·회전3',3,6),('예비 축80·회전4',4,8)):
    for cost in (.0005,.0015):
        r,n,h=c.run(K=K,hold_rank=hr,axw=.8,drift=True,fri=True,only_change=True,cost=cost)
        o={}
        for p,a,z in c.PER+[('밖07~20','2007-01-03','2020-12-31')]:
            i0,i1=idx(a,z); cg,md=c.st(r,a,z); m=UPR[i0:i1]
            o[p]=dict(CAGR=float(cg),MDD=float(md),포착=round(float(np.log1p(r[i0:i1][m]).sum()/np.log1p(c.S['QQQ'][1][i0:i1][m]).sum()*100)),권고연=round(float(n[i0:i1].sum()/((i1-i0)/252)),1))
        bil=[w.get('BIL',0) for _,w in h]; o['BIL평균최대']=[round(100*float(np.mean(bil)),1),round(100*float(np.max(bil)),1)]
        o['12/18']=h[-1]; OUT[f'{nm}·비용{cost*100:.2f}%']=o
        print(nm,cost,{p:(v['CAGR'],v['MDD'],v['포착'],v['권고연']) for p,v in o.items() if isinstance(v,dict)},o['BIL평균최대'])
json.dump(OUT,open('chair_main.json','w'),ensure_ascii=False,indent=1)
