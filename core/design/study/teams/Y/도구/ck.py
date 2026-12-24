# 허점 확인: 인스타 올린 차례, 유튜브 배수 문턱, 채널 하나씩, 심사원 반쪽
import igana as g,numpy as np,ana
K=g.IK;ids=g.ids
def d(i,f):
    h=K[i]['hit'];p='R' if h=='L' else 'L';return f(ana.G[i][h])-f(ana.G[i][p])
F={'하나':lambda c:c['num']=='1','제목':lambda c:'제목' in c['trole'],'물건':lambda c:c['subj']=='물건','얼굴':lambda c:c['face']!='없음','아름다움':lambda c:float(c['beauty'])}
pos=np.array([g.side(i,'pos')[0]-g.side(i,'pos')[1] for i in ids])
for k,f in F.items():
    v=np.array([float(f(ana.G[i][K[i]['hit']]))-float(f(ana.G[i]['R' if K[i]['hit']=='L' else 'L'])) for i in ids])
    A=np.c_[np.ones(len(v)),pos-0];b=np.linalg.lstsq(A,v,rcond=None)[0]
    print(k,'그대로',v.mean().round(3),'잘된 글이 더 새것',v[pos<0].mean().round(3),(pos<0).sum(),'더 오래됨',v[pos>0].mean().round(3),(pos>0).sum(),'차례 뺀 값',b[0].round(3))
