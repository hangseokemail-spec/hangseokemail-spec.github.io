"""키우는 땅: 온전한 야후 자료 + 2017년까지 있던 뒤 사라진 회사(A 자료)"""
import sys,json;sys.path.insert(0,'/home/claude/hangseokemail-spec.github.io/ta/trend')
from land import *
z=np.load('/home/claude/full/B.npz');d=z['dates'].astype(str);a=np.searchsorted(d,'1994-01-01');d=d[a:];T=z['tick'].astype(str)
X=[z[k][:,a:] for k in 'OHLCV']
A=np.load('/home/claude/ta/cache/A.npz');ta=A['tick'].astype(str);da=A['dates'].astype(str)
raw=set()
import glob
for f in glob.glob('/home/claude/full/src/*.npz'):raw|=set(np.load(f)['tick'].astype(str))
b=np.load('/home/claude/ta/cache/B.npz')['tick'].astype(str)
s=np.where(~np.isin(ta,list(raw|set(T)|set(b))))[0]
C=A['C'][s];V=A['V'][s];cs=np.cumsum(np.nan_to_num(C*V,posinf=0).astype('f8'),1);m=(cs[:,60:]-cs[:,:-60])/60;live=np.isfinite(C).sum(1)>500;big=(m.max(1)>2e7)&live;s=s[big];print('사라진 후보',big.sum(),len(big))
c,i,j=np.intersect1d(da,d,return_indices=True);Y=[]
for k in 'OHLCV':
    y=np.full((len(s),len(d)),np.nan,'f4');y[:,j]=A[k][s][:,i];Y.append(y)
O,H,L,C,V=Y
def key(M):                                    # 이름만 바뀐 회사(ABC와 COR처럼 앞날의 값이 같은 곳)는 뺀다
    k=np.searchsorted(d,'2017-11-01');q=M[:,k-120:k];x=np.nan_to_num(q[:,1:]/q[:,:-1]-1,posinf=0,neginf=0);x=x-x.mean(1,keepdims=True);return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-9)
mx=(key(C)@key(X[3]).T).max(1);ok=mx<.98;print('이름만 바뀐 곳',int((~ok).sum()));s=s[ok];O,H,L,C,V=Y=[y[ok] for y in Y]
r=np.full_like(C,np.nan);r[:,1:]=C[:,1:]/C[:,:-1]-1
for n in range(len(s)):
    q=np.where((r[n]>2)|(r[n]<-.8)|(C[n]<=0)|(O[n]<=0))[0]
    if len(q):
        for y in Y:y[n,:q[-1]+1]=np.nan
end=[d[np.where(np.isfinite(x))[0][-1]] if np.isfinite(x).any() else '' for x in C]
print('끝난 해',{y:sum(e[:4]==y for e in end) for y in sorted({e[:4] for e in end})},list(ta[s][:40]))
np.save('full/dead.npy',ta[s]);X=[np.concatenate([x,y]) for x,y in zip(X,Y)];t=np.r_[T,ta[s]]
build(*X,d,'/home/claude/trend/land_F');kp=np.load('land_F/m.npz')['keep'];np.save('land_F/tick.npy',t[kp]);print('땅 안의 사라진 회사',np.isin(t[kp],ta[s]).sum())
