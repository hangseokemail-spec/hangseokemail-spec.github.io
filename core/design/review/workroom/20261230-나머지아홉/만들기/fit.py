import trimesh,numpy as np,cv2,os
TOP=int(os.environ.get('TOP',0))//2   # 이 줄 아래만 맞춤(귀가 접힌 캐릭터)
from scipy.optimize import minimize
m=trimesh.load('tsr.ply',process=False);print([len(x.faces) for x in m.split(only_watertight=False)])
v=np.array(m.vertices);f=np.array(m.faces)
A=(cv2.imread('src-cut.png',-1)[...,3]>127)[::2,::2].copy();A[:TOP]=0
def P(q,v):
    s,k,ox,oy,a=q;t=s/(1-k*v[:,0]);return np.stack([(ox+v[:,1]*t*a)*1.,(oy-v[:,2]*t)],1)
def iou(q):
    p=(P(q,v)/2).round().astype(np.int32);M=np.zeros((800,800),np.uint8)
    for t in p[f[::1]]: cv2.fillConvexPoly(M,t,1)
    M[:TOP]=0
    return -(A&(M>0)).sum()/(A|(M>0)).sum()
q0=np.array([1290,.4,782,773,1.]);r=minimize(iou,q0,method='Nelder-Mead',options=dict(maxfev=60,initial_simplex=[q0]+[q0+d for d in np.diag([60,.2,8,8,.03])]))
print(r.x,r.fun);np.save('fit.npy',r.x)
q=r.x
for n,z0,z1 in [('all',-1,1)]: print(v.min(0),v.max(0))
for z in np.arange(-.5,.5,.05):
    s=v[abs(v[:,2]-z)<.01];c=s[abs(s[:,1])<.3]
    if len(s): print(f'z{z:.2f} y{abs(s[:,1]).max():.3f} x{s[:,0].min():.3f}..{s[:,0].max():.3f}')
