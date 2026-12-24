# 기계로 잰 값: 모든 짝
import json,numpy as np
for kind,pf,ff in(('긴','pairs.json','feat_th.jsonl'),('쇼츠','spairs.json','feat_ths.jsonl')):
    F={};[F.__setitem__(d['id'],d) for d in map(json.loads,open(ff)) if 'err' not in d]
    P=[p for p in json.load(open(pf)) if p['hit']['id'] in F and p['plain']['id'] in F]
    ks=['L','Lsd','C','dark','light','vivid','hent','warm','edge','empty','cenL','cenC','ncol','tn','tarea','th','fn','fh']
    X=np.array([[F[p['hit']['id']][k]-F[p['plain']['id']][k] for k in ks]+[(F[p['hit']['id']]['fn']>0)*1-(F[p['plain']['id']]['fn']>0)*1] for p in P],float);ks=ks+['얼굴']
    sd=np.array([np.std([F[p[s]['id']][k] for p in P for s in('hit','plain')]) if k!='얼굴' else .5 for k in ks])
    u,ix=np.unique([p['ch'] for p in P],return_inverse=True);S=np.zeros((len(u),X.shape[1]));np.add.at(S,ix,X);n=np.bincount(ix);r=np.random.default_rng(1);B=[]
    for _ in range(1000):
        w=r.multinomial(len(u),np.ones(len(u))/len(u));B.append((w@S)/(w@n))
    se=np.std(B,0);m=X.mean(0);z=np.array([p['zone'] for p in P]);print(kind,len(P),len(u))
    for j in np.argsort(-m/se):print(f"{ks[j]:<6}{m[j]:+.3f} 표준화 {m[j]/sd[j]:+.3f} z{m[j]/se[j]:+.1f} 지역 {sum(X[z==q,j].mean()>0 for q in set(z))}/10")
