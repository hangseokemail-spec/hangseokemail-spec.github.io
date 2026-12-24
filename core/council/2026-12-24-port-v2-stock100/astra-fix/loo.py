import sys; sys.path.insert(0,'/tmp/ast'); from eng import *
import pickle
SG=((-.13,-.04),(-.18,-.09),(-.23,-.13))
fri=checkdays('wl')
i0,TE=boards(EQ,'SPY',fri)
def grid(TD, i0=i0, TEx=TE, a=dt.date(2007,1,3), b=None):
    o=[]
    for lag,sh,c in itertools.product((0,10,20),(-0.03,0,0.03),(0.0005,0.0015,0.003)):
        o.append(mdd(run2(i0,TEx,TD,stage(sh,lag,SG),fri,cost=c),a,b)[1])
    o=np.array(o); return f"기본 {mdd(run2(i0,TEx,TD,stage(0,0,SG),fri,cost=0.0015),a,b)[1]:.1f} 27조합 최악 {o.min():.1f} 중앙 {np.median(o):.1f}"
for nm,s in [('채권·금',BG),('TLT 뺌',[t for t in BG if t!='TLT']),('IEF 뺌',[t for t in BG if t!='IEF']),('둘 다 뺌',['LQD','TIP','GLD'])]:
    _,TD=boards(EQ+s,'BIL',fri); print(nm,grid(TD),flush=True)
for st0,a,b in [('2007-06-01',dt.date(2007,6,1),dt.date(2010,12,31)),('2019-12-01',dt.date(2019,12,1),dt.date(2021,6,30)),('2021-11-01',dt.date(2021,11,1),dt.date(2023,12,31))]:
    j0,TEs=boards(EQ,'SPY',fri,start=st0); _,TDs=boards(EQ+BG,'BIL',fri,start=st0)
    v=P.Model(cfg,closed=closed)
    print('새로 시작',st0,grid(TDs,j0,TEs,a,b),flush=True)
