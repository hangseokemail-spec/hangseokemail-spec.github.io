"""도전자를 못 박는다. 단순 규칙, 키운 규칙 열의 연합(서로 닮지 않은 것만), 조정의 확률표. 모두 2021년까지의 미국만 본다.
  BT_DATA=<폴더> python3 freeze.py land_F <번식 결과 폴더>"""
import glob,hashlib,json,os,sys
import numpy as np
from sim import *
import confirm
from breed import ix,score
HERE=os.path.dirname(os.path.abspath(__file__));DATA=os.environ['BT_DATA']
SIMPLE=dict(door=11,door2=-1,rs=0,cl=0,vol=1,slots=20,f0=1,add=0,addk=2,stop=99,exit=0,part=2,pfrac=.33,rebuy=1,tstop=0,sw=4,hold=1,pon=0,poff=0,key=0)
L=Land(f'{DATA}/{sys.argv[1]}');b=int(np.searchsorted(L.d,'2022-01-01'));a=int(np.searchsorted(L.d,'1997-01-01'))
n,y,ev=confirm.ptable(L,a,b);tab=y/np.maximum(n,1);team=[];C=[]
if len(sys.argv)>2:
    X=Land(f'{DATA}/{sys.argv[1]}',1);I=ix(X);R=[]
    for f in glob.glob(sys.argv[2]+'/real_*.json'):
        for x in json.load(open(f))['top']:
            q=X.go(x['g'],b=b)[0];R.append((min(x['f'],score(q,X,I)[0]),x['g'],np.diff(np.log(q[a:b]))-L.ew[a+1:b]))
    R.sort(key=lambda x:-x[0])
    for f,g,r in R:
        if all(np.corrcoef(r,c)[0,1]<.75 for c in C) and sum(g['door']==h['door'] for h in team)<2:team.append(g);C.append(r);print(round(f,2),{k:g[k] for k in('door','door2','exit','part','add','sw','hold','slots','key','vol','rs')})
        if len(team)==10:break
    w=np.corrcoef(np.array(C));e=np.linalg.eigvalsh(w);print('몇 사람 몫',round(e.sum()**2/(e**2).sum(),1),'서로 닮은 정도',round(w[np.triu_indices(len(w),1)].mean(),2))
D=lambda p:hashlib.sha256(open(os.path.join(HERE,p),'rb').read()).hexdigest()[:16]
json.dump(dict(simple=SIMPLE,team=team or [SIMPLE]*2,table=np.round(tab,3).tolist(),table_n=ev.astype(int).tolist(),code={p:D(p) for p in('PROTOCOL.md','sim.py','land.py','ptab.py','confirm.py')}),open(os.path.join(HERE,'frozen.json'),'w'),ensure_ascii=False,indent=1)
print(np.round(tab,2),ev.astype(int))
