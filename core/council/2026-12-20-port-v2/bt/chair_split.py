# 의장 시험 4: 축 안 SMH:QQQ 나눔(인프라→활용 원칙 — QQQ 쪽으로 기울이면?) — 축80·회전3, 금요일
import chair_verify as c, json
OUT={}
for sm in (.25,.375,.5,.625):
    r,n,h=c.run(K=3,hold_rank=6,axw=.8,drift=True,fri=True,split={'SMH':sm,'QQQ':1-sm})
    o={p:[float(x) for x in c.st(r,a,z)] for p,a,z in c.PER}; o['밖07~20']=[float(x) for x in c.st(r,'2007-01-03','2020-12-31')]
    OUT[f'SMH {sm:.3f}']=o; print(sm,' | '.join(f'{a} {b[0]}/{b[1]}' for a,b in o.items() if a in ('5년','1년','2007~26','고르기21~24','검증25~26','밖07~20','2022')))
json.dump(OUT,open('chair_split.json','w'),ensure_ascii=False,indent=1)
