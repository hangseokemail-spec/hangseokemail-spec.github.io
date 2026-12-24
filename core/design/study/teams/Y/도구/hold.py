import ana,json,collections,numpy as np
A={'kr','kr_kids','en_kids','latam'}
ok=[i for i in ana.G if i in ana.P and i not in ana.BAD and len(ana.G[i])==2 and '[샘]' not in ana.P[i]['note']]
out={}
for nm,s in(('긴',False),('쇼츠',True)):
    ids=[i for i in ok if ('-s-' in i)==s and ana.K[i]['zone'] not in A]
    t,n,c=ana.table(ids);t2,n2,c2=ana.table([i for i in ok if ('-s-' in i)==s])
    print('\n=== 남은 여섯 지역',nm,n,c);ks=('표정=웃음','표정=찡그림','바탕=단색','바탕=장면','바탕=흐림','빛=밝음','빛=어두움','점수:한눈','점수:아름다움','점수:자극','장치 없음','눈길=물건')
    for r in t:
        if r['k'] in ks:print(f"{r['k']:<9}{r['hit']:.3f} {r['plain']:.3f} {r['d']:+.3f} [{r['lo']:+.3f},{r['hi']:+.3f}] {r['up']}:{r['dn']} 지역{r['zup']}/{r['zn']}")
    print('=== 모두 합쳐',n2,c2);ana.show(t2,2)
    al=[i for i in ok if ('-s-' in i)==s]
    print('짐작',np.mean([ana.P[i]['g']==ana.K[i]['hit'] for i in al]).round(3),'예쁜쪽=잘된쪽',np.mean([ana.P[i]['pr']==ana.K[i]['hit'] for i in al if ana.P[i]['pr'] in 'LR']).round(3),sum(ana.P[i]['pr'] in 'LR' for i in al))
    out[nm]=dict(hold=t,hn=n,hc=c,all=t2,n=n2,c=c2)
json.dump(out,open('hold.json','w'),ensure_ascii=False)
# 두 사람이 얼마나 같게 보나
R=collections.defaultdict(dict);RP={}
for l in open('code/re-1.csv'):
    q=l.strip().split('|')
    if q[1]=='P':RP[q[0]]=q
    elif len(q)>=16:R[q[0]][q[1]]=dict(zip(ana.C,q[2:16]))
def kap(a,b):
    a,b=np.array(a),np.array(b);po=(a==b).mean();pe=sum((a==v).mean()*(b==v).mean() for v in set(a)|set(b));return round((po-pe)/(1-pe+1e-9),2),round(po,2)
prs=[(R[i][s],ana.G[i][s]) for i in R for s in R[i] if s in ana.G.get(i,{})]
print('\n다시 적은 그림',len(prs));print({c:kap([x[c] for x,_ in prs],[y[c] for _,y in prs]) for c in('subj','face','look','tn','bg','light','style')})
for c in('beauty','prov','clear'):print(c,np.corrcoef([float(x[c]) for x,_ in prs],[float(y[c]) for _,y in prs])[0,1].round(2))
