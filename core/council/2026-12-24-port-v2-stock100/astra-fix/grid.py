import sys; sys.path.insert(0,'/tmp/ast'); from eng import *
import pickle,time
t0=time.time(); B={}
cals=[0,1,2,3,4,'wl']
for wd in cals:
    fri=checkdays(wd)
    i0,TE=boards(EQ,'SPY',fri); _,TD=boards(EQ+BG,'BIL',fri)
    B[wd]=(i0,TE,TD,fri); print('판',wd,round(time.time()-t0),flush=True)
pickle.dump(B,open('/tmp/ast/B.pkl','wb'))
res=[]
for wd,lag,sh,c in itertools.product(cals,(0,5,10,15,20,30,40),(-0.03,0,0.03),(0.0005,0.0015,0.003)):
    i0,TE,TD,fri=B[wd]; r=run2(i0,TE,TD,stage(sh,lag),fri,cost=c)
    a,m,dd=mdd(r); res.append((wd,lag,sh,c,a,m))
print('격자',round(time.time()-t0),flush=True)
pickle.dump(res,open('/tmp/ast/res.pkl','wb'))
import numpy as np
R=np.array([(x[1],x[2],x[3],x[4],x[5]) for x in res])
for lagmax in (20,40):
    s=R[R[:,0]<=lagmax]; print(f"지연≤{lagmax}: n={len(s)} 중앙 {np.median(s[:,4]):.1f} 최악 {s[:,4].min():.1f} −40넘음 {np.mean(s[:,4]<-40)*100:.0f}% −50넘음 {np.mean(s[:,4]<-50)*100:.1f}%")
for c in (0.0005,0.0015,0.003):
    s=R[(R[:,2]==c)&(R[:,0]<=20)]; print(f" 비용{c*100:.2f}% 지연≤20: 최악 {s[:,4].min():.1f} 중앙 {np.median(s[:,4]):.1f} 수익 중앙 {np.median(s[:,3]):.1f}")
w=[x for x in res if x[5]==min(y[5] for y in res)][0]; print('최악 조합',w)
i0,TE,TD,fri=B['wl']; r=run2(i0,TE,TD,stage(),fri); print('기본(실제 달력, 매일 단계, 0.05%)',*[round(x,1) if isinstance(x,float) else x for x in mdd(r)],'5년',*[round(x,1) for x in mdd(r,dt.date(2021,12,22))[:2]])
