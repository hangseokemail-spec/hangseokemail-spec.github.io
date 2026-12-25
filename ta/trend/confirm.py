"""확인 시험(PROTOCOL.md 2판). 규칙은 frozen.json에 못 박혀 있고, 확인 자료는 한 번만 연다.
  BT_DATA=<땅들이 있는 폴더> python3 confirm.py rehearse land_F      2021년까지의 미국으로 연습
  BT_DATA=<땅들이 있는 폴더> python3 confirm.py open                 여덟 시장을 연다(미국 2022년부터는 참고)"""
import json,os,sys,warnings
from multiprocessing import Pool
import numpy as np,pandas as pd
from sim import *
warnings.filterwarnings('ignore')
HERE=os.path.dirname(os.path.abspath(__file__));DATA=os.environ['BT_DATA'];OPENED=os.path.join(HERE,'opened.json')
# 시장: 지수 파일. 유럽은 유로스톡스50
MK=dict(JP='N225',HK='HSI',TW='TWII',IN='NSEI',UK='FTSE',EU='STOXX50E',AU='AXJO',CA='GSPTSE')
FZ=json.load(open(os.path.join(HERE,'frozen.json'))) if os.path.exists(os.path.join(HERE,'frozen.json')) else None
def index_of(k):
    x=pd.read_csv(os.path.join(DATA,'wx',MK[k]+'.csv'));return x.set_index('date')['close'].dropna()
def land(k):
    return Land(os.path.join(DATA,'W_'+k),index=index_of(k)) if k in MK else Land(os.path.join(DATA,k))
def first(L):
    """그날 대상이 100곳(적은 시장은 40곳)을 넘긴 첫날부터 260거래일 뒤"""
    n=np.isfinite(L.P[3]).sum(0);need=min(100,int(.5*n.max()));return max(int(np.argmax(n>=need)),1)
def kill(L,seed,rate=.01,cut=.4):
    """해마다 1%의 종목이 하루에 -60%를 맞고 사라진다"""
    L.O,L.C,L.E,L.U=[np.array(x) for x in(L.O,L.C,L.E,L.U)]                # 파일을 읽기만 하게 열어 두므로 베껴서 고친다
    r=np.random.default_rng(seed);T=L.C.shape[1]
    for s in range(len(L.C)):
        t=int(r.exponential(252/rate))+int(np.argmax(np.isfinite(L.C[s])))
        if t<T-10 and np.isfinite(L.C[s,t]) and np.isfinite(L.O[s,t]):
            L.O[s,t]*=cut;L.C[s,t]*=cut;L.O[s,t+1:]=np.nan;L.C[s,t+1:]=np.nan;L.E[:,s,t:]=False;L.U[s,t:]=False
def rets(eq):return np.r_[0,eq[1:]/eq[:-1]-1]
def books(L,b=None,seeds=200,cost=1):
    """이름: 날마다의 수익. 도전자, 상대, 부품을 바꾼 계좌. 앞날을 보지 않도록 a부터 260일은 비운다"""
    import sim as S
    b=b or len(L.d);a=0;out={};tr={}
    go=lambda g,f=-1:S.sim(L.O,L.C,L.P,L.E,L.vr,L.U,L.ok,L.S,L.park,np.array([g[n] for n in NAMES],float),f,a,b,COST*cost)
    def one(n,g,f=-1):
        eq,x,T=go(g,f);out[n]=rets(eq);h=(T[:,1]-T[:,0])*T[:,4];tr[n]=[len(T),float((T[:,3]>0).mean()),float((T[:,3]*T[:,4]).sum()/max(h.sum(),1e-9)*1e4),float((T[:,1]-T[:,0]).mean())]
    k=FZ['simple'];one('단순',k)
    out['연합']=np.mean([rets(go(g)[0]) for g in FZ['team']],0)
    m=[go(k,i+1) for i in range(seeds)];out['무작위']=np.mean([rets(x[0]) for x in m],0);h=np.concatenate([(x[2][:,1]-x[2][:,0])*x[2][:,4] for x in m]);q=np.concatenate([x[2] for x in m]);tr['무작위']=[len(q)/seeds,float((q[:,3]>0).mean()),float((q[:,3]*q[:,4]).sum()/h.sum()*1e4),float((q[:,1]-q[:,0]).mean())]
    out['무작위하나하나']=np.array([rets(x[0]) for x in m[:60]])
    mt=[[rets(go(g,i+1)[0]) for g in FZ['team']] for i in range(max(4,seeds//20))];out['연합무작위']=np.mean(mt,(0,1))
    out['지수']=L.park[1][a:b].copy();on=np.r_[False,False,L.S[4][:-2]];w=np.where(on,L.park[1],L.park[0]);w=w-np.r_[0,np.abs(np.diff(on.astype(float)))]*COST*cost;out['지수+스위치']=w[a:b];out['고르게 전부']=L.ew[a:b].copy();out['현금']=L.park[0][a:b].copy()
    one('좁은 선(50일)',{**k,'exit':3});one('덜지 않음',{**k,'part':0,'rebuy':0});one('스위치 없음',{**k,'sw':0,'hold':0})
    return out,tr
def scale(r,rf,vol=.15):
    k=vol/max(r.std()*252**.5,1e-9);return rf+k*(r-rf)
def cg(r):return float(np.exp(np.log1p(np.clip(r,-.95,None)).mean()*252)-1)
def dd(r):e=np.cumprod(1+r);return float((e/np.maximum.accumulate(e)-1).min())
def boot(a,rivals,n=10000,block=126,q=2.5):
    """같은 날짜를 6개월 토막으로 다시 뽑고, 매번 가장 센 상대를 새로 고른다. 연복리 차이의 [가운데, 아래 q%, 위]"""
    X=np.log1p(np.clip(np.stack([a]+rivals),-.95,None));T=X.shape[1];r=np.random.default_rng(0);c=np.c_[np.zeros(len(X)),np.cumsum(np.c_[X,X[:,:block]],1)];s=r.integers(0,T,(n,int(np.ceil(T/block))))
    M=(c[:,s+block]-c[:,s]).sum(2)/(s.shape[1]*block)*252;Y=np.expm1(M);z=Y[0]-Y[1:].max(0);f=np.expm1(X.mean(1)*252);return [float(f[0]-f[1:].max()),float(np.percentile(z,q)),float(np.percentile(z,100-q))]
def ptable(L,a,b,tab=None):
    from ptab import walk
    X=walk(L.C,L.P,L.U,1,400);t=X[:,1].astype(int);m=(t>=a)&(t<b);X=X[m];t=t[m];e=np.clip((X[:,3]*10).astype(int),0,9);o=L.S[4][t].astype(int);n=np.zeros((2,10));y=np.zeros((2,10))
    np.add.at(n,(o,e),1);np.add.at(y,(o,e),X[:,2]);ev=np.zeros((2,10));f=np.unique(np.c_[X[:,0]*1e5+(t-X[:,4]),o*10+e],axis=0)[:,1].astype(int);np.add.at(ev,(f//10,f%10),1);return n,y,ev
def market(a):
    k,start,end,seeds,killed,cost=a;L=land(k)
    if killed:kill(L,7,killed)
    b=int(np.searchsorted(L.d,end));o,t=books(L,b,seeds,cost);i=max(first(L)+2,int(np.searchsorted(L.d,start)),262);return k,L.d[:b],i,o,t,None if killed or cost>1 else [x.tolist() for x in ptable(L,i,b)]
def report(res,start='1900',end='2100',show=True):
    """시장들에 같은 돈: 날짜를 맞춰 평균한다"""
    D=sorted({x for k,d,i,o,t,p in res for x in d[i:] if start<=x<end});pos={x:j for j,x in enumerate(D)};N=[n for n in res[0][3] if n!='무작위하나하나'];A={n:np.full((len(res),len(D)),np.nan) for n in N};per={}
    for r,(k,d,i,o,t,p) in enumerate(res):
        s=[j for j in range(i,len(d)) if start<=d[j]<end];q=[pos[d[j]] for j in s];rf=o['현금'][s];per[k]={}
        for n in N:
            x=o[n][s];A[n][r,q]=x if n=='현금' else scale(x,rf);per[k][n]=[cg(x),dd(x),float((x-rf).mean()/max(x.std(),1e-9)*252**.5)]
    P={n:np.nan_to_num(np.nanmean(v,0)) for n,v in A.items()};rf=P['현금'];P={n:v if n=='현금' else scale(v,rf) for n,v in P.items()}
    R={}
    for c,mk in(('단순','무작위'),('연합','연합무작위')):
        riv=['지수','지수+스위치',mk];R[c]=dict(best=boot(P[c],[P[x] for x in riv]),pick=boot(P[c],[P[mk]]),each={x:boot(P[c],[P[x]])[:2] for x in riv+['고르게 전부']})
    w=lambda f:sum(bool(f(per[k])) for k in per)
    R['넓은 선']=dict(diff=boot(P['단순'],[P['좁은 선(50일)']]),wins=w(lambda v:v['단순'][0]>v['좁은 선(50일)'][0]));R['스위치']=dict(wins=w(lambda v:v['지수+스위치'][1]>v['지수'][1]),dd=[float(np.mean([v['지수'][1] for v in per.values()])),float(np.mean([v['지수+스위치'][1] for v in per.values()]))],cagr=[float(np.mean([v['지수'][0] for v in per.values()])),float(np.mean([v['지수+스위치'][0] for v in per.values()]))])
    R['덜기']=dict(wins=w(lambda v:v['단순'][1]>v['덜지 않음'][1]),dd=[float(np.mean([v['덜지 않음'][1] for v in per.values()])),float(np.mean([v['단순'][1] for v in per.values()]))],cagr=[float(np.mean([v['덜지 않음'][0] for v in per.values()])),float(np.mean([v['단순'][0] for v in per.values()]))])
    R['per']=per;R['pool']={n:[cg(v),dd(v)] for n,v in P.items()};R['days']=len(D)
    if show:
        f=lambda v:' '.join(f'{x*100:+.1f}' for x in v)
        print(start,end,len(res),'시장 | 단순: 가장 센 상대',f(R['단순']['best']),'고르는 힘',f(R['단순']['pick']),'| 연합:',f(R['연합']['best']),'고르는 힘',f(R['연합']['pick']))
        print('  넓은 선',f(R['넓은 선']['diff']),'이긴 시장',R['넓은 선']['wins'],'| 스위치 낙폭',f(R['스위치']['dd']),'연',f(R['스위치']['cagr']),R['스위치']['wins'],'| 덜기 낙폭',f(R['덜기']['dd']),'연',f(R['덜기']['cagr']),R['덜기']['wins'])
        for k,v in per.items():print('  ',k,' '.join(f"{n} {x[0]*100:.1f}/{x[1]*100:.0f}/{x[2]:.2f}" for n,x in v.items() if n in('단순','연합','무작위','연합무작위','지수','지수+스위치','덜지 않음','좁은 선(50일)')),flush=True)
    return R
def table(res,T):
    n=sum(np.array(r[5][0]) for r in res);y=sum(np.array(r[5][1]) for r in res);ev=sum(np.array(r[5][2]) for r in res);p=y/np.maximum(n,1);bad=[]
    for o in(1,0):
        print('시장 스위치','켜짐' if o else '꺼짐',' '.join(f'{T[o][e]*100:.0f}→{p[o,e]*100:.0f}({int(ev[o,e])})' for e in range(10)));bad+=[abs(T[o][e]-p[o,e]) for e in range(10) if ev[o,e]>=300]
    return dict(now=p.tolist(),events=ev.tolist(),worst=float(max(bad)) if bad else None,cells=len(bad),within=int(sum(x<=.05 for x in bad)))
def run(jobs):
    with Pool(4) as p:return p.map(market,jobs,chunksize=1)
if __name__=='__main__':
    if sys.argv[1]=='rehearse':
        r=run([(sys.argv[2],'1997-01-01','2022-01-01',40,False,1)]);report(r);table(r,FZ['table'])
    else:
        if os.path.exists(OPENED):sys.exit('이미 열었습니다: '+OPENED)
        J=lambda killed,cost:[(k,'1997-01-01','2027-01-01',200 if not killed and cost==1 else 60,killed,cost) for k in MK];base=run(J(False,1));out=dict(all=report(base),last5=report(base,'2022-01-01'),table=table(base,FZ['table']),trades={r[0]:r[4] for r in base})
        print('참고: 미국 최근 5년(다른 시험에 쓴 기간)');u=run([('land_F','1997-01-01','2027-01-01',200,False,1)]);out['us5']=report(u,'2022-01-01');print('사라지는 종목을 넣으면');k=run(J(.01,1));out['killed']=report(k);print('참고: 해마다 2.5%');k=run(J(.025,1));out['killed25']=report(k);print('비용 두 배');k=run(J(False,2));out['cost2']=report(k)
        json.dump(out,open(OPENED,'w'),ensure_ascii=False,indent=1,default=float)
