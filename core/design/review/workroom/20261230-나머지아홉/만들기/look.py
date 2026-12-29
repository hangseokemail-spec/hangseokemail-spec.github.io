# 앞그림과 뒷모습에 눈금을 넣어 자리를 읽음, 손과 귀 자리 숫자
import trimesh,numpy as np,cv2,sys,os
os.chdir(sys.argv[1]);a=cv2.imread('src.png')
m=max(trimesh.load('tsr.ply',process=False).split(only_watertight=False),key=lambda x:len(x.faces))
v=np.array(m.vertices);c=np.asarray(m.visual.vertex_colors)[:,:3];n=-np.array(m.vertex_normals);print(m.bounds)
s,k,ox,oy,q=np.load('fit.npy');t=s/(1-k*v[:,0]);p=np.stack([ox+v[:,1]*t*q,oy-v[:,2]*t],1);im=np.full((1600,1600,3),255,np.uint8);f=np.array(m.faces)
for i in np.argsort(-v[f][:,:,0].mean(1)):
    if n[f[i],0].mean()<0: cv2.fillConvexPoly(im,p[f[i]].astype(np.int32),c[f[i][0]][::-1].tolist())
sd=np.full((1600,1600,3),255,np.uint8);w=np.stack([800+v[:,0]*1400,800-v[:,2]*1400],1)
for i in np.argsort(v[f][:,:,1].mean(1)): cv2.fillConvexPoly(sd,w[f[i]].astype(np.int32),c[f[i][0]][::-1].tolist())
def g(im,side=0):
    im=im.copy()
    for i in range(0,1600,100): cv2.line(im,(i,0),(i,1600),(200,120,0),2);cv2.line(im,(0,i),(1600,i),(200,120,0),2);cv2.putText(im,str(i) if not side else f'{(800-i)/1400:.2f}',(0,i),0,1,(0,0,255),3);cv2.putText(im,str(i) if not side else f'{(i-800)/1400:.2f}',(i,30),0,.9,(0,0,255),2)
    return cv2.resize(im,(960,960),interpolation=cv2.INTER_AREA)
cv2.imwrite('g.jpg',np.hstack([g(a),g(im),g(sd,1)[:,250:710]]))
A=np.abs(v[:,1]);h=A.max()
for nm,g_ in [('손',A>h-.05),('팔',(A>h-.12)),('발',v[:,2]<v[:,2].min()+.05)]: print(nm,v[g_].min(0).round(3),v[g_].max(0).round(3),v[g_].mean(0).round(3),A[g_].mean().round(3))
for z in np.arange(-.45,.45,.06): b=v[(abs(v[:,2]-z)<.01)&(A<.05)];d=v[abs(v[:,2]-z)<.01];len(b) and print(round(z,2),'가운데 앞뒤',b[:,0].min().round(3),b[:,0].max().round(3),'너비',np.abs(d[:,1]).max().round(3))
