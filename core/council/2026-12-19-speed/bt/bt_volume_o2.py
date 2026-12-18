# 오퍼스② (e) 거래량 확인 돌파 vs 가격만 돌파 — chart/data/t OHLCV(2025-09~2026-12-17)
import json, glob, collections, numpy as np
HUB='.'
D={}
for f in glob.glob(f'{HUB}/chart/data/t/*.json'):
    d=json.load(open(f)); c=d.get('chart') or {}
    if not c or len(c.get('t',[]))<150: continue
    D[d['ticker']]=dict(t=c['t'],c=np.array(c['c'],float),v=np.array(c['v'],float),h=np.array(c['h'],float),ma200=np.array([x if x is not None else np.nan for x in c['ma200']],float))
T=sorted(set(D['QQQ']['t']))
ix={t:i for i,t in enumerate(T)}; N=len(T)
def align(x):
    a=np.full(N,np.nan); 
    for t,cv in zip(x['t'],x['c']):
        if t in ix: a[ix[t]]=cv
    return a
Q=align(D['QQQ']); S=align(D['SMH'])
ETF={'QQQ','SMH','SPY','IWM','DIA','XLK','XLV','XLF','XLE','XLI','XLY','XLP','XLU','XLB','XLRE','XLC','SOXX','TLT','HYG','GLD','SLV','RSP'}
rng=np.random.default_rng(3)
rows=[]
for tk,x in D.items():
    if tk in ETF or x['t']!=T[-len(x['t']):] : 
        if tk in ETF: continue
    c,v=x['c'],x['v']; n=len(c); off=ix.get(x['t'][0])
    if off is None or len(x['t'])!=N-off: continue
    if np.nanmax(np.abs(np.diff(np.log(c))))>0.7: continue  # 분할 의심 제외
    last=-99
    for i in range(61,n-1):
        hi=np.nanmax(c[i-60:i]); hi_prev=np.nanmax(c[i-61:i-1])
        if not (c[i]>hi and c[i-1]<=hi_prev): continue
        if i-last<10: continue
        last=i
        vr=v[i]/np.nanmean(v[i-50:i]) if i>=50 else np.nan
        vr2=(v[i]+v[i-1])/2/np.nanmean(v[i-50:i])
        gi=i+off
        below200 = c[i]<x['ma200'][i] if not np.isnan(x['ma200'][i]) else None
        jump = c[i]/c[i-1]-1
        rec=dict(tk=tk,d=T[gi],vr=vr,vr2=vr2,b200=below200,jump=jump)
        for B,bn in ((Q,'QQQ'),(S,'SMH')):
            for lag in (0,1):
                for h in (5,10,20):
                    j=gi+h; k=gi+lag
                    if j<N:
                        rec[(bn,lag,h)]=((B[k]/B[gi])*c[i+h]/c[i+lag]-B[j]/B[gi])*100
        rows.append(rec)
print('돌파 신호',len(rows),'종목',len(D),'기간',T[61],'~',T[-1])
def bydate(sel,key):
    g=collections.defaultdict(list)
    for r in sel:
        if key in r: g[r['d']].append(r[key])
    return {d:np.mean(z) for d,z in g.items()}
def s(sel,key):
    v=np.array([r[key] for r in sel if key in r]); g=bydate(sel,key)
    if len(v)<5: return f'n{len(v)}'
    gv=np.array(list(g.values()))
    bs=[gv[rng.integers(0,len(gv),len(gv))].mean() for _ in range(1000)]
    return f"평균 {v.mean():+.2f} 중앙 {np.median(v):+.2f} 이긴 {np.mean(v>0)*100:.0f}% 하위10 {np.percentile(v,10):+.1f} n{len(v)} | 날짜묶음 {gv.mean():+.2f} CI90[{np.percentile(bs,5):+.2f},{np.percentile(bs,95):+.2f}] 날{len(gv)}"
out=[]
for bn in ('QQQ','SMH'):
  for lag in (1,0):
    for h in (5,10,20):
        k=(bn,lag,h)
        for name,f in (('전체 돌파',lambda r:True),('거래량≥1.4배',lambda r:r['vr']>=1.4),('거래량<1.4배',lambda r:r['vr']<1.4),('거래량≥2배',lambda r:r['vr']>=2.0),('이틀평균≥1.4배',lambda r:r['vr2']>=1.4)):
            out.append(f"{bn} lag{lag} h{h} {name}: {s([r for r in rows if f(r)],k)}")
# 최근 3개월만
import datetime as dt
cut=T[-63]
for bn in ('QQQ','SMH'):
    for h in (5,10,20):
        k=(bn,1,h)
        for name,f in (('거래량≥1.4배',lambda r:r['vr']>=1.4),('거래량<1.4배',lambda r:r['vr']<1.4)):
            out.append(f"최근3개월 {bn} lag1 h{h} {name}: {s([r for r in rows if f(r) and r['d']>=cut],k)}")
print('\n'.join(out))
# 거래량 차이 부트(날짜 짝 없음 → 두 집단 평균 차, 날짜묶음 부트)
for bn in ('QQQ','SMH'):
    for h in (5,10,20):
        k=(bn,1,h); a=np.array(list(bydate([r for r in rows if r['vr']>=1.4],k).values())); b=np.array(list(bydate([r for r in rows if r['vr']<1.4],k).values()))
        bs=[a[rng.integers(0,len(a),len(a))].mean()-b[rng.integers(0,len(b),len(b))].mean() for _ in range(2000)]
        print(f"차이(1.4배 이상−미만) {bn} lag1 h{h}: {a.mean()-b.mean():+.2f} CI90[{np.percentile(bs,5):+.2f},{np.percentile(bs,95):+.2f}]")
json.dump({'신호수':len(rows),'결과':out},open('core/council/2026-12-19-speed/bt/bt_volume_o2.json','w'),ensure_ascii=False,indent=1)
