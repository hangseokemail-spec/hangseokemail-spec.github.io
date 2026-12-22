"""추세 시험장의 땅: 날마다 종가까지만 보고 만든 판, 변곡점 문 14가지."""
import os,sys
import numpy as np
from numba import njit,prange
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(HERE,'..','research'))
from feat import roll_mean,roll_ext
DOOR=['무작위','55일 신고가','252일 신고가','200일선 되찾기','하락 뒤 첫 60일 신고가','오름세 네 조건 갖춘 첫날','50일선이 200일선 위로','10주 넘게 쉰 뒤 신고가','좁아진 뒤 돌파','종목이 지수보다 먼저 신고가','30주선 돌파와 거래량','오름세 눌림 뒤 다시 오름','낮은 저점이 높아지고 앞 고점 넘음','거래량 터진 큰 상승일','60일 돌파 뒤 첫 눌림','30주선이 돌아선 뒤 40일 신고가','저점과 고점이 함께 높아짐','역사상 최고가']
@njit(parallel=True,cache=True)
def feats(O,H,L,C,V,ew):
    N,T=C.shape;P=np.full((10,N,T),np.nan,np.float32);E=np.zeros((18,N,T),np.bool_)
    for s in prange(N):
        ix=np.where(np.isfinite(C[s]))[0];n=len(ix)
        if n<254:continue
        o=O[s][ix].astype(np.float64);h=H[s][ix].astype(np.float64);l=L[s][ix].astype(np.float64);c=C[s][ix].astype(np.float64);v=V[s][ix].astype(np.float64);w=ew[ix]
        m50,m100,m150,m200=roll_mean(c,50),roll_mean(c,100),roll_mean(c,150),roll_mean(c,200);hh=roll_ext(c,252,True);h55=roll_ext(c,55,True);h60=roll_ext(c,60,True);h20=roll_ext(c,20,True);h10=roll_ext(c,10,True)
        l20=roll_ext(c,20,False);l50=roll_ext(c,50,False);v50=roll_mean(v,50);rl=c/w;rh=roll_ext(rl,252,True)
        a=np.zeros(n);a[0]=h[0]-l[0]
        for i in range(1,n):a[i]=a[i-1]+(max(h[i],c[i-1])-min(l[i],c[i-1])-a[i-1])/20
        h5=roll_ext(h,5,True);h40=roll_ext(c,40,True);hl=roll_ext(l,20,False);hx=roll_ext(h,20,True);lc=np.log(c);l6=-999;bk=0.;bt=-999;bm=0.;ath=0.;tb=-999
        np.random.seed(s+7);below=0;l60=0;lastdeep=-999;st0=False;g0=False;lh=0
        ph1=np.nan;pl1=np.nan;pl2=np.nan;hi=c[0];lo=c[0];hiI=0;loI=0;up=True;armed=False  # 흔들림 3ATR 꺾은선
        for i in range(1,n):
            if up:
                if c[i]>hi:hi=c[i]
                elif c[i]<hi-3*a[i]:up=False;ph1=hi;lo=c[i]
            else:
                if c[i]<lo:lo=c[i]
                elif c[i]>lo+3*a[i]:up=True;pl2=pl1;pl1=lo;hi=c[i];armed=pl1>pl2
            if i<253:continue
            j=ix[i]
            wasb=below
            below=below+1 if c[i]<m200[i] else max(0,below-3)
            nh252=c[i]>=hh[i]
            E[0,s,j]=np.random.random()<.02
            E[1,s,j]=c[i]>=h55[i];E[2,s,j]=nh252
            if c[i]>1.01*m200[i] and wasb>=60:E[3,s,j]=True;below=0
            nh=c[i]>=h60[i];E[4,s,j]=nh and i-l60>60 and l50[i]<.8*hh[i]
            if nh:l60=i
            st=c[i]>m200[i] and m200[i]>m200[i-20] and c[i-21]>c[i-252] and c[i]>=.85*hh[i];E[5,s,j]=st and not st0;st0=st
            g=m50[i]>m200[i];E[6,s,j]=g and not g0 and c[i]>m50[i];g0=g
            E[7,s,j]=nh252 and i-lh>50
            # 좁아짐: 최근 10일 폭이 앞 60일 폭의 40% 아래였고 오늘 20일 고점 돌파, 200일선 위, 1년 고점 25% 안
            r10=(h10[i-1]-roll_min(c,i-10,i))/c[i];r60=(h60[i-1]-roll_min(c,i-60,i))/c[i]
            E[8,s,j]=c[i]>=h20[i] and r10<.4*r60 and c[i]>m200[i] and c[i]>.75*hh[i] and c[i]>m50[i]
            E[9,s,j]=rl[i]>=rh[i] and c[i]<hh[i] and c[i]>.85*hh[i] and c[i]>m50[i]
            E[10,s,j]=c[i]>m150[i] and c[i-1]<=m150[i-1] and m150[i]>=.995*m150[i-20] and v[i]>1.5*v50[i]
            if c[i]<h20[i]-3*a[i] or c[i]<m50[i]:lastdeep=i
            E[11,s,j]=st and c[i]>=h10[i] and i-lastdeep<=10 and c[i]>c[i-1]
            if armed and c[i]>ph1:E[12,s,j]=True;armed=False
            E[13,s,j]=c[i]-c[i-1]>2.5*a[i-1] and v[i]>2*v50[i] and c[i]>m50[i] and (c[i]-l[i])>.6*(h[i]-l[i])
            if nh252:lh=i
            # 60일 돌파 뒤 첫 눌림(아스트라 1)
            if c[i]>h60[i-1]:
                if i-l6>60:bt=i;bk=h60[i-1];bm=c[i]
                l6=i
            if i-bt<=20 and bt>0:
                bm=max(bm,c[i])
                if c[i]<bk-a[i] or bm-c[i]>4*a[i]:bt=-999
                elif bm-c[i]>=1.5*a[i]:tb=i
                elif tb>bt and c[i]>h5[i-1]:E[14,s,j]=True;bt=-999
            E[15,s,j]=m150[i-20]<m150[i-40] and m150[i]>m150[i-5] and c[i]>m150[i] and c[i]>h40[i-1]
            E[16,s,j]=hl[i]>hl[i-20]+a[i] and hx[i]>hx[i-20] and m50[i]>m50[i-10] and c[i]>h10[i-1]
            if i==253:ath=c[:i].max()
            E[17,s,j]=c[i]>=ath;ath=max(ath,c[i])
            # 클레노 점수: 90일 로그 기울기 x 맞음새
            sx=44.5;b1=0.;my=0.;vy=0.
            for q in range(90):my+=lc[i-89+q]
            my/=90
            for q in range(90):b1+=(q-sx)*(lc[i-89+q]-my);vy+=(lc[i-89+q]-my)**2
            be=b1/60742.5;P[9,s,j]=(np.exp(min(252*be,5.))-1)*(be*b1/max(vy,1e-12))
            P[0,s,j]=a[i];P[1,s,j]=m50[i];P[2,s,j]=m100[i];P[3,s,j]=m200[i];P[4,s,j]=hh[i];P[5,s,j]=h20[i];P[6,s,j]=l20[i];P[7,s,j]=l50[i];P[8,s,j]=c[i-21]/c[i-252]-1 if i<253 else c[i]/c[i-126]-1
    return P,E
@njit(cache=True)
def roll_min(c,a,b):
    m=1e18
    for k in range(a,b):
        if c[k]<m:m=c[k]
    return m
def rank(X,U):
    X=np.where(U,X,np.nan);o=np.full(X.shape,np.nan,np.float32)
    for t in range(X.shape[1]):
        i=np.where(np.isfinite(X[:,t]))[0]
        if len(i)>1:o[i,t]=X[i,t].argsort().argsort()/(len(i)-1)
    return o
def uni(C,V,k,dollar=None):
    dv=np.nan_to_num(C*V if dollar is None else dollar).astype('float64');cs=np.cumsum(dv,1);m=np.zeros_like(cs,dtype='float32');m[:,60:]=(cs[:,60:]-cs[:,:-60])/60
    U=np.zeros(m.shape,bool)
    for t in range(60,m.shape[1]):
        x=m[:,t];kk=min(k,len(x)-1);U[:,t]=(x>=max(np.partition(x,-kk)[-kk],1e-9))&np.isfinite(C[:,t])
    return U
def mkt(name):
    """시장 자료 다섯(배당 반영 종가): SPY IEF GLD, 단기금리 IRX(연 %), 지수 GSPC"""
    import pandas as pd
    return pd.read_csv(os.path.join(HERE,'market.csv.gz'),index_col=0)[name].dropna()
def build(O,H,L,C,V,d,out,k=600,dollar=None):
    U=uni(C,V,k,dollar);keep=U.any(1);O,H,L,C,V,U=[x[keep] for x in(O,H,L,C,V,U)]
    r=np.full_like(C,np.nan);r[:,1:]=C[:,1:]/C[:,:-1]-1;m=np.full(r.shape,np.nan,'f4');m[:,1:]=np.where(U[:,:-1],np.clip(r[:,1:],-.5,1),np.nan)
    with np.errstate(all='ignore'):ew=np.nan_to_num(np.nanmean(m,0))
    W=np.cumprod(1+ew);P,E=feats(O,H,L,C,V,W.astype('f8'));E&=U
    P[8]=rank(P[8],U);P[9]=rank(P[9],U);vr=rank(P[0]/C,U);br=np.nanmean(np.where(U&np.isfinite(P[3]),C>P[3],np.nan),0)
    os.makedirs(out,exist_ok=True)
    for n,x in dict(O=O,C=C,P=P,E=E,vr=vr,U=U).items():np.save(f'{out}/{n}.npy',x)
    np.savez(f'{out}/m.npz',d=d,ew=ew,breadth=np.nan_to_num(br),keep=np.where(keep)[0]);print(out,C.shape,'문마다 신호 수',E.sum((1,2)))
if __name__=='__main__':
    z=np.load(os.path.join(os.environ['BT_DATA'],'B.npz'));d=z['dates'].astype(str);a=np.searchsorted(d,'1994-01-01');build(*[z[k][:,a:] for k in 'OHLCV'],d[a:],os.path.join(os.environ['BT_DATA'],'land_B'))
