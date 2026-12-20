# 의장 최종 시험: 매주 마지막 거래일(금) 종가 점검 · 축(SMH·QQQ) 몫 50~100% · 회전 4(유지 8위) · 흘러감 · 비용 0.05/0.15%
import chair_verify as c, numpy as np, json, datetime as dt
OUT={}
i7=c.DATES.index(dt.date(2007,1,3))
for axw in (.6,.7,.8,1.0):
  for cost in (.0005,.0015):
    r,n,h=c.run(K=4,hold_rank=8,axw=axw,drift=True,cost=cost,fri=True)
    o={p:c.st(r,a,z) for p,a,z in c.PER}; o['밖07~20']=c.st(r,'2007-01-03','2020-12-31')
    o['연바꿈']=round(float(n[i7:].sum()/((c.N-i7)/252)),1)
    yr={y:round(float((np.prod(1+r[c.DATES.index(next(d for d in c.DATES if d>=dt.date(y,1,1))):(c.DATES.index(next(d for d in c.DATES if d>=dt.date(y+1,1,1))) if y<2026 else c.N)])-1)*100),1) for y in range(2007,2027)}
    o['해마다']=yr; o['12/18 목표']=h[-1]
    # 단기채 몫
    bil=[w.get('BIL',0) for _,w in h]; o['BIL 평균·최대%']=(round(100*float(np.mean(bil)),1),round(100*float(np.max(bil)),1))
    k=f'축{int(axw*100)}·비용{cost*100:.2f}%'; OUT[k]=o; print(k,{p:o[p] for p in ['5년','2년','1년','2007~26','고르기21~24','검증25~26','밖07~20','2008','2020','2022','연바꿈','BIL 평균·최대%']})
  print(' 12/18',OUT[f'축{int(axw*100)}·비용0.05%']['12/18 목표'])
json.dump(OUT,open('chair_final.json','w'),ensure_ascii=False,indent=1,default=float)
