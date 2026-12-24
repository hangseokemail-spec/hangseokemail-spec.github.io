import sys; sys.path.insert(0,'/tmp/ast'); from eng2 import *
import pickle
B=pickle.load(open('/tmp/ast/B.pkl','rb'))
cals=[0,1,2,3,4,'wl']
for nm,sg in (('B',SB),('D',SD),('A',SA)):
    o=[]
    for wd,lag,sh,c in itertools.product(cals,(0,5,10,15,20,30,40),(-0.03,0,0.03),(0.0005,0.0015,0.003)):
        i0,TE,TD,fri=B[wd]; a,m,_=mdd(run2(i0,TE,TD,stage(sh,lag,sg),fri,cost=c)); o.append((lag,a,m))
    o=np.array(o); s=o[o[:,0]<=20]
    i0,TE,TD,fri=B['wl']; r=run2(i0,TE,TD,stage(0,0,sg),fri,cost=0.0015); a,m,_=mdd(r); a5,m5,_=mdd(r,dt.date(2021,12,22))
    print(f"{nm}: 기본(실제 달력·0.15%) {a:.1f}/{m:.1f} 5년 {a5:.1f}/{m5:.1f} | 지연≤20 n={len(s)} 최악 {s[:,2].min():.1f} 중앙 {np.median(s[:,2]):.1f} −50넘음 {np.mean(s[:,2]<-50)*100:.1f}% | 378 최악 {o[:,2].min():.1f} −50넘음 {np.mean(o[:,2]<-50)*100:.1f}%",flush=True)
# 창에서 옛 고점이 빠져 풀린 경우
for k,(a,b) in enumerate(SB):
    info=[]; flag(252,a,b,info)
    print(f"B 단계{k+1}({int(a*100)}%) 해제 {len(info)}회:", [x for x in info if x[0].year>=2007])
