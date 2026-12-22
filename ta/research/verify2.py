"""기술적 앱 규칙 검증기 (규칙 고정판 ta-2). verify.py(ta-1)에서 눌림 조건만 뺐다. 상태 0 = 추세(눌림일), 1 = 추세(그 밖) — 둘 다 매수.
   고친 것: 매매 진입 0 또는 1, 비교 대상에서 계산 안 한 칸 제외, 추세 대 관망·즉시 매수 대 눌림 대기 비교 추가.
  pip install numpy pandas numba
  python verify2.py prep  A <boris 폴더>            # git clone --depth 1 https://github.com/masaok/kaggle-boris-huge-stock-market-dataset
  python verify2.py prep  B <us_stocks 폴더>        # git clone --depth 1 --filter=blob:none --no-checkout https://github.com/eshaanmattoo/us_stocks ; git sparse-checkout set --no-cone "*.csv" ; git checkout
  python verify2.py test  A 2010-01-01 2017-05-01   # 확인 구간
  python verify2.py test  B 2018-01-01 2026-12-12   # 봉인 구간 (규칙 확정 뒤 한 번만)
결과: result_<자료>_<시작해>.json
"""
import numpy as np,pandas as pd,glob,os,sys,json,time
from concurrent.futures import ProcessPoolExecutor
from numba import njit,prange
from feat import *

def rd(a):
    f,t=a
    try:
        d=pd.read_csv(f,usecols=['Date','Open','High','Low','Close','Volume'])
        d=d[(d.Close>0)&(d.Open>0)&(d.High>0)&(d.Low>0)].drop_duplicates('Date').set_index('Date').astype('float32')
        d=d[d.index>='1990-01-01']
        return (t,d) if len(d)>300 else None
    except Exception: return None
def prep(name,root):
    if name=='A': fs=[(f,os.path.basename(f)[:-7].upper()) for f in sorted(glob.glob(os.path.join(root,'Stocks','*.txt'))) if os.path.getsize(f)>0]
    else: fs=[(f,os.path.basename(f)[:-4]) for x in ('nasdaq','nyse') for f in sorted(glob.glob(os.path.join(root,x,'*','*.csv')))]
    with ProcessPoolExecutor(4) as p: r=[x for x in p.map(rd,fs,chunksize=50) if x]
    cnt=pd.concat([pd.Series(1,index=d.index) for _,d in r]).groupby(level=0).sum();idx=sorted(cnt[cnt>50].index);pos={k:i for i,k in enumerate(idx)}
    A={c:np.full((len(r),len(idx)),np.nan,'float32') for c in 'OHLCV'}
    for i,(t,d) in enumerate(r):
        d=d[d.index.isin(pos)];p=[pos[k] for k in d.index]
        for c,n in zip('OHLCV',['Open','High','Low','Close','Volume']):A[c][i,p]=d[n].values
    np.savez(f'{name}.npz',dates=np.array(idx),tick=np.array([t for t,_ in r]),**A);print(name,A['C'].shape,idx[0],idx[-1])
def load(n):
    p=f'{n}.npz' if os.path.exists(f'{n}.npz') else f'../cache/{n}.npz'
    z=np.load(p);return z['dates'],z['tick'],[z[k] for k in 'OHLCV']
def univ(C,V,k=1500):
    dv=np.nan_to_num(C*V).astype('float32');cs=np.cumsum(dv,1,dtype='float64');m=np.zeros_like(cs,dtype='float32');m[:,60:]=(cs[:,60:]-cs[:,:-60])/60
    U=np.zeros(m.shape,bool)
    for t in range(60,m.shape[1]):
        x=m[:,t];kk=min(k,len(x)-1);th=max(np.partition(x,-kk)[-kk],1e6);U[:,t]=(x>=th)&np.isfinite(C[:,t])
    return U
# ───────── 고정 규칙 ta-1 ─────────
@njit(cache=True)
def state(c):
    """0 매수(추세+눌림) 1 대기(추세) 2 관망(200일선 위, 추세 미완성) 3 매도/회피(<0.97*200일선) 4 경계(0.97~1.0)"""
    n=len(c);s200=roll_mean(c,200);hi=roll_ext(c,252,True);r2=rsi(c,2);st=np.full(n,-1,np.int8)
    for i in range(253,n):
        up=c[i]>s200[i] and s200[i]>s200[i-20] and c[i-21]>c[i-252] and c[i]>=.85*hi[i]
        st[i]=(0 if r2[i]<10 else 1) if up else (2 if c[i]>s200[i] else (3 if c[i]<.97*s200[i] else 4))
    return st
@njit(cache=True)
def classic(o,h,l,c,v):
    """흔히 쓰는 매수 신호: 골든크로스, MACD, RSI30 탈출, 볼린저 하단, 20일 돌파, 52주 신고가, 신고가+거래량, 200일선 상향"""
    n=len(c);E=np.zeros((8,n),np.bool_);s200=roll_mean(c,200);s50=roll_mean(c,50);s20=roll_mean(c,20);hi=roll_ext(c,252,True);h20=roll_ext(c,20,True);r14=rsi(c,14);v50=roll_mean(v,50)
    m=ema(c,12)-ema(c,26);sg=ema(m,9);s=roll_mean(c*c,20)-s20*s20
    for i in range(253,n):
        E[0,i]=s50[i]>s200[i] and s50[i-1]<=s200[i-1];E[1,i]=m[i]>sg[i] and m[i-1]<=sg[i-1];E[2,i]=r14[i]>30 and r14[i-1]<=30
        E[3,i]=c[i]<s20[i]-2*np.sqrt(max(s[i],0));E[4,i]=c[i]>=h20[i];E[5,i]=c[i]>=hi[i];E[6,i]=c[i]>=hi[i] and v[i]>1.5*v50[i];E[7,i]=c[i]>s200[i] and c[i-1]<=s200[i-1]
    return E
@njit(parallel=True,cache=True)
def core(O,Hi,L,C,V,U,t0,t1,cost):
    N=C.shape[0];T=t1-t0
    R=np.full((5,N,T),np.nan,np.float32);W=np.full((N,T),np.nan,np.float32);S=np.full((N,T),-1,np.int8);DW=np.full((N,T),-1,np.int16);K=np.zeros((8,N,T),np.bool_)
    P=np.zeros((2,N,T),np.float32);I=np.zeros((N,T),np.bool_);Q=np.zeros((N,T),np.bool_);M=np.full((N,2,4),np.nan);TR=np.full((N,60,3),np.nan);VO=np.full((N,T),np.nan,np.float32)
    HZ=(5,10,20,60,120)
    for s in prange(N):
        if not U[s,t0:t1].any():continue
        ix=np.where(np.isfinite(C[s]))[0]
        if len(ix)<320:continue
        o=O[s][ix].astype(np.float64);h=Hi[s][ix].astype(np.float64);l=L[s][ix].astype(np.float64);c=C[s][ix].astype(np.float64);v=V[s][ix].astype(np.float64);n=len(ix)
        st=state(c);E=classic(o,h,l,c,v);rr=np.zeros(n);rr[1:]=np.log(c[1:]/c[:-1]);mr=roll_mean(rr,60);sd=np.sqrt(np.maximum(roll_mean(rr*rr,60)-mr*mr,1e-10))
        for i in range(253,n-1):
            t=ix[i]
            if t<t0 or t>=t1 or not U[s,t]:continue
            S[s,t-t0]=st[i];VO[s,t-t0]=sd[i];K[:,s,t-t0]=E[:,i]
            for j in range(5):
                e=i+1+HZ[j]
                if e<n:R[j,s,t-t0]=min(o[e]/o[i+1]-1,5.)
                elif ix[n-1]<C.shape[1]-5:R[j,s,t-t0]=min(c[n-1]/o[i+1]-1,5.)   # 상장폐지: 마지막 가격
            if i+61<=n or ix[n-1]<C.shape[1]-5:
                m=o[i+1]
                for k in range(i+1,min(i+61,n)):m=min(m,c[k])
                W[s,t-t0]=m/o[i+1]-1
            if st[i]==2 and i+61<=n:
                DW[s,t-t0]=999
                for k in range(i+1,i+61):
                    if st[k]<=1 and st[k]>=0:DW[s,t-t0]=k-i;break
                    if st[k]==3:DW[s,t-t0]=1000;break
        # 매수(0)에 들어가 200일선 -3% 종가 이탈에 나오는 매매, 그리고 단순 보유
        q0=max(np.searchsorted(ix,t0),253);q1=np.searchsorted(ix,t1)
        if q1-q0<20:continue
        on=False;eq=np.ones(2);pk=np.ones(2);dd=np.zeros(2);a=np.zeros(2);b=np.zeros(2);cnt=0;inn=0;nt=0;ent=0.;ei=0
        for i in range(q0,min(q1,n-2)):
            was=on
            if on and st[i]==3:
                on=False
                if nt<60:TR[s,nt,0]=o[i+1]*(1-cost)/(ent*(1+cost))-1;TR[s,nt,1]=i-ei;TR[s,nt,2]=ei;nt+=1
            elif not on and (st[i]==0 or st[i]==1):on=True;ent=o[i+1];ei=i
            r=min(o[i+2]/o[i+1]-1,3.);x=(r if on else 0.)-(cost if on!=was else 0.)
            if U[s,ix[i]]:P[0,s,ix[i]-t0]=x;P[1,s,ix[i]-t0]=r;Q[s,ix[i]-t0]=True;I[s,ix[i]-t0]=on or on!=was
            cnt+=1;inn+=on
            for z in range(2):
                y=x if z==0 else r
                eq[z]*=1+y;pk[z]=max(pk[z],eq[z]);dd[z]=min(dd[z],eq[z]/pk[z]-1);a[z]+=y;b[z]+=y*y
        if on and nt<60:TR[s,nt,0]=c[min(q1,n)-1]*(1-cost)/(ent*(1+cost))-1;TR[s,nt,1]=min(q1,n)-1-ei;TR[s,nt,2]=ei
        if cnt>=756:
            for z in range(2):
                M[s,z,0]=eq[z]**(252/cnt)-1;M[s,z,1]=dd[z];M[s,z,2]=a[z]/cnt/np.sqrt(max(b[z]/cnt-(a[z]/cnt)**2,1e-12))*252**.5;M[s,z,3]=inn/cnt
    return R,W,S,DW,K,P,I,M,TR,VO,Q
def clus(ex,g):
    u,i=np.unique(g,return_inverse=True);se=np.sqrt((np.bincount(i,ex-ex.mean())**2).sum())/len(ex);return float(ex.mean()/se) if se>0 else 0.
def nw(x,L=21):
    x=x-x.mean();s=x@x
    for k in range(1,L+1):s+=2*(1-k/(L+1))*(x[k:]@x[:-k])
    return np.sqrt(s)/len(x)
RISK=None  # 고정 위험식: P(60거래일 안 종가 기준 -x% 이상 하락) = 1/(1+exp(-(a+b*ln(vol60)+c*(200일선 아래)))) — 설계 구간에서만 맞춤
def fit(X,y):
    w=np.zeros(X.shape[1])
    for _ in range(25):
        p=1/(1+np.exp(-X@w));w+=np.linalg.solve((X*(p*(1-p))[:,None]).T@X+1e-6*np.eye(len(w)),X.T@(y-p))
    return w
def auc(p,y):
    r=np.empty(len(p));r[np.argsort(p,kind='stable')]=np.arange(1,len(p)+1);n=y.sum();return float((r[y].sum()-n*(n+1)/2)/(n*(len(y)-n)))
def risk(W,VO,S,out):
    m=np.isfinite(W)&np.isfinite(VO)&(S>=0);w=W[m];X=np.c_[np.ones(m.sum()),np.log(VO[m]),((S[m]==3)|(S[m]==4)).astype(float)];o={}
    for th in (10,20):
        y=w<-th/100;f=os.path.join(os.path.dirname(os.path.abspath(__file__)),'risk.json');K=json.load(open(f)) if os.path.exists(f) else {}
        if str(th) not in K:K[str(th)]=[float(v) for v in fit(X,y.astype(float))];None
        p=1/(1+np.exp(-X@np.array(K[str(th)])));e=np.quantile(p,np.linspace(0,1,11));b=np.clip(np.searchsorted(e,p,'right')-1,0,9)
        o[str(th)]=dict(coef=K[str(th)],auc=auc(p,y),auc_state=auc((S[m]==3).astype(float)*2+(S[m]==4)+(S[m]==2)*.5+np.random.default_rng(0).random(len(y))*1e-3,y),deciles=[[float(p[b==k].mean()),float(y[b==k].mean())] for k in range(10)])
    out['risk']=o
def test(name,a,b,cost=.001):
    t=time.time();d,tk,(O,H,L,C,V)=load(name);U=univ(C,V);t0,t1=np.searchsorted(d,a),np.searchsorted(d,b)
    R,W,S,DW,K,P,I,M,TR,VO,Q=core(O,H,L,C,V,U,t0,t1,cost);dd=d[t0:t1];q=np.array([x[:4]+str((int(x[5:7])-1)//3) for x in dd]);yr=np.array([x[:4] for x in dd])
    out=dict(version='ta-2',cost_roundtrip=2*cost,data=name,start=str(a),end=str(dd[-1]),stocks=int((S>=0).any(1).sum()),stock_days=int((S>=0).sum()),states={},classic={})
    SN=['dip','nodip','wait','avoid','edge'];HZ=(5,10,20,60,120)
    def stat(m):
        o=dict(n=int(m.sum()))
        for j,hz in enumerate(HZ):
            r=np.where(S>=0,R[j],np.nan);bs=np.nanmean(r,0) if j not in stat.b else stat.b[j];stat.b[j]=bs
            i,k=np.where(m&np.isfinite(r))
            if len(i)<30:continue
            x=r[i,k];ex=x-bs[k];o[hz]=dict(mean=float(x.mean()),median=float(np.median(x)),win=float((x>0).mean()),excess=float(ex.mean()),t=clus(ex,q[k]),beat=float((ex>0).mean()))
        w=W[m&np.isfinite(W)];o['dd10']=float((w<-.1).mean());o['dd20']=float((w<-.2).mean());return o
    stat.b={}
    out['all']=stat(S>=0)
    for k,nm in enumerate(SN):out['states'][nm]=stat(S==k)|dict(share=float((S==k).sum()/(S>=0).sum()))
    out['states']['buy']=stat((S==0)|(S==1))|dict(share=float(((S==0)|(S==1)).sum()/(S>=0).sum()));out['no_trend']=stat(S>=2)
    TR_=(S==0)|(S==1)
    for nm,X,Y in (('buy_vs_wait',TR_,S==2),('buy_vs_rest',TR_,S>=2),('dip_vs_nodip',S==0,S==1)):   # 같은 날짜 안에서 두 무리의 평균 차이, 날짜마다 한 표
        out[nm]={}
        for j,hz in enumerate(HZ):
            x_=np.where(X,R[j],np.nan);y_=np.where(Y,R[j],np.nan);g=(np.isfinite(x_).sum(0)>=10)&(np.isfinite(y_).sum(0)>=10)
            z=np.nanmean(x_[:,g],0)-np.nanmean(y_[:,g],0);out[nm][hz]=dict(diff=float(z.mean()),t=clus(z,q[g]),days=int(g.sum()))
    g=[(TR_[:,k]&np.isfinite(W[:,k]),(S[:,k]==2)&np.isfinite(W[:,k]),(S[:,k]>=2)&np.isfinite(W[:,k])) for k in range(W.shape[1])]
    for nm,c_ in (('dd20_buy_vs_wait',1),('dd20_buy_vs_rest',2)):
        k_=[k for k,x in enumerate(g) if x[0].sum()>=10 and x[c_].sum()>=10];z=np.array([(W[g[k][0],k]<-.2).mean()-(W[g[k][c_],k]<-.2).mean() for k in k_]);out[nm]=dict(diff=float(z.mean()),t=clus(z,q[k_]),days=len(k_))
    for k,nm in enumerate(['golden','macd','rsi30','boll','brk20','high52','high52vol','x200']):out['classic'][nm]=stat(K[k])
    r=np.where(S>=0,R[3],np.nan);bs=np.nanmean(r,0);out['by_year']={y:dict(n=int((TR_&(yr==y)).sum()),win=float(np.nanmean(r[:,yr==y][TR_[:,yr==y]]>0)),base=float(np.nanmean(np.where(np.isfinite(r[:,yr==y]),r[:,yr==y]>0,np.nan))),excess=float(np.nanmean((r-bs)[:,yr==y][TR_[:,yr==y]]))) for y in sorted(set(yr)) if np.isfinite(r[:,yr==y][TR_[:,yr==y]]).sum()>30}
    risk(W,VO,S,out)
    x=DW[DW>=0];out['wait_arrival']={str(k):float((x<=k).mean()) for k in (5,10,20,40,60)}|dict(broke_first=float((x==1000).mean()),median=float(np.median(x[x<999])))
    n=I.sum(0);ok=n>=5;st=(P[0]*I).sum(0)[ok]/n[ok];bh=np.array([P[1][Q[:,j],j].mean() for j in np.where(ok)[0]])
    f=lambda z:dict(ret=float(z.mean()*252),vol=float(z.std()*252**.5),sharpe=float(z.mean()/z.std()*252**.5),mdd=float((np.cumprod(1+z)/np.maximum.accumulate(np.cumprod(1+z))-1).min()))
    be=np.cov(st,bh)[0,1]/bh.var();al=st-be*bh;out['portfolio']=dict(rule=f(st),equal_weight=f(bh),beta=float(be),alpha=float(al.mean()*252),alpha_t=float(al.mean()/nw(al)))
    g=np.isfinite(M[:,0,0]);out['per_stock']=dict(n=int(g.sum()),rule=[float(v) for v in np.median(M[g,0],0)],hold=[float(v) for v in np.median(M[g,1],0)],cols=['cagr','mdd','sharpe','invested'],better_sharpe=float((M[g,0,2]>M[g,1,2]).mean()),better_mdd=float((M[g,0,1]>M[g,1,1]).mean()),better_cagr=float((M[g,0,0]>M[g,1,0]).mean()))
    x=TR[...,0];m=np.isfinite(x);x=x[m];w=x>0;out['trades']=dict(n=int(len(x)),win=float(w.mean()),mean=float(x.mean()),median=float(np.median(x)),avg_win=float(x[w].mean()),avg_loss=float(x[~w].mean()),hold_days=float(TR[...,1][m].mean()),mean_cost50bp=float((x-.003).mean()))
    out['sec']=round(time.time()-t);json.dump(out,open(f'result2_{name}_{str(a)[:4]}.json','w'),indent=1);return out
if __name__=='__main__':
    if sys.argv[1]=='prep':prep(sys.argv[2],sys.argv[3])
    else:print(json.dumps(test(*sys.argv[2:5]),indent=1))
