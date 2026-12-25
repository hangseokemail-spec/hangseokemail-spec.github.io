"""조정의 확률표: 고점에서 3ATR 내려온 뒤, 새 고점과 끝(파는 선) 가운데 어디에 먼저 닿나. 두 가지 끝: 고점-8ATR(고정), 200일선의 97%."""
import sys
from sim import *
@njit
def walk(C,P,U,kind,H):
    """줄: 종목, 날, 결과, 남은 비율(파는 선에서 고점까지 어디쯤), 며칠째, 끝날 때까지 날수, 그 사이 수익(ATR), 오늘 종가 60일 뒤 수익"""
    N,T=C.shape;X=np.zeros((3000000,7),np.float32);n=0
    for s in range(N):
        t=300
        while t<T-3:
            if not(U[s,t] and np.isfinite(P[4,s,t]) and np.isfinite(P[3,s,t-20])):t+=1;continue
            pk=P[4,s,t];A=P[0,s,t]
            if not(C[s,t]<=pk-3*A and C[s,t-1]>P[4,s,t-1]-3*P[0,s,t-1] and C[s,t]>P[3,s,t] and P[3,s,t]>P[3,s,t-20]):t+=1;continue
            dn=pk-8*A;j=t;res=-1.;b=n
            while j<T and j<t+H:
                c=C[s,j]
                if not np.isfinite(c):break
                if c>pk:res=1.;break
                L=dn if kind==0 else .97*P[3,s,j]
                if c<L:res=0.;break
                if n<len(X):X[n]=np.array([s,j,0,(c-L)/(pk-L),j-t,j,(pk-c)/A]);n+=1
                j+=1
            if res<0:n=b
            else:
                for q in range(b,n):X[q,2]=res;X[q,5]=j-X[q,5]
            t=j+1
    return X[:n]
if __name__=='__main__':
    L=Land(sys.argv[1]);D=L.d
    for k,nm in((0,'고점-8ATR'),(1,'200일선 97%')):
        X=walk(L.C,L.P,L.U,k,400);q=X[:,1].astype(int);on=L.S[4][q]
        for nm2,m in(('~2021',D[q]<'2022-01-01'),('켜짐',(D[q]<'2022-01-01')&on),('꺼짐',(D[q]<'2022-01-01')&~on)):
            e=np.clip((X[:,3]*10).astype(int),0,9);w=X[:,4]<1
            print(nm,nm2,'첫날',round(X[m&w,2].mean(),3),(m&w).sum(),'|',' '.join(f"{i/10:.1f}:{X[m&(e==i),2].mean():.2f}" for i in range(10)),'| 끝까지 날수 가운데',np.median(X[m&w,5]))
