"""국내 큰 회사(지금 상장된 163곳)에 ta-2를 그대로 대 본 결과 → ../stats_kr.json. 허브 맨 위 폴더에서: python3 ta/research/kr_check.py"""
import sys,json,datetime as dt,numpy as np,pandas as pd
sys.path.insert(0,'ta');import rules as R
U=json.load(open('stock/data/universe.json'));L=U if isinstance(U,list) else next(v for v in U.values() if isinstance(v,list))
F=[]
for k in [x['k'] for x in L if x['m']=='KR' and x['t']=='stock']:
    try:j=json.load(open(f'stock/data/px/{k}.json'))
    except FileNotFoundError:continue
    c=pd.Series(j['c'],dtype=float);n=j['d0'];d=pd.Timestamp(str(n))+pd.to_timedelta(np.r_[0,np.cumsum(j['dd'])],unit='D')
    if len(c)<330 or c.min()<=0 or len(d)!=len(c):continue
    f=c[::-1].rolling(60).min()[::-1].shift(-1)
    F.append(pd.DataFrame(dict(d=d,s=R.states(list(c)),x=(f/c-1<=-.2).where(f.notna()),r=c.shift(-60)/c-1)).dropna())
D=pd.concat(F);D['x']=D.x.astype(float);print(len(F),'종목')
O={}
for a,b in(('2001','2017'),('2018','2026')):
    E=D[(D.d>=a)&(D.d<=b+'-12-31')];print(a,b,len(E),E.d.max().date(),E.x.mean().round(3),E.groupby('s').x.agg(['size','mean']).round(3).to_dict())
    al=E.groupby('d').x.mean();G=E.groupby('s');O[a]=dict(start=str(E.d.min().date()),end=str(E.d.max().date()),stocks=len(F),all=dict(n=len(E),drop20=E.x.mean(),win60=float((E.r>0).mean())),states={k:dict(n=len(g),drop20=g.x.mean(),win60=float((g.r>0).mean())) for k,g in G},same_day={})
    for s in('buy','avoid'):
        g=E[E.s==s].groupby('d').x.agg(['mean','size']);z=(g['mean']-al.reindex(g.index))[g['size']>=5];q=z.index.to_period('Q');u=z-z.mean();se=np.sqrt((u.groupby(q).sum()**2).sum())/len(z);O[a]['same_day'][s]=dict(diff=z.mean(),t=z.mean()/se);print(s,f'{z.mean()*100:+.2f}%p t {z.mean()/se:.1f}')
json.dump(dict(early=O['2001'],late=O['2018']),open('ta/stats_kr.json','w'),ensure_ascii=False,indent=1)
