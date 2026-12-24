import sys; sys.path.insert(0,'/tmp/ast'); from eng import *
import pickle
B=pickle.load(open('/tmp/ast/B.pkl','rb'))
def sg(t): return ((t,t+0.09),(t-0.05,t-0.05+0.09),(t-0.10,t-0.10+0.10))
P1=(dt.date(2007,1,3),dt.date(2016,12,30)); P2=(dt.date(2017,1,3),None)
rows=[]
for t in [x/100 for x in range(-10,-21,-1)]:
    o1=[];o2=[]
    for wd,lag,sh,c in itertools.product([0,2,4,'wl'],(0,10,20),(-0.03,0,0.03),(0.0015,)):
        i0,TE,TD,fri=B[wd]; r=run2(i0,TE,TD,stage(sh,lag,sg(t)),fri,cost=c)
        o1.append(mdd(r,*P1)[:2]); o2.append(mdd(r,*P2)[:2])
    o1=np.array(o1);o2=np.array(o2)
    rows.append((t,o1[:,1].min(),np.median(o1[:,0]),o2[:,1].min(),np.median(o2[:,0])))
    print(f"1단계 {t*100:.0f}%: 앞(07~16) 최악 {o1[:,1].min():.1f} 수익중앙 {np.median(o1[:,0]):.1f} | 뒤(17~26) 최악 {o2[:,1].min():.1f} 수익중앙 {np.median(o2[:,0]):.1f}",flush=True)
best=max(rows,key=lambda x:(x[1]>-50, x[2]+0.5*x[1]))   # 앞 기간만 보고: −50 안 + 수익·낙폭 함께
print('앞 기간으로 고른 1단계:',best[0], '→ 뒤 기간 최악',round(best[3],1))
