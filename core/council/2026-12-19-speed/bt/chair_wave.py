# 의장 초안① 새 시험: '추세 안 조정 vs 추세 끝' 확률 — 허브 맨 위에서 실행
import sys, os, json
sys.path.insert(0, 'core/council/2026-12-19-speed/bt')
from flow_lib import *
SPY=M['SPY']; QQQ=M['QQQ']; SMH=M['SMH']; HI=M['HYG']/M['IEF']; DEF=(M['XLP']/SPY + M['XLU']/SPY*(M['XLP'][0]/M['XLU'][0]))
ab=np.array([(P[t]>sma(P[t],50)).astype(float)+np.where(np.isnan(sma(P[t],50)),np.nan,0) for t in P]); BR=np.nanmean(ab,0)*100
s200spy=sma(SPY,200); hi60=mom(HI,60); def10=mom(DEF,10); smhrs10=mom(SMH/SPY,10)
theme_of={t:k for k,v in MEM.items() for t in v}
tsma={k:sma(TI[k],200) for k in TI}
DIP, END_, H = .10, .25, 120
ev=[]
for t,a in P.items():
    s2=sma(a,200); sl=np.full(N,np.nan); sl[20:]=s2[20:]/s2[:-20]-1
    i=F0; 
    while i<N-1:
        w=a[i-119:i+1] if i>=119 else None
        if w is None or np.isnan(a[i]) or np.isnan(w).sum()>0: i+=1; continue
        pk_i=i-119+int(np.argmax(w))
        pk=a[pk_i]
        if a[i]<=pk*(1-DIP) and a[i-1]>pk*(1-DIP) and not np.isnan(s2[pk_i]) and a[pk_i]>s2[pk_i] and sl[pk_i]>0:
            # 결과
            out='흐지부지'; j_end=min(N-1,i+H)
            for j in range(i+1,j_end+1):
                if a[j]<=pk*(1-END_): out='끝'; break
                if a[j]>=pk: out='조정'; break
            if out=='흐지부지' and i+H>=N: out='진행중'
            k=theme_of[t]
            f={'종목200위':a[i]>s2[i],'200기울기+':sl[i]>0,'테마200위':TI[k][i]>tsma[k][i],'폭50+':BR[i]>=50,'신용60+':hi60[i]>=0,
               'SPY200위':SPY[i]>s200spy[i],'방어주이동아님':not(def10[i]>=.02),'반도체RS붕괴아님':not(smhrs10[i]<=-.04),'느린낙폭(10일+)':(i-pk_i)>10}
            ev.append(dict(t=t,i=i,d=str(DATES[i]),out=out,f=f,r20=fwd(a,i,20),r60=fwd(a,i,60),m20=fwd(SPY,i,20),m60=fwd(SPY,i,60)))
            i+=20; continue
        i+=1
def per(e,p):
    d=DATES[e['i']]; 
    if p=='고르기': return d<SPLIT
    if p=='밖': return d>=SPLIT
    if p=='1년': return d>=WIN[2][1]
    return True
res={'건수':{},'기준률':{},'재료':{}}
for p in ['고르기','밖','1년']:
    E=[e for e in ev if per(e,p) and e['out'] in('끝','조정','흐지부지')]
    n=len(E); ne=sum(e['out']=='끝' for e in E); nc=sum(e['out']=='조정' for e in E)
    res['건수'][p]=dict(n=n,끝=ne,조정=nc,흐지부지=n-ne-nc, 진행중=sum(1 for e in ev if per(e,p) and e['out']=='진행중'))
    res['기준률'][p]=round(ne/max(1,n)*100,1)
for fk in ev[0]['f']:
    o={}
    for p in ['고르기','밖','1년']:
        E=[e for e in ev if per(e,p) and e['out'] in('끝','조정','흐지부지')]
        y=[e for e in E if e['f'][fk]]; nn=[e for e in E if not e['f'][fk]]
        pe=lambda L: round(sum(e['out']=='끝' for e in L)/max(1,len(L))*100,1)
        o[p]=f"참 {pe(y)}%(n{len(y)}) / 거짓 {pe(nn)}%(n{len(nn)})"
    res['재료'][fk]=o
# 고르기 기간에서 '끝' 확률을 낮춘 재료만 점수로(같은 몫)
good=[]
for fk in ev[0]['f']:
    E=[e for e in ev if per(e,'고르기') and e['out'] in('끝','조정','흐지부지')]
    y=[e for e in E if e['f'][fk]]; nn=[e for e in E if not e['f'][fk]]
    if y and nn and (sum(e['out']=='끝' for e in y)/len(y)) < (sum(e['out']=='끝' for e in nn)/len(nn))-0.03: good.append(fk)
res['고른재료']=good
for e in ev: e['s']=sum(e['f'][k] for k in good)
res['점수별']={}
for p in ['고르기','밖','1년']:
    E=[e for e in ev if per(e,p) and e['out'] in('끝','조정','흐지부지')]
    mx=len(good); bins=[(0,mx//3),(mx//3+1,2*mx//3),(2*mx//3+1,mx)]
    o={}
    for lo,hi in bins:
        L=[e for e in E if lo<=e['s']<=hi]
        if not L: continue
        ex20=[e['r20']-e['m20'] for e in L]; ex60=[e['r60']-e['m60'] for e in L if not np.isnan(e['r60'])]
        ci=boot([e['i'] for e in L if not np.isnan(e['r60'])],ex60,block=20)
        o[f'{lo}~{hi}점']=dict(n=len(L),끝확률=round(sum(e['out']=='끝' for e in L)/len(L)*100,1),조정확률=round(sum(e['out']=='조정' for e in L)/len(L)*100,1),
           눌림산뒤60일시장대비=round(float(np.nanmean(ex60))*100,1),구간=[round(x*100,1) for x in ci],눌림산뒤20일=round(float(np.nanmean(ex20))*100,1))
    res['점수별'][p]=o
# 브라이어(점수→확률: 고르기 기간 칸별 끝확률을 밖에 그대로)
cal={}
E0=[e for e in ev if per(e,'고르기') and e['out'] in('끝','조정','흐지부지')]
for s in range(len(good)+1):
    L=[e for e in E0 if e['s']==s]; cal[s]=(sum(e['out']=='끝' for e in L)+5*res['기준률']['고르기']/100)/(len(L)+5)
E1=[e for e in ev if per(e,'밖') and e['out'] in('끝','조정','흐지부지')]
y=np.array([e['out']=='끝' for e in E1],float); pm=np.array([cal[e['s']] for e in E1]); b0=res['기준률']['고르기']/100
bs=np.mean((pm-y)**2); bsr=np.mean((b0-y)**2); res['밖_브라이어']=dict(모델=round(bs,4),기준률=round(bsr,4),BSS=round((1-bs/bsr)*100,1))
res['칸확률(고르기→밖)']={s:round(v*100,1) for s,v in cal.items()}
# 지금(마지막 날) 열린 사건
res['지금_열린']=[dict(t=e['t'],d=e['d'],s=e['s'],out=e['out']) for e in ev if e['out']=='진행중'][-40:]
json.dump(res,open(sys.argv[1],'w'),ensure_ascii=False,indent=1,default=str)
print(json.dumps({k:v for k,v in res.items() if k!='지금_열린'},ensure_ascii=False,indent=1,default=str))
print(len(res['지금_열린']))
# 덧붙임: b-research가 2021~24 QQQ 경보로 고른 두 재료(반도체 상대강도 붕괴·방어주 이동)만으로 — 이 시험의 결과를 보고 고르지 않은 것
o={}
for p in ['고르기','밖','1년']:
    E=[e for e in ev if per(e,p) and e['out'] in('끝','조정','흐지부지')]
    for k in (0,1,2):
        L=[e for e in E if (int(not e['f']['반도체RS붕괴아님'])+int(not e['f']['방어주이동아님']))==k]
        if L:
            ex60=[e['r60']-e['m60'] for e in L if not np.isnan(e['r60'])]
            o[f'{p}|경보{k}개']=dict(n=len(L),끝=round(sum(e['out']=='끝' for e in L)/len(L)*100,1),조정=round(sum(e['out']=='조정' for e in L)/len(L)*100,1),시장대비60=round(float(np.nanmean(ex60))*100,1),구간=[round(x*100,1) for x in boot([e['i'] for e in L if not np.isnan(e['r60'])],ex60,block=20)])
print(json.dumps(o,ensure_ascii=False,indent=0))
json.dump(o,open(sys.argv[1].replace('.json','_two.json'),'w'),ensure_ascii=False)
