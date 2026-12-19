# 의장 초안② 보조 시험: (1) ETF판 SMH50+QQQ50 (2) 눌림 되사기 덧붙이기 (3) 계좌 안전선. 원칙은 dd_score.py와 같음(다음 장 종가 체결, 0.05%).
import sys, os
BT='/home/user/hangseokemail-spec.github.io/core/council/2026-12-19-speed/bt'; sys.path.insert(0, BT)
from flow_lib import *
from res_sig import SMH, QQQ
COST=.0005
BASK='NVDA AVGO AMD TSM MU AMAT LRCX KLAC ASML ANET MRVL'.split()
BASKET=np.cumprod(1+np.nan_to_num(np.nanmean(np.array([R[t] for t in BASK]),0)))
def run(a,w):
    r=np.nan_to_num(rets(a)); ww=np.r_[[1,1],np.asarray(w,float)[:-2]]; t=np.abs(np.diff(ww,prepend=1)); return ww*r-t*COST,t
PER=[('5년',F5,N),('2년',IDX[min(x for x in DATES if x>=WIN[1][1])],N),('1년',IDX[min(x for x in DATES if x>=WIN[2][1])],N),('3개월',IDX[min(x for x in DATES if x>=WIN[4][1])],N),('고르기',F0,ISPL),('검증',ISPL,N)]
def st(r,i0,i1):
    c=np.cumprod(1+r[i0:i1]); pk=np.maximum.accumulate(np.r_[1,c])[1:]; dd=c/pk-1
    def ep(x):
        n,on=0,False
        for v in dd:
            if not on and v<=-x: n+=1; on=True
            if v>=0: on=False
        return n
    y=len(c)/252; return round(dd.min()*100,1),ep(.15),ep(.20),round((c[-1]**(1/y)-1)*100,1)
def show(nm,r,t,b):
    s=[]
    for p,i0,i1 in PER:
        a=st(r,i0,i1); q=st(b,i0,i1); s.append(f"{p} {a[0]}({q[0]}) {a[1]}/{a[2]} 내줌{round(q[3]-a[3],1)} 바꿈{int((t[i0:i1]>1e-9).sum())}")
    print(nm,' | '.join(s))
def trig(a,cut=-.03,hw=20):
    m=mom(a,10); h=rmax(a,hw); w=np.ones(N); on=True
    for i in range(1,N):
        if on and m[i]<=cut: on=False
        elif not on and a[i]>=h[i-1]: on=True
        w[i]=1 if on else 0
    return w
def dipadd(a,need200=True,deep=.08,half=.5):
    # 덜어 둔 상태에서: (200일선 위) & 20일 고점 대비 −deep 이하 & 오늘 오름이 평소(20일 |r| 평균)의 1.5배 넘음 → half 되삼.
    # 되산 몫은 그날까지 10일 최저 종가 아래로 닫히면 버림. 20일 고점 돌파면 전부 다시(기본 규칙).
    m=mom(a,10); h=rmax(a,20); s200=sma(a,200); r=rets(a); av=sma(np.abs(r),20); w=np.ones(N); on=True; part=0; stop=None; n_add=0
    for i in range(21,N):
        if on and m[i]<=-.03: on=False; part=0
        elif not on and a[i]>=h[i-1]: on=True; part=0
        if not on:
            if part>0 and a[i]<stop: part=0
            elif part==0 and (a[i]>s200[i] or not need200) and a[i]/h[i]-1<=-deep and r[i]>1.5*av[i]:
                part=half; stop=np.nanmin(a[i-10:i]); n_add+=1
        w[i]=1 if on else part
    return w,n_add
rb0=np.nan_to_num(rets(BASKET)); rq0=np.nan_to_num(rets(QQQ)); rs0=np.nan_to_num(rets(SMH))
rq,tq=run(QQQ,trig(QQQ)); rb,tb=run(BASKET,trig(BASKET)); rs,ts=run(SMH,trig(SMH))
print('기준일',DATES[-1])
show('[가] 바구니50+QQQ50 출구',.5*rb+.5*rq,.5*tb+.5*tq,.5*rb0+.5*rq0)
show('[ETF] SMH50+QQQ50 출구',.5*rs+.5*rq,.5*ts+.5*tq,.5*rs0+.5*rq0)
show('[ETF] SMH30+QQQ70 출구',.3*rs+.7*rq,.3*ts+.7*tq,.3*rs0+.7*rq0)
show('[ETF] SMH70+QQQ30 출구',.7*rs+.3*rq,.7*ts+.3*tq,.7*rs0+.3*rq0)
for need,deep in ((True,.08),(True,.10),(False,.10)):
    wb,nb=dipadd(BASKET,need,deep); wq,nq=dipadd(QQQ,need,deep)
    rb2,tb2=run(BASKET,wb); rq2,tq2=run(QQQ,wq)
    show(f'[눌림 되사기 200선{need} −{int(deep*100)}% 반] 바구니50+QQQ50 (되삼 {nb}+{nq}번)',.5*rb2+.5*rq2,.5*tb2+.5*tq2,.5*rb0+.5*rq0)
    ws,ns=dipadd(SMH,need,deep); rs2,ts2=run(SMH,ws)
    show(f'[눌림 되사기 200선{need} −{int(deep*100)}% 반] SMH50+QQQ50 (되삼 {ns}+{nq}번)',.5*rs2+.5*rq2,.5*ts2+.5*tq2,.5*rs0+.5*rq0)
# 계좌 안전선: 섞은 계좌가 고점 대비 −12%면 다음 장부터 전체 반, 계좌가 20일 최고를 다시 넘으면 풀기
def guard(r,cut=-.12):
    out=np.zeros(N); eq=1; pk=1; hist=[1]; g=1; t=np.zeros(N)
    for i in range(N):
        out[i]=g*r[i]; eq*=1+out[i]; pk=max(pk,eq); hist.append(eq)
        ng=g
        if g==1 and eq/pk-1<=cut: ng=.5
        elif g<1 and eq>=max(hist[-21:-1]): ng=1
        if ng!=g: t[i]=abs(ng-g); out[i]-=0  # 다음 장부터 적용
        g=ng
    return out
show('[가]+계좌 −12% 안전선',guard(.5*rb+.5*rq),.5*tb+.5*tq,.5*rb0+.5*rq0)
