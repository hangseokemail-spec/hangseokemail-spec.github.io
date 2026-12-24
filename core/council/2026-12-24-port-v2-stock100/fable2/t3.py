import sys; sys.path.insert(0,'/tmp/fable2'); from core import *
B=pickle.load(open('/tmp/fable2/B.pkl','rb')); R=pickle.load(open('/tmp/fable2/R.pkl','rb'))
# reasonable set: cost .15%, 6 calendars, lag<=20, shift within ±3
for cost in (0.0005,0.0015,0.003):
  for safe in ('BG','BO'):
    a=[(k,v) for k,v in R.items() if k[0]==safe and k[1]==cost and k[3]<=20 and abs(k[4])<=.03]
    m=np.array([v[1] for k,v in a]); c=np.array([v[0] for k,v in a]); w=a[int(m.argmin())]
    print('reasonable',safe,cost,'n',len(a),'med %.1f worst %.1f <-40 %.0f%% <-45 %.0f%% <-50 %.0f%%'%(np.median(m),m.min(),np.mean(m<-40)*100,np.mean(m<-45)*100,np.mean(m<-50)*100),'CAGR med %.1f'%np.median(c),w[0][2:],w[1][2])
# shift vs CAGR (Fri+wl, lag0, cost .05/.15)
for sh in (-.05,-.03,-.02,0,.02,.03,.05):
    print('shift',sh,' '.join('%s %.1f/%.1f'%(wd,*R[('BG',c,wd,0,sh)][:2]) for c in (0.0005,0.0015) for wd in (4,'wl')))
# start dates (board path dependence)
print('--start dates, BG, cost .05, lag0 shift0; then worst over lag<=20,|sh|<=.02')
for start in ('2006-06-01','2006-08-15','2006-10-02','2006-12-01','2007-03-01','2007-06-01','2007-10-01'):
    out=[]
    for wd in (4,'wl',0,2):
        fri=checkdays(wd); i0,TE=boards(EQ,'SPY',fri,start); _,TD=boards(EQ+BG,'BIL',fri,start)
        a=max(dt.date.fromisoformat(start),dt.date(2007,1,3))
        b0=mdd(run(i0,TE,TD,stage(),fri)[0],a)
        ws=min(mdd(run(i0,TE,TD,stage(sh,lag),fri,0.0015)[0],a)[1] for lag in (0,10,20) for sh in (-.02,0,.02))
        out.append('%s %.1f/%.1f w%.1f'%(wd,b0[0],b0[1],ws))
    print(start,' | '.join(out))
# LOO true engine
print('--LOO (true engine) Fri / wl ; base, then worst of lag<=20 |sh|<=.02 cost .05')
for wd in (4,'wl'):
    fri=checkdays(wd); b=B[wd]
    for drop in [None]+BG+['TLT+IEF']:
        s=[t for t in BG if drop is None or t not in drop.split('+')]
        _,TD=boards(EQ+s,'BIL',fri)
        b0=mdd(run(b['i0'],b['E'],TD,stage(),fri)[0])
        ws=min(mdd(run(b['i0'],b['E'],TD,stage(sh,lag),fri)[0])[1] for lag in (0,10,20) for sh in (-.02,0,.02))
        print(wd,'drop',drop,'%.1f/%.1f'%b0[:2],b0[2],'worst %.1f'%ws)
# normal-stage dd and per-window, true engine
f=stage()
for wd in (0,1,2,3,4,'wl'):
    b=B[wd]; r=run(b['i0'],b['E'],b['BG'],f,b['fri'])[0]; i0=next(i for i,x in enumerate(D) if x>=dt.date(2007,1,3))
    c=np.cumprod(1+r[i0:]); dd=c/np.maximum.accumulate(c)-1
    # held stage: use f lagged by 2 days approx => use daily flag
    print(wd,'all %.1f normal(k=0) %.1f'%(dd.min()*100,dd[f[i0:]==0].min()*100),'08 %.1f 20 %.1f 22 %.1f'%(mdd(r,dt.date(2007,10,1),dt.date(2009,12,31))[1],mdd(r,dt.date(2020,1,2),dt.date(2020,12,31))[1],mdd(r,dt.date(2022,1,3),dt.date(2023,6,30))[1]),'5y %.1f/%.1f'%mdd(r,dt.date(2021,12,22))[:2],'10-26 %.1f/%.1f'%mdd(r,dt.date(2010,1,4))[:2])
# v2 baseline by calendar/cost
m0=copy.copy(base)
for wd in (0,1,2,3,4,'wl'):
    fri=checkdays(wd); _,T=boards(FULL,'BIL',fri); i0=B[wd]['i0']
    print('v2',wd,' '.join('c%.2f%% %.1f/%.1f'%(c*100,*mdd(run(i0,T,T,np.zeros(N),fri,c)[0])[:2]) for c in (0.0005,0.0015,0.003)),'5y %.1f/%.1f'%mdd(run(i0,T,T,np.zeros(N),fri)[0],dt.date(2021,12,22))[:2])
# fill delay 2 days, and daily-flag
for wd in (4,'wl'):
    b=B[wd]; print('fill+2',wd,'%.1f/%.1f'%mdd(run(b['i0'],b['E'],b['BG'],f,b['fri'],0.0005,2)[0])[:2])
# time in stage
i0=next(i for i,x in enumerate(D) if x>=dt.date(2007,1,3))
print('time share k>=1,2,3:',[round(float(np.mean(f[i0:]>=x-1e-9)),3) for x in (1/3,2/3,1)], 'n stage changes',int((np.diff(f[i0:])!=0).sum()))
