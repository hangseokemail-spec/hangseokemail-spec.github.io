#!/usr/bin/env python3
"""t9 다섯 자료의 자리 결과를 확률효과로 합친다. t9-pool.py <data 폴더의 t9-rel-*.json이 있는 곳>"""
import json, sys, numpy as np
T = sys.argv[1].rstrip('/') + '/t9-'
O={d:json.load(open(T + 'rel-' + d + '.json')) for d in('ava','lapis','apdd','icaa','cadb')}
out={}
for sec in('주인공(물체 모형)','작은 주인공(15% 아래)','시선 모형'):
    for nm in('가운데','삼분할점','황금비점','이름 없는 점 0.25','이름 없는 점 0.42'):
        r={}
        for lab,get in(('가까움 상관(주제, 넓이 맞춤)',lambda p:p[nm]['넓이와 주제 맞춘 상관']),('원 안 평균(주제, 넓이 맞춤)',lambda p:p[nm]['넓이와 주제 맞춘 원 안 평균']),('떨어진 거리까지 맞춘 원 안 평균',lambda p:p['덤: 떨어진 거리까지 맞춘 원 안 평균'][nm])):
            v=[(d,get(o['자리, '+sec])) for d,o in O.items()];v=[(d,x) for d,x in v if x[0] is not None]
            if not v: continue
            m=np.array([x[0] for _,x in v]);s=np.array([(x[2]-x[1])/3.92 for _,x in v]);w=1/s**2;mu=(w*m).sum()/w.sum();Q=(w*(m-mu)**2).sum();t2=max(0,(Q-len(m)+1)/(w.sum()-(w**2).sum()/w.sum())) if len(m)>1 else 0;w=1/(s**2+t2);mu=(w*m).sum()/w.sum();se=w.sum()**-.5
            r[lab]={'합':[round(float(a),3) for a in(mu,mu-1.96*se,mu+1.96*se)],'자료별':{d:x[0] for d,x in v},'장수':int(sum(x[3] for _,x in v))}
        out.setdefault(sec,{})[nm]=r
json.dump({'설명':'다섯 자료(AVA, LAPIS, APDDv2, ICAA17K, CADB)를 확률효과로 합침. 표준편차 단위. Unsplash는 약관 때문에 넣지 않음',**out},open(T+'place-pool.json','w'),ensure_ascii=False,indent=1)
for s,v in out.items():
    for n,r in v.items():print(s,n,{k[:8]:(x['합'],list(x['자료별'].values()),x['장수']) for k,x in r.items()})
