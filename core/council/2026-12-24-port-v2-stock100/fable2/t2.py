import sys; sys.path.insert(0,'/tmp/fable2'); from core import *
t=time.time()
WD=[0,1,2,3,4,'wl']; B={}
for wd in WD:
    fri=checkdays(wd); i0,TE=boards(EQ,'SPY',fri)
    B[wd]=dict(fri=fri,i0=i0,E=TE,BG=boards(EQ+BG,'BIL',fri)[1],BO=boards(EQ+BG[:4],'BIL',fri)[1])
pickle.dump(B,open('/tmp/fable2/B.pkl','wb'))
def go(wd,safe,lag,sh,cost,fill=1):
    b=B[wd]; return run(b['i0'],b['E'],b[safe],stage(sh,lag),b['fri'],cost,fill)[0]
def summ(nm,res):
    a=np.array([x[1] for x in res]); k=int(a.argmin())
    print(f"{nm:44s} n={len(a):3d} med {np.median(a):.1f} worst {a.min():.1f} <-40 {np.mean(a<-40)*100:.0f}% <-45 {np.mean(a<-45)*100:.0f}% <-50 {np.mean(a<-50)*100:.0f}%  worst@{res[k][0]} {res[k][2]}",flush=True)
R={}
for safe in ('BG','BO'):
  for cost in (0.0005,0.0015,0.003):
    for wd,lag,sh in itertools.product(WD,(0,10,20,30,40,60),(-.05,-.03,-.02,0,.02,.03,.05)):
        r=go(wd,safe,lag,sh,cost); c,m,dy=mdd(r); R[(safe,cost,wd,lag,sh)]=(c,m,dy)
pickle.dump(R,open('/tmp/fable2/R.pkl','wb'))
def sel(f): return [((k[2],k[3],k[4]),v[1],v[2]) for k,v in R.items() if f(*k)]
for safe in ('BG','BO'):
  for cost in (0.0005,0.0015,0.003):
    print('==',safe,'cost',cost, 'base Fri CAGR/MDD %.1f/%.1f'%R[(safe,cost,4,0,0)][:2], 'wl %.1f/%.1f'%R[(safe,cost,'wl',0,0)][:2])
    summ(' proposal 45 (Mon-Fri,lag0-20,±2)',sel(lambda s,c,wd,lag,sh: s==safe and c==cost and wd!='wl' and lag<=20 and abs(sh)<=.02))
    summ(' wide all (6wd,lag0-60,±5)',sel(lambda s,c,wd,lag,sh: s==safe and c==cost))
    summ(' lag<=20, ±5',sel(lambda s,c,wd,lag,sh: s==safe and c==cost and lag<=20))
    for L in (30,40,60): summ(f' lag={L} only',sel(lambda s,c,wd,lag,sh: s==safe and c==cost and lag==L))
    for s_ in (-.05,-.03,.03,.05): summ(f' shift={s_} lag<=20',sel(lambda s,c,wd,lag,sh: s==safe and c==cost and sh==s_ and lag<=20))
    summ(' week-last only',sel(lambda s,c,wd,lag,sh: s==safe and c==cost and wd=='wl'))
print(time.time()-t)
