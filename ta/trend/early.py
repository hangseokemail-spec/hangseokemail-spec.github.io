"""변곡점을 얼마나 일찍 아나, 헛신호는 얼마나 되나. 큰 상승 = 바닥에서 50% 넘게 오른 다리(중간에 25% 넘게 빠지지 않음)."""
import json,os,sys
from sim import *;from land import DOOR
@njit
def legs(C,P,E,U,a,b,doors):
    N=len(C);K=len(doors);R=np.zeros((K,8));dl=np.zeros((K,200000),np.float32);gn=np.zeros((K,200000),np.float32);n=np.zeros(K,np.int64);big=0
    for s in range(N):
        lo=np.nan;li=0;hi=0.;hiI=0;up=False
        L=[(0,0)];L.pop()
        for t in range(a,b):
            c=C[s,t]
            if not np.isfinite(c):continue
            if not up:
                if not(c>=lo):lo=c;li=t
                elif c>1.5*lo:up=True;hi=c;hiI=t
            else:
                if c>hi:hi=c;hiI=t
                elif c<.75*hi:L.append((li,hiI));up=False;lo=c;li=t
        for (x,y) in L:
            if not U[s,x:y+1].any():continue
            big+=1
            for k in range(K):
                for t in range(x,y+1):
                    if E[doors[k],s,t]:
                        if n[k]<200000:dl[k,n[k]]=t-x;gn[k,n[k]]=np.log(C[s,t]/C[s,x])/np.log(C[s,y]/C[s,x]);n[k]+=1
                        break
        for k in range(K):  # 헛신호: 새로 켜진 신호(앞 20일 안에 없던)가 +20%보다 -10%를 먼저 봄
            last=-99
            for t in range(a,b-1):
                if E[doors[k],s,t]:
                    if t-last>20:
                        c=C[s,t];r=-1
                        for j in range(t+1,min(t+250,C.shape[1])):
                            if C[s,j]>=1.2*c:r=1;break
                            if C[s,j]<=.9*c:r=0;break
                        if r>=0:R[k,0]+=1;R[k,1]+=r
                    last=t
    return R,dl,gn,n,big
def base(L,a,b,n=60000):
    """아무 날이나 사면 +20%를 -10%보다 먼저 보는 비율"""
    r=np.random.default_rng(1);S,T=np.where(L.U[:,a:b-1]);T=T+a;j=r.integers(0,len(S),n);w=z=0
    for s,t in zip(S[j],T[j]):
        x=L.C[s,t+1:t+250]/L.C[s,t];u=np.argmax(x>=1.2) if (x>=1.2).any() else 999;d=np.argmax(x<=.9) if (x<=.9).any() else 999
        if u!=d:z+=1;w+=u<d
    return w/z
def measure(L,a,b,doors):
    R,dl,gn,n,big=legs(L.C,L.P,L.E,L.U,a,b,np.array(doors));z=base(L,a,b)
    return dict(big=int(big),any=z,doors={DOOR[x]:dict(caught=n[k]/big,late=float(np.median(dl[k,:n[k]])),gone=float(np.median(gn[k,:n[k]])),signals=int(R[k,0]),up_first=R[k,1]/max(R[k,0],1)) for k,x in enumerate(doors)})
def show(k,m):
    print(k,'큰 상승',m['big'],'아무 날 %.3f'%m['any'])
    for n,x in m['doors'].items():print(f"   {n:24} 잡음 {x['caught']:.2f} 늦음 {x['late']:.0f}일 지나간 몫 {x['gone']:.2f} | 신호 {x['signals']} +20% 먼저 {x['up_first']:.3f}",flush=True)
if __name__=='__main__':
    D=[0,3,11,1]
    if sys.argv[1]!='open':
        L=Land(sys.argv[1]);a,b=np.searchsorted(L.d,['1997-01-01','2022-01-01']);show(sys.argv[1],measure(L,a,b,D))
    else:                                                   # confirm.py open 다음에 돌린다
        import confirm as F;out={}
        for k in F.MK:
            L=F.land(k);out[k]=measure(L,max(F.first(L)+2,262),len(L.d),D);show(k,out[k])
        json.dump(out,open(os.path.join(F.HERE,'early.json'),'w'),ensure_ascii=False,indent=1,default=float)
