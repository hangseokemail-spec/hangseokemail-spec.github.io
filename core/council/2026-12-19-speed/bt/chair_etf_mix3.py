import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'chair_etf_mix.py')).read().split("rb0=np.nan_to_num")[0])
rq0=np.nan_to_num(rets(QQQ)); rs0=np.nan_to_num(rets(SMH))
s200=sma(SMH,200); below=~np.isnan(s200)&(SMH<s200)
ws=trig(SMH); wq=trig(QQQ); r2,t2=run(QQQ,wq)
for pilot in (0,1/3,1/2,1):
    w=np.where(below,ws*pilot,ws); r1,t1=run(SMH,w)
    for x in (.3,.5):
        show(f'SMH{int(x*100)}(200선 아래면 출구 몫×{round(pilot,2)})+QQQ{int(100-x*100)}',x*r1+(1-x)*r2,x*t1+(1-x)*t2,x*rs0+(1-x)*rq0)
