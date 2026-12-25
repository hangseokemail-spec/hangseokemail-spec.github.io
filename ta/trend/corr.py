"""조정이 쉬어 가는 것인지 끝인지. 오르던 종목이 고점에서 3ATR 내린 날부터 날마다 다시 묻는다.
답: 앞 고점을 종가로 넘는 것이 먼저면 1, 조정 시작 때 정한 바닥(고점 -8ATR)이 먼저면 0."""
import os
import numpy as np
from numba import njit
from sim import Land
import lightgbm as lgb
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression
R=os.environ['BT_DATA'];L=Land(R+'/land_B')
sp=L.gspc;import pandas as pd
g=lambda x:x.reindex(L.d).ffill().values.astype(float)
M=np.c_[g(sp/sp.rolling(200).mean()-1),g(sp/sp.rolling(50).mean()-1),g(sp/sp.shift(20)-1),g(sp/sp.rolling(252).max()-1),g(sp.pct_change().rolling(20).std()*16),L.br,np.r_[np.zeros(20),L.br[20:]-L.br[:-20]]]
z=np.load(R+'/B.npz');a=np.searchsorted(z['dates'].astype(str),'1994-01-01');kp=np.load(R+'/land_B/m.npz')['keep'];V=z['V'][kp][:,a:];H=z['H'][kp][:,a:];Lo=z['L'][kp][:,a:]
F=['남은 거리 위','남은 거리 아래','위 비율','조정 며칠째','고점까지 오른 폭 ATR','50일선 거리','100일선 거리','200일선 거리','200일선 기울기','50일선 기울기','힘 순위','흔들림 순위','하락일 거래량','조정 거래량','되돌림','최근 3일','최근 10일','저점 뒤 며칠','저점 위 ATR','종가 자리','20일 저점 위','앞선 조정 수','이번 조정 최대 하루 하락','ATR 변화',
 '지수 200일선','지수 50일선','지수 20일','지수 1년 고점','지수 흔들림','200일선 위 종목 비율','그 비율 20일 변화','지수 견준 20일','지수 견준 조정 중']
@njit
def panel(C,H,Lo,V,P,vr,U,W,off):
    N,T=C.shape;X=np.zeros((900000,28),np.float32);n=0;ev=0
    for s in range(N):
        t=300;ncor=0
        while t<T-3:
            if not(U[s,t] and np.isfinite(P[4,s,t]) and np.isfinite(P[3,s,t-20])):t+=1;continue
            pk=P[4,s,t];A=P[0,s,t]
            if not(C[s,t]<=pk-3*A and C[s,t-1]>P[4,s,t-1]-3*P[0,s,t-1] and P[3,s,t]>P[3,s,t-20] and pk>1.15*P[3,s,t]):t+=1;continue
            h=t
            while h>t-45 and C[s,h]<pk:h-=1
            if C[s,h]<pk:t+=1;continue
            dn=pk-8*A;j=t;res=-1.
            while j<T and j<t+250:
                if not np.isfinite(C[s,j]):break
                if C[s,j]>pk:res=1.;break
                if C[s,j]<dn:res=0.;break
                j+=1
            if res<0:t=j+1;continue
            ev+=1;ncor+=1;b=max(0,h-120);base=np.nanmin(C[s,b:h+1]);v50=max(np.nanmean(V[s,t-50:t]),1)
            lo=C[s,h];li=h;wd=0.;dv=0.;dc=0;uv=0.;uc=0
            for q in range(h+1,j):
                c=C[s,q]
                if not np.isfinite(c):continue
                if c<=lo:lo=c;li=q
                r=(c/C[s,q-1]-1) if np.isfinite(C[s,q-1]) else 0.
                wd=min(wd,r)
                if r<0:dv+=V[s,q];dc+=1
                else:uv+=V[s,q];uc+=1
                k=q-t
                if q<t or not(k<10 and k%2==0 or k%5==0) or n>=len(X):continue
                X[n]=np.array([ev,q,res,j-q,(pk-c)/A,(c-dn)/A,(c-dn)/(pk-dn),q-h,(pk-base)/A,c/P[1,s,q]-1,c/P[2,s,q]-1,c/P[3,s,q]-1,P[3,s,q]/P[3,s,q-20]-1,P[1,s,q]/P[1,s,q-10]-1,P[8,s,q],vr[s,q],dv/max(dc,1)/v50,(dv/max(dc,1))/(uv/max(uc,1)+1),(pk-c)/(pk-base+1e-9),c/C[s,q-3]-1,c/C[s,q-10]-1,q-li,(c-lo)/A,(c-Lo[s,q])/(H[s,q]-Lo[s,q]+1e-9),(c-P[6,s,q])/A,ncor,wd,P[0,s,q]/A]);n+=1
            t=j+1
    return X[:n]
W=np.cumprod(1+L.ew)
X=panel(L.C,H,Lo,V,L.P,L.vr,L.U,W,0);q=X[:,1].astype(int);y=X[:,2];Z=np.c_[X[:,4:],M[q],X[:,20]-(W[q]/W[np.maximum(q-10,0)]-1),np.zeros(len(X))]
h=q-X[:,7].astype(int);Z[:,-1]=(-(X[:,4]))*0+(W[q]/W[h]-1);Z=np.nan_to_num(Z);D=L.d[q]
np.savez(R+'/corr.npz',X=X,Z=Z,D=D)
first=np.r_[True,X[1:,0]!=X[:-1,0]];print('조정',int(first.sum()),'줄',len(X),'새 고점',round(y[first].mean(),3),'거리만의 답',round(Z[first,2].mean(),3))
for yr in range(1996,2027,3):
    m=first&(D>=str(yr))&(D<str(yr+3));print(yr,m.sum(),round(y[m].mean(),3),round(Z[m,2].mean(),3),end=' | ')
print();print(Z.shape,len(F))
tr=D<'2021-06-01'; te=D>='2022-01-01'
w=1/np.bincount(X[:,0].astype(int))[X[:,0].astype(int)]
p0=Z[:,2]
def rep(n,p,m):
    a=roc_auc_score(y[m],p[m]);k=[(X[:,3]*0+(X[:,1]*0))]
    print(f'{n:22} 가림 {a:.3f}',end=' ')
    for lo,hi in((0,.2),(.2,.4),(.4,.6),(.6,.8),(.8,1.01)):
        z=m&(p>=lo)&(p<hi);print(f'{lo:.1f}:{y[z].mean() if z.any() else 0:.2f}({z.sum()})',end=' ')
    print()
rep('거리만',p0,te)
ms=np.array(['지수' in f or '비율 20' in f or '종목 비율' in f for f in F])
for n,c in(('종목만',~ms),('지수만+거리',ms|np.isin(np.arange(len(F)),[0,1,2])),('모두',np.ones(len(F),bool))):
    m=lgb.LGBMClassifier(n_estimators=250,learning_rate=.03,num_leaves=15,min_child_samples=800,subsample=.7,subsample_freq=1,colsample_bytree=.5,reg_lambda=20,verbose=-1,n_jobs=1).fit(Z[tr][:,c],y[tr],sample_weight=w[tr])
    p=m.predict_proba(Z[:,c])[:,1];rep('나무 '+n,p,te)
    # 거리와 상관없는 몫: 같은 거리 칸 안에서의 가림
    b=np.digitize(p0,np.linspace(0,1,21));u=[(roc_auc_score(y[te&(b==i)],p[te&(b==i)]),(te&(b==i)).sum()) for i in np.unique(b) if (te&(b==i)).sum()>300 and 0<y[te&(b==i)].mean()<1]
    print('   같은 거리 안에서 가림',round(sum(a*b_ for a,b_ in u)/sum(b_ for _,b_ in u),3))
    if c.all():
        o=np.argsort(-m.booster_.feature_importance('gain'))[:14];print([F[i] for i in o]);np.save(R+'/corr_p.npy',p)
