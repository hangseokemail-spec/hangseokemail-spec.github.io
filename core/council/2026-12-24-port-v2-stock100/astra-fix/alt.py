import sys; sys.path.insert(0,'/tmp/ast'); from eng import *
import pickle
B=pickle.load(open('/tmp/ast/B.pkl','rb'))
res=pickle.load(open('/tmp/ast/res.pkl','rb'))
print('기본안 −50 넘은 조합:',[x[:4]+(round(x[5],1),) for x in res if x[5]<-50 and x[1]<=20])
designs={'A −15/−20/−25':((-.15,-.05),(-.20,-.10),(-.25,-.15)),
 'B −12/−17/−22':((-.12,-.04),(-.17,-.08),(-.22,-.12)),
 'C −10/−15/−20/−25':((-.10,-.03),(-.15,-.05),(-.20,-.10),(-.25,-.15)),
 'D −13/−18/−23':((-.13,-.04),(-.18,-.09),(-.23,-.13))}
for nm,sg in designs.items():
    out=[]
    for wd,lag,sh,c in itertools.product([0,1,2,3,4,'wl'],(0,5,10,15,20),(-0.03,0,0.03),(0.0005,0.0015,0.003)):
        i0,TE,TD,fri=B[wd]; a,m,_=mdd(run2(i0,TE,TD,stage(sh,lag,sg),fri,cost=c)); out.append((c,a,m))
    o=np.array(out)
    i0,TE,TD,fri=B['wl']; r=run2(i0,TE,TD,stage(0,0,sg),fri,cost=0.0015); a,m,_=mdd(r); a5,m5,_=mdd(r,dt.date(2021,12,22))
    print(f"{nm}: 기본(실제달력·0.15%) {a:.1f}/{m:.1f} 5년 {a5:.1f}/{m5:.1f} | 270조합 최악 {o[:,2].min():.1f} 중앙 {np.median(o[:,2]):.1f} −50넘음 {np.mean(o[:,2]<-50)*100:.1f}% | 0.15%까지 최악 {o[o[:,0]<=0.0015][:,2].min():.1f}",flush=True)
