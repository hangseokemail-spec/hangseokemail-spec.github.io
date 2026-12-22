"""계좌 하나를 하루씩 굴린다. t일 종가로 정하고 t+1일 시가에 사고판다. 빌리지 않는다."""
import numpy as np
from numba import njit
from land import mkt
# 유전자: 이름, 가질 수 있는 값
GENE=dict(door=list(range(1,18)),door2=[-1,-1]+list(range(1,18)),rs=[0,.5,.7,.8,.9],cl=[0,0,.7],vol=[1,.8,.5],slots=[12,20,30],f0=[1,.5,.33],add=[0,1,2,3,4],addk=[1,2,3,5],
 stop=[2,3,4,6,8,99],exit=list(range(11)),part=list(range(6)),pfrac=[.33,.5],rebuy=[0,1],tstop=[0,40,80],sw=list(range(8)),hold=[0,1,2],pon=[0,1],poff=[0,1,2,3,4],key=[0,1,2,3])
NAMES=list(GENE);COST=.001
class Land:
    def __init__(s,p,half=None,index=None):
        """index: 다른 나라에서는 그 나라 지수(날짜 색인의 종가). 미국은 비워 둔다."""
        L=lambda n:np.load(f'{p}/{n}.npy',mmap_mode='r');s.O,s.C,s.P,s.E,s.vr,s.U=[np.ascontiguousarray(L(n)) for n in('O','C','P','E','vr','U')]
        z=np.load(f'{p}/m.npz');s.d=z['d'].astype(str);s.ew=z['ew'];s.br=z['breadth'];N=len(s.C)
        s.ok=np.ones(N,bool) if half is None else (np.arange(N)*2654435761%2**32//2**16%2==half)
        T=len(s.d);s.park=np.zeros((5,T))   # 현금(단기금리) 지수 IEF GLD, 반등 국면에만 지수
        g=lambda n:mkt(n).reindex(s.d).ffill()
        irx=mkt('IRX').reindex(s.d).ffill().fillna(4).values;s.park[0]=irx/100/252
        for i,n in((1,'SPY'),(2,'IEF'),(3,'GLD')):
            r=g(n).pct_change(fill_method=None).values;s.park[i]=np.where(np.isfinite(r),r,s.park[0])
        if index is not None:s.park[1]=index.reindex(s.d).ffill().pct_change(fill_method=None).fillna(0).values;s.park[2:4]=s.park[0]
        q=mkt('GSPC') if index is None else index;m200=q.rolling(200).mean();m10=q.rolling(50).mean();mo=q/q.shift(252)-1;m1=q/q.shift(21)-1
        S=np.ones((8,T),bool);f=lambda x:x.reindex(s.d).ffill().fillna(False).astype(bool).values
        S[1]=f(q>m200);S[2]=s.br>.5;S[3]=f((mo>0)|((mo<=0)&(m1>.03)))   # 느린 추세가 꺼져도 빠른 추세가 켜지면
        b=(q/m200-1).reindex(s.d).ffill().fillna(0).values;x=True
        for t in range(T):
            x=False if b[t]<-.03 else True if b[t]>.01 else x;S[4,t]=x
        S[5]=f(q>m200)&(s.br>.4);
        # 네 국면: 12개월과 1개월의 부호, 5거래일 이어져야 바꿈. 6 = 하락만 끔, 7 = 상승·조정만 켬(반등은 끔)
        A=(mo>0).reindex(s.d).ffill().fillna(True).astype(bool).values;B=(m1>0).reindex(s.d).ffill().fillna(True).astype(bool).values;raw=np.where(A,np.where(B,0,1),np.where(B,3,2));st=np.zeros(T,int);cur=0;run=0
        for t in range(1,T):
            run=run+1 if raw[t]==raw[t-1] else 1
            if run>=5:cur=raw[t]
            st[t]=cur
        s.state=st;s.park[4]=np.where(np.r_[0,0,st[:-2]]==3,s.park[1],s.park[0]);S[6]=st!=2;S[7]=st<2;s.S=S;s.spy=s.park[1];s.gspc=q
    def go(s,g,fake=-1,a=0,b=None,trades=False):
        return sim(s.O,s.C,s.P,s.E,s.vr,s.U,s.ok,s.S,s.park,np.array([g[n] for n in NAMES],float),fake,a,b or len(s.d),COST)
@njit(cache=True)
def quit_(x,c,P,s,t,top):
    if x==0:return c<.97*P[3,s,t]
    if x==1:return c<P[3,s,t] and P[3,s,t]<P[3,s,t-20]
    if x==2:return c<P[2,s,t]
    if x==3:return c<P[1,s,t]
    if x==4:return c<.75*top
    if x==5:return c<.8*top
    if x==6:return c<.7*top
    if x==7:return c<top-5*P[0,s,t]
    if x==8:return c<top-8*P[0,s,t]
    if x==10:return c<top-10*P[0,s,t]
    return c<=P[7,s,t]
@njit(cache=True)
def sim(O,C,P,E,vr,U,ok,S,park,g,fake,a,b,cost):
    N=len(C);d1,d2,rs,cl,vm,slots,f0,add,addk,stop,ex,part,pf,reb,tst,sw,hold,pon,poff,key=g;d1=int(d1);d2=int(d2);sw=int(sw);slots=int(slots);ex=int(ex)
    M=slots;sid=np.full(M,-1);sh=np.zeros(M);full=np.zeros(M);px=np.zeros(M);a0=np.zeros(M);top=np.zeros(M);last=np.zeros(M);unit=np.zeros(M);age=np.zeros(M);inv=np.zeros(M);back=np.zeros(M);pt=np.zeros(M,np.bool_);lp=np.zeros(M);ent=np.zeros(M);ln=np.zeros(M)
    order=np.zeros(M)  # 내일 시가에 바꿀 몫: <0 이면 판 비율, >0 이면 살 비중
    pk2=0;new=np.zeros(64,np.int64);nn=0;cash=1.;eq=np.ones(b-a);expo=np.zeros(b-a);TR=np.zeros((20000,7));nt=0;held=np.zeros(N,np.bool_);pk=0
    if fake>=0:np.random.seed(fake)
    E0=1.
    for t in range(a+260,b):
        # 1) 시가 체결: 팔기 먼저
        for k in range(M):
            s=sid[k]
            if s<0:continue
            o=O[s,t]
            if not np.isfinite(o):
                continue
            if order[k]<0:
                q=sh[k]*min(1,-order[k]);cash+=q*o*(1-cost);back[k]+=q*o*(1-cost);sh[k]-=q
                if sh[k]*o<1e-6*E0:
                    if nt<20000:TR[nt]=np.array([ent[k],t,s,back[k]/inv[k]-1,inv[k],(back[k]-inv[k])/(inv[k]*3*a0[k]/px[k]),top[k]/px[k]-1]);nt+=1
                    held[s]=False;sid[k]=-1
                order[k]=0
        if S[sw,t-1] or hold==0:
            for k in range(M):
                if sid[k]>=0 and order[k]>0:
                    o=O[sid[k],t]
                    if np.isfinite(o):
                        w=min(order[k]*E0,cash*.999)
                        if w>.002*E0:
                            sh[k]+=w/o/(1+cost);cash-=w;inv[k]+=w
                            if pt[k] and order[k]>=0:pt[k]=False
                            last[k]=o
                    order[k]=0
        for z in range(nn):
            s=new[z];o=O[s,t]
            if not np.isfinite(o):continue
            for k in range(M):
                if sid[k]<0:
                    ap=P[0,s,t-1]/C[s,t-1];w=1./slots*min(1.6,max(.4,.025/ap));u=w*f0*E0;u=min(u,cash*.999)
                    if u<.004*E0:break
                    sid[k]=s;held[s]=True;sh[k]=u/o/(1+cost);cash-=u;inv[k]=u;back[k]=0;px[k]=o;a0[k]=P[0,s,t-1];top[k]=o;last[k]=o;unit[k]=w*f0;full[k]=w;age[k]=0;pt[k]=False;ent[k]=t;order[k]=0;lp[k]=o;ln[k]=0
                    break
        nn=0
        # 2) 종가로 값 매기기. 남은 돈은 정한 곳에 둔다
        cash*=1+park[pk,t]
        v=0.
        for k in range(M):
            if sid[k]>=0:
                c=C[sid[k],t]
                if np.isfinite(c):lp[k]=c;age[k]+=1
                v+=sh[k]*lp[k]
        E0=cash+v;eq[t-a]=E0;expo[t-a]=v/E0
        on=S[sw,t];npk=(1 if pon==1 else 0) if on else int(poff)
        if pk2!=pk:cash*=1-cost
        pk=pk2;pk2=npk   # 정한 다음 날 종가에 옮긴다
        # 3) 판단
        free=0
        for k in range(M):
            s=sid[k]
            if s<0:free+=1;continue
            c=C[s,t]
            if not np.isfinite(c):
                if t>=4 and not np.isfinite(C[s,t-4:t+1]).any():  # 5거래일을 기다려도 값이 없으면 마지막 값에서 비용을 내고 정리
                    cash+=sh[k]*lp[k]*(1-cost);back[k]+=sh[k]*lp[k]*(1-cost)
                    if nt<20000:TR[nt]=np.array([ent[k],t,s,back[k]/inv[k]-1,inv[k],(back[k]-inv[k])/(inv[k]*3*a0[k]/px[k]),top[k]/px[k]-1]);nt+=1
                    held[s]=False;sid[k]=-1
                continue
            nt_=c>top[k];top[k]=max(top[k],c);A=P[0,s,t]
            q=c<px[k]-stop*a0[k]
            if ex in(0,1,2,3):  # 평균선으로 파는 규칙은 산 자리가 선 아래면 첫 손절에 맡긴다
                ml=P[(3,3,2,1)[ex],s,t];q=q or (quit_(ex,c,P,s,t,top[k]) and (top[k]>ml or age[k]>60))
            elif ex==11:                                               # 8과 같되 선이 내려오지 않는다
                q=q or c<ln[k];ln[k]=max(ln[k],top[k]-8*A)
            else:q=q or quit_(ex,c,P,s,t,top[k])
            if tst>0 and age[k]>=tst and age[k]<tst+3 and c<px[k]:q=True
            if hold==2 and not on:q=True
            if q:order[k]=-1;continue
            if hold==1 and not on and not pt[k]:order[k]=-.5;pt[k]=True;continue
            if not pt[k] and age[k]>5 and c>px[k]:
                p=False
                if part==1:p=c<P[1,s,t]
                elif part==2:p=c<top[k]-3*A
                elif part==3:p=c<=P[6,s,t]
                elif part==4:p=c>px[k]+9*a0[k] and top[k]==c     # 3R 이익에서 덜어 내기
                elif part==5:p=c<.88*top[k]
                if p:order[k]=-pf;pt[k]=True;continue
            if pt[k] and reb==1 and part!=4 and nt_ and on:order[k]=pf*full[k]*.9;continue
            if add==4:                                                 # 견줄 상대: 벌었든 잃었든 날짜만 보고 더 싣기
                if age[k]>0 and age[k]%(5*addk)==0 and on and inv[k]/E0<full[k]-.0005:order[k]=min(unit[k],full[k]-inv[k]/E0)
                continue
            if add>0 and unit[k]>0 and not pt[k] and on:
                mx=full[k]*(1.8 if add==3 else 1.)
                go=c>last[k]+addk*a0[k] if add in(1,3) else (nt_ and age[k]>=addk*5)
                have=sh[k]*c/E0
                if go and inv[k]/E0<mx-.0005 and have<2*mx:order[k]=min(unit[k],mx-inv[k]/E0);last[k]=c
        if on and free>0:
            m=min(free,64)
            if fake<0:
                best=np.full(m,-1e9)
                for s in range(N):
                    if not ok[s] or held[s] or not(E[d1,s,t] or (d2>=0 and E[d2,s,t])):continue
                    if not(P[8,s,t]>=rs and P[9,s,t]>=cl and vr[s,t]<=vm):continue
                    r=P[8,s,t] if key==0 else P[9,s,t] if key==3 else -vr[s,t] if key==1 else (s*7919+t*104729)%10007/10007.
                    i=m-1
                    if r<=best[i]:continue
                    while i>0 and best[i-1]<r:
                        best[i]=best[i-1];new[i]=new[i-1];i-=1
                    best[i]=r;new[i]=s
                nn=0
                for i in range(m):
                    if best[i]>-1e8:nn+=1
            else:
                cnt=0
                for s in range(N):
                    if ok[s] and (E[d1,s,t] or (d2>=0 and E[d2,s,t])) and P[8,s,t]>=rs and P[9,s,t]>=cl and vr[s,t]<=vm and not held[s]:cnt+=1
                nn=0;tries=0
                while nn<min(cnt,m) and tries<4000:
                    tries+=1;s=np.random.randint(N)
                    if ok[s] and U[s,t] and not held[s] and vr[s,t]<=vm and np.isfinite(P[3,s,t]):
                        dup=False
                        for i in range(nn):dup=dup or new[i]==s
                        if not dup:new[nn]=s;nn+=1
    return eq,expo,TR[:nt]
def stat(eq,L,a,b):
    x=np.diff(np.log(eq[a:b]));n=len(x);e=eq[a:b]/eq[a];cg=(e[-1])**(252/n)-1;dd=(e/np.maximum.accumulate(e)-1).min()
    r=np.expm1(x);k=L.ew[a+1:b]-0;B=np.c_[np.ones(n),k];c,*_=np.linalg.lstsq(B,r,rcond=None);re=r-B@c
    return dict(cagr=cg,dd=dd,mar=cg/max(-dd,.05),ir=c[0]/max(re.std(),1e-5)*252**.5,alpha=c[0]*252,beta=c[1],sh=(r-L.park[0][a+1:b]).mean()/max(r.std(),1e-9)*252**.5)
def tstat(T):
    if len(T)<5:return {}
    g=T[:,3];w=g>0;return dict(n=len(T),win=w.mean(),up=g[w].mean() if w.any() else 0,dn=g[~w].mean() if (~w).any() else 0,R=T[:,5].mean(),days=(T[:,1]-T[:,0]).mean(),keep=np.median(T[w,3]/np.maximum(T[w,6],.01)) if w.any() else 0)
