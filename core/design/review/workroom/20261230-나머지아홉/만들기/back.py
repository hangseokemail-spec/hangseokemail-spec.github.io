# 뒷모습 덧그림(앞그림과 같은 자리, 투명): 뒤에서 봐도 누구인지 아는 것 하나와 결, 옅은 그늘
import sys,os,numpy as np,cv2
from PIL import Image
os.chdir(sys.argv[1]);sys.path[:0]=['.','..'];import cfg as C
yy,xx=np.mgrid[0:1600,0:1600].astype(np.float32);A=np.zeros((1600,1600,4),np.float32)   # 곱한 색
def over(rgb,al):
    al=np.clip(al,0,1)[...,None];A[...,:3]=np.asarray(rgb,np.float32)*al+A[...,:3]*(1-al);A[...,3:]=al+A[...,3:]*(1-al)
G=lambda x,y,sx,sy:np.exp(-((xx-x)/sx)**2-((yy-y)/sy)**2)
def tufts(L,c,k,blur=2.2):   # (x, y, 길이, 너비) 뭉친 털끝
    t=np.zeros((1600,1600),np.float32);U=np.linspace(0,1,16)
    for x0,y0,l,w in L:
        for sg in(-1,1):
            p=[(int(8*(x0+sg*w*np.cos(u*np.pi/2)**.8+(x0-C.cx)*.1*u)),int(8*(y0+l*u))) for u in U]
            for i in range(15): cv2.line(t,p[i],p[i+1],float(.2+.8*U[i]),4+int(4*U[i]),cv2.LINE_AA,3)
    over(c,cv2.GaussianBlur(t,(0,0),blur)*k)
def relief():   # 뒤에서 본 모양의 방향과 깊이로 그늘을 셈: 둥근 느낌은 가장자리와 밑이, 겹친 자리는 골이 만듦
    import trimesh
    m=max(trimesh.load('tsr.ply',process=False).split(only_watertight=False),key=lambda x:len(x.faces));v=np.array(m.vertices);v=C.shape(v) if hasattr(C,'shape') else v
    m=trimesh.Trimesh(v,m.faces[:,::-1],process=False)
    if hasattr(C,'extra') and not hasattr(C,'free'): m=trimesh.util.concatenate([m,C.extra(trimesh)[0]])
    trimesh.smoothing.filter_taubin(m,.5,.52,12);v=np.array(m.vertices);n=np.array(m.vertex_normals);f=np.array(m.faces);s,k,ox,oy,q=np.load('fit.npy');t=s/(1-k*v[:,0]);p=np.stack([ox+v[:,1]*t*q,oy-v[:,2]*t],1)/2
    R=np.zeros((800,800,4),np.float32);fn=n[f].mean(1);fv=v[f].mean(1);
    for i in np.argsort(-fv[:,0]):
        if fn[i,0]<.05: cv2.fillConvexPoly(R,(p[f[i]]*8).round().astype(np.int32),(float(fn[i,0]),float(fn[i,2]),float(fv[i,0]),1.),cv2.LINE_8,3)
    M=R[...,3];g=lambda a,r:cv2.GaussianBlur(a*M,(0,0),r)/np.maximum(cv2.GaussianBlur(M,(0,0),r),1e-3)
    fc,up,d=g(-R[...,0],4),g(R[...,1],4),g(R[...,2],1.5);oc=sum(np.clip((d-g(d,r))*k,0,1) for r,k in((9,9.),(26,5.)));S=.72+.30*np.clip(fc,.34,1)+.17*up-.6*np.clip(oc,0,.8);S=cv2.GaussianBlur(S,(0,0),2.5)
    ix=__import__('scipy.ndimage',fromlist=['x']).distance_transform_edt(M<.5,return_indices=True)[1];S=cv2.resize(S[ix[0],ix[1]],(1600,1600));np.save('relief.npy',S.astype(np.float16));return S
C.back(over,G,tufts,xx,yy,cv2)
if hasattr(C,'dark'): S=relief();over(C.dark(xx,yy),np.clip(1-S,0,.7));over((255,255,255),np.clip(S-1,0,.2))
al=A[...,3:];rgb=np.where(al>.002,A[...,:3]/np.maximum(al,.002),0);im=cv2.resize(np.dstack([rgb*al,al*255]),(1024,1024),interpolation=cv2.INTER_AREA);al=im[...,3:]/255;im[...,:3]=np.where(al>.002,im[...,:3]/np.maximum(al,.002),0)
Image.fromarray(im.clip(0,255).astype(np.uint8),'RGBA').save('back.webp',quality=82,method=6);print('뒤',os.path.getsize('back.webp')//1024,'KB')
