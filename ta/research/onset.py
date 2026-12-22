"""추세가 갖춰진 첫날부터 매도선 이탈까지 한 판. 바로 사기 / 눌림(상태 0)까지 기다리기 / 눌림 대기일과 같은 분포로 아무 날 사기 / k일 기다리기.
시장(그날 대상 종목 평균) 대비 로그 초과수익, 안 산 동안은 0. 분기 묶음 t."""
import sys,json
from verify2 import *
@njit(parallel=True)
def ev(O,C,U,t0,t1,mk,seedlag):
    N=C.shape[0];X=np.full((N,60,9),np.nan)
    for s in prange(N):
        if not U[s,t0:t1].any():continue
        ix=np.where(np.isfinite(C[s]))[0];n=len(ix)
        if n<320:continue
        o=O[s][ix].astype(np.float64);c=C[s][ix].astype(np.float64);st=state(c);e=0;i=max(254,np.searchsorted(ix,t0))
        while i<n-3 and ix[i]<t1 and e<60:
            if not(st[i]<=1 and st[i-1]>1 and U[s,ix[i]]):i+=1;continue
            j=i+1
            while j<n-2 and st[j]!=3 and ix[j]<t1:j+=1
            x=j+1;d=-1
            for k in range(i,j):
                if st[k]==0:d=k;break
            f=lambda a:np.log(o[x]/o[a])-(mk[ix[x]]-mk[ix[a]])-.002
            X[s,e,0]=ix[i];X[s,e,1]=f(i+1);X[s,e,2]=f(d+1) if d>=0 else 0.;X[s,e,3]=d-i if d>=0 else -1
            np.random.seed(s*61+e);w=seedlag[np.random.randint(len(seedlag))];r=i+w
            X[s,e,4]=f(r+1) if w>=0 and r<j else 0.
            for q,w in enumerate((5,10,20)):
                r=i+w;X[s,e,5+q]=f(r+1) if r<j and st[r]<=1 else 0.
            X[s,e,8]=j-i;e+=1;i=j+1
    return X
for a,b in(('1995-01-01','2010-01-01'),('2010-01-01','2017-05-01')):
    d,tk,(O,H,L,C,V)=load('A');U=univ(C,V);t0,t1=np.searchsorted(d,a),np.searchsorted(d,b)
    r=np.full_like(O,np.nan);r[:,1:]=np.log(O[:,1:]/O[:,:-1]);r[~U]=np.nan;r=np.clip(r,-.5,.5);mk=np.cumsum(np.nan_to_num(np.nanmean(np.expm1(r),0)));mk=np.cumsum(np.log1p(np.nan_to_num(np.nanmean(np.expm1(r),0))))
    X=ev(O,C,U,t0,t1,mk,np.array([0]));l=X[...,3];X=ev(O,C,U,t0,t1,mk,l[np.isfinite(l)].astype(np.int64))
    m=np.isfinite(X[...,0]);x=X[m];dd=d[x[:,0].astype(int)];q=np.array([y[:4]+str((int(y[5:7])-1)//3) for y in dd]);print(a,'n',len(x),'눌림 옴 %.2f'%(x[:,3]>=0).mean(),'중앙 대기',np.median(x[x[:,3]>=0,3]))
    for nm,k in(('바로',1),('눌림',2),('무작위',4),('5일',5),('10일',6),('20일',7)):
        y=x[:,k];b_=y!=0;print(f'{nm:4} 평균 {y.mean():+.4f} (t {clus(y,q):.1f}) 산 비율 {b_.mean():.2f} 산 것 승률 {(y[b_]>0).mean():.3f}  바로와 차이 {(y-x[:,1]).mean():+.4f} (t {clus(y-x[:,1],q):.1f})  무작위와 차이 {(y-x[:,4]).mean():+.4f} (t {clus(y-x[:,4],q):.1f})')
