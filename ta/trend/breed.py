"""거래와 계좌로 겨루는 자연선택. 자리 = 문 x 파는 폭 x 시장 스위치. 규칙은 2021년까지, 절반 종목에서만 자란다."""
import sys,json,os,time,numpy as np
from multiprocessing import Pool
from sim import *
P=os.path.join(os.environ['BT_DATA'],os.environ.get('LAND','land_B'));PER=[('1997-01-01','2002-01-01'),('2002-01-01','2007-01-01'),('2007-01-01','2012-01-01'),('2012-01-01','2017-01-01'),('2017-01-01','2022-01-01')]
FAM={0:1,1:1,2:0,3:0,4:2,5:0,6:2,7:0,8:2,9:0,10:2}
def ix(L):return [(np.searchsorted(L.d,a),np.searchsorted(L.d,b)) for a,b in PER]
def score(eq,L,I):
    s=[stat(eq,L,a,b) for a,b in I];e=np.cumprod(1+L.ew);u=[x['cagr']+.5*x['dd'] for x in s]
    if not hasattr(L,'bu'):L.bu=[(lambda y:y['cagr']+.5*y['dd'])(stat(e,L,a,b)) for a,b in I]
    ir=np.array([x['ir'] for x in s]);g=np.clip((np.array(u)-L.bu)/.1,-2,2)
    return .5*np.median(ir)+.25*ir.min()+.25*np.median(g),[round(float(x),2) for x in ir],[round(float(x),2) for x in g]
def cell(g):return f"{g['door']}-{FAM[g['exit']]}-{int(g['sw']>0)}"
def rnd(r):return {k:v[r.integers(len(v))] for k,v in GENE.items()}
def mut(g,r):
    g=dict(g)
    for k in r.choice(NAMES,size=1+(r.random()<.4)+(r.random()<.2),replace=False):
        v=GENE[k];g[k]=v[r.integers(len(v))]
    return g
def run(a):
    arm,seed,n=a;r=np.random.default_rng(seed*97+len(arm));L=Land(P,0);I=ix(L);M={};z=I[-1][1];t=time.time()
    for i in range(n):
        if i<n*.2 or not M:g=rnd(r)
        else:
            c=list(M);p=M[c[r.integers(len(c))]];p=p[r.integers(len(p))]['g']
            if r.random()<.35:
                q=M[c[r.integers(len(c))]];q=q[r.integers(len(q))]['g'];p={k:(p if r.random()<.5 else q)[k] for k in NAMES}
            g=mut(p,r)
        eq,ex,T=L.go(g,fake=(i%7+1 if arm=='fake' else -1),b=z)
        if len(T)<60 or ex[I[0][0]:].mean()<.25:continue
        f,ir,u=score(eq,L,I);c=cell(g);b=M.setdefault(c,[])
        if any(x['g']==g for x in b):continue
        b.append(dict(f=round(float(f),4),g=g,ir=ir,u=u,i=i));b.sort(key=lambda x:-x['f']);del b[3:]
    top=sorted((x for b in M.values() for x in b),key=lambda x:-x['f'])
    json.dump(dict(arm=arm,seed=seed,n=n,top=top),open(os.path.join(os.environ['BT_OUT'],f'{arm}_{seed}.json'),'w'));print(arm,seed,n,len(M),round(time.time()-t),'초',[x['f'] for x in top[:3]],top[0]['g'],flush=True)
if __name__=='__main__':
    os.makedirs(os.environ['BT_OUT'],exist_ok=True);n=int(sys.argv[1]);S=int(sys.argv[2])
    with Pool(4) as p:p.map(run,[(a,s) +(n,) for s in range(1,S+1) for a in('real','fake')],chunksize=1)
