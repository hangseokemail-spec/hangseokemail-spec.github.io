# 의장 시험 3: 축80 둘레 이웃(회전 자리 수·유지 순위) — 금요일 점검, 흘러감, 0.05%
import chair_verify as c, json
OUT={}
for K,hr in ((2,4),(3,6),(4,6),(4,8),(4,10),(5,10),(6,12)):
  for axw in (.7,.8):
    r,n,h=c.run(K=K,hold_rank=hr,axw=axw,drift=True,fri=True)
    o={p:c.st(r,a,z) for p,a,z in c.PER[:6]}; o['밖07~20']=c.st(r,'2007-01-03','2020-12-31')
    k=f'축{int(axw*100)}·회전{K}·유지{hr}'; OUT[k]={a:[float(x) for x in b] for a,b in o.items()}
    print(k,' | '.join(f'{a} {b[0]}/{b[1]}' for a,b in o.items()))
json.dump(OUT,open('chair_more.json','w'),ensure_ascii=False,indent=1)
