# 의장: 추천·예비안 12/18 종가 구성과 덜기선·다시 들 값, 해마다 수익, 한 해 바꾼 횟수
import chair_verify as c, numpy as np, json, datetime as dt
i=c.N-1; OUT={}
def lines(t):
    p=c.S[t][0]; trv=c.TR[t]; ratio=p[i]/trv[i]   # 총수익선 → 가격 환산
    a200=c.A200[t][i]*ratio; m12=c.M[252][t][i]; bil=c.M[252]['BIL'][i]
    p12=p[i]/(1+m12)*(1+bil) if not np.isnan(m12) else None  # 12개월 수익이 단기채와 같아지는 가격(대략, 배당 무시)
    return dict(종가=round(float(p[i]),2),가격200일선=round(float(a200),2),총수익12개월=round(float(m12)*100,1),단기채12개월=round(float(bil)*100,1),덜기선_12개월=round(float(p12),2) if p12 else None)
for nm,K,hr in (('추천 축80·회전3',3,6),('예비 축80·회전4',4,8)):
    r,n,h=c.run(K=K,hold_rank=hr,axw=.8,drift=True,fri=True)
    tgt=h[-1][1]; rows=[]
    # 회전 순위
    elig=sorted([((c.M[63][t][i]+c.M[126][t][i]+c.M[252][t][i])/3,t) for t in c.ROT if not np.isnan(c.M[252][t][i])],reverse=True)
    rank={t:k+1 for k,(_,t) in enumerate(elig)}
    for t,w in tgt.items():
        d=dict(자산=t,몫=round(w*100,1)); 
        if t!='BIL': d.update(lines(t)); d['회전순위']=rank.get(t)
        rows.append(d)
    i7=c.DATES.index(dt.date(2007,1,3))
    yr={}
    for y in range(2007,2027):
        a=next(k for k,d in enumerate(c.DATES) if d>=dt.date(y,1,1)); z=next((k for k,d in enumerate(c.DATES) if d>=dt.date(y+1,1,1)),c.N)
        yr[y]=round(float(np.prod(1+r[a:z])-1)*100,1)
    OUT[nm]=dict(구성=rows,다음후보=[(t,round(float(s)*100,1)) for s,t in elig[:10]],해마다=yr,연바꿈_2007_26=round(float(n[i7:].sum()/((c.N-i7)/252)),1),연바꿈_5년=round(float(n[-1260:].sum()/5),1))
    print(nm,json.dumps(OUT[nm],ensure_ascii=False))
json.dump(OUT,open('chair_now.json','w'),ensure_ascii=False,indent=1)
