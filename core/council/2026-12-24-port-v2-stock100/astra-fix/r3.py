import sys; sys.path.insert(0,'/tmp/ast'); from eng2 import *
import pickle
B=pickle.load(open('/tmp/ast/B.pkl','rb'))
def fam(t): return ((t,t+0.08),(t-0.05,t-0.05+0.09),(t-0.10,t-0.10+0.10))
assert fam(-0.12)==SB or np.allclose(np.array(fam(-0.12)),np.array(SB))
P1=(dt.date(2007,1,3),dt.date(2016,12,30)); P2=(dt.date(2017,1,3),None)
print('앞뒤 기간(36조합: 달력 월·수·금·실제 × 지연 0·10·20 × 이동 −3·0·+3, 비용 0.15%)')
for t in [x/100 for x in range(-10,-17,-1)]:
    o1=[];o2=[]
    for wd,lag,sh in itertools.product([0,2,4,'wl'],(0,10,20),(-0.03,0,0.03)):
        i0,TE,TD,fri=B[wd]; r=run2(i0,TE,TD,stage(sh,lag,fam(t)),fri,cost=0.0015)
        o1.append(mdd(r,*P1)[:2]); o2.append(mdd(r,*P2)[:2])
    o1=np.array(o1);o2=np.array(o2)
    print(f" {t*100:.0f}%: 앞 최악 {o1[:,1].min():.1f} 수익중앙 {np.median(o1[:,0]):.1f} | 뒤 최악 {o2[:,1].min():.1f} 수익중앙 {np.median(o2[:,0]):.1f} (n={len(o1)})",flush=True)
fri=checkdays('wl')
i0,TE=boards(EQ,'SPY',fri)
def g27(TD,j0=i0,TEx=TE,a=dt.date(2007,1,3),b=None):
    o=np.array([mdd(run2(j0,TEx,TD,stage(sh,lag,SB),fri,cost=c),a,b)[1] for lag,sh,c in itertools.product((0,10,20),(-0.03,0,0.03),(0.0005,0.0015,0.003))])
    return f"기본 {mdd(run2(j0,TEx,TD,stage(0,0,SB),fri,cost=0.0015),a,b)[1]:.1f} 27조합 최악 {o.min():.1f} 중앙 {np.median(o):.1f}"
print('국채 빼기(B, 실제 달력)')
for nm,s in [('채권·금',BG),('TLT 뺌',[t for t in BG if t!='TLT']),('IEF 뺌',[t for t in BG if t!='IEF']),('둘 다 뺌',['LQD','TIP','GLD'])]:
    _,TD=boards(EQ+s,'BIL',fri); print(' ',nm,g27(TD),flush=True)
print('하락 직전 새로 시작(B)')
for st0,a,b in [('2007-06-01',dt.date(2007,6,1),dt.date(2010,12,31)),('2019-12-01',dt.date(2019,12,1),dt.date(2021,6,30)),('2021-11-01',dt.date(2021,11,1),dt.date(2023,12,31))]:
    j0,TEs=boards(EQ,'SPY',fri,start=st0); _,TDs=boards(EQ+BG,'BIL',fri,start=st0)
    print(' ',st0,g27(TDs,j0,TEs,a,b),flush=True)
# 1단계 실제 비주식 비중
i0w,TEw,TDw,friw=B['wl']; f=stage(0,0,SB)
NE=[TI[t] for t in NONEQ if t in TI]
E_=Dd=None; vals={1:[],2:[],3:[]}
for i in range(i0w,N):
    if friw[i]: E_,Dd=TEw[i],TDw[i]
    if E_ is None: continue
    k=int(round(f[i]*3))
    if k: vals[k].append(((1-f[i])*E_+f[i]*Dd)[NE].sum())
for k,v in vals.items(): print(f'단계 {k}: 날 {len(v)}, 비주식 평균 {np.mean(v)*100:.1f}% 최대 {np.max(v)*100:.1f}%')
