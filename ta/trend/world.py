"""확인용 자료를 시험장 땅으로. 여기서는 모양만 확인하고 성적은 재지 않는다.
빼는 규칙(성적을 보기 전에 정함): 값이 0 이하인 줄과 그 앞의 모든 줄, 고가<저가인 줄은 고가·저가를 시가·종가로 바꿈,
하루 종가가 +200% 넘거나 -80% 아래로 튄 날이 있으면 그 날까지 버림(그 뒤만 씀), 거래대금이 없는 종목은 뺌. 처음 500일이 안 되면 뺌."""
import numpy as np,glob,sys
from land import *
def load(k):
    Z=[np.load(f) for f in sorted(glob.glob(f'/mnt/project-files/ta_world_{k}*.npz'))];d=np.unique(np.concatenate([z['dates'] for z in Z]));T=len(d);out=[]
    X=[np.full((sum(len(z['tick']) for z in Z),T),np.nan,'f4') for _ in range(5)];t=[];i=0
    for z in Z:
        j=np.searchsorted(d,z['dates']);n=len(z['tick'])
        for a,c in zip(X,('O','H','L','C','DV')):a[np.ix_(range(i,i+n),j)]=z[c]
        t+=list(z['tick'].astype(str));i+=n
    O,H,L,C,V=X;cut=0;drop=[]
    for s in range(len(C)):
        bad=np.where((C[s]<=0)|(O[s]<=0)|(L[s]<=0)|(H[s]<=0))[0]
        if len(bad):
            for x in X:x[s,:bad[-1]+1]=np.nan
        ix=np.where(np.isfinite(C[s]))[0];r=C[s][ix][1:]/C[s][ix][:-1]-1;b=np.where((r>2)|(r<-.8))[0]
        if len(b):
            for x in X:x[s,:ix[b[-1]+1]]=np.nan
            cut+=1
        m=np.isfinite(C[s]);bO=m&~np.isfinite(O[s]);O[s][bO]=C[s][bO];hi=np.fmax(O[s],C[s]);lo=np.fmin(O[s],C[s]);b2=~(H[s]>=L[s])|(H[s]<hi)|(L[s]>lo);H[s]=np.where(b2,np.fmax(hi,np.where(H[s]>=L[s],H[s],hi)),H[s]);L[s]=np.where(b2,np.fmin(lo,np.where(H[s]>=L[s],L[s],lo)),L[s])
        if m.sum()<500 or np.isfinite(C[s]).sum()<500:drop.append(s)
    ok=np.setdiff1d(np.arange(len(C)),drop);a=np.searchsorted(d,'1994-01-01');print(k,len(C),'튄 날로 앞을 버림',cut,'짧아서 뺌',len(drop),d[a],d[-1])
    return [x[ok][:,a:] for x in X],d[a:],[t[i] for i in ok]
if __name__=='__main__':
    for k in sys.argv[1:]:
        (O,H,L,C,V),d,t=load(k);np.save('/tmp/w_t.npy',t);build(O,H,L,C,V,d,f'W_{k}',k=600,dollar=V);np.save(f'W_{k}/tick.npy',np.array(t)[np.load(f'W_{k}/m.npz')['keep']])
