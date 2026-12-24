# 세모 모으기, 부르기, 색 옮기기
import numpy as np,subprocess,os,time
from PIL import Image,ImageDraw,ImageFont
F=os.environ.get('P9FONT','/tmp/p9/fonts/');HERE=os.environ.get('P9OUT','/tmp/p9/t/')   # 글꼴 폴더(구글 글꼴의 ttf)와 결과 폴더. 같은 폴더에 pt가 있어야 한다: g++ -Ofast -march=native -fopenmp -std=c++17 pt.cpp -o pt
def lin(h):
    h=h.lstrip('#');v=np.array([int(h[i:i+2],16)/255 for i in(0,2,4)]);return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
class S:
    def __init__(s):s.t=[];s.p=[];s.m=[]
    def set(s,**k):
        for a,v in k.items():s.p.append(a+' '+' '.join(map(str,np.atleast_1d(v))))
    def mat(s,t=0,rough=.5,ior=1.31,b1=(0,0),b2=(0,0),tr=0,sheen=0,ab=(0,0,0)):
        s.p.append('mat '+' '.join(map(str,[t,rough,ior,*b1,*b2,tr,sheen,*ab])));s.m.append(t);return len(s.m)-1
    def add(s,V,f,c,m,smooth=False,N=None):
        V=np.asarray(V,np.float32);f=np.asarray(f);n=len(f);o=np.empty((n,22),np.float32);a,b,d=V[f[:,0]],V[f[:,1]],V[f[:,2]];o[:,:9]=np.c_[a,b,d];g=np.cross(b-a,d-a)
        if smooth or N is not None:
            if N is None:
                N=np.zeros_like(V)
                for k in range(3):np.add.at(N,f[:,k],g)
            N=N/(np.linalg.norm(N,axis=1)[:,None]+1e-20);o[:,9:18]=np.c_[N[f[:,0]],N[f[:,1]],N[f[:,2]]]
        else:g=g/(np.linalg.norm(g,axis=1)[:,None]+1e-20);o[:,9:18]=np.c_[g,g,g]
        o[:,18:21]=c;o[:,21]=m;s.t.append(o)
    def tube(s,P,r,c,m,k=6):   # P: 가닥 수×점 수×3, 모두 같은 점 수
        P=np.asarray(P,np.float32);n,q,_=P.shape;t=np.gradient(P,axis=1);t/=np.linalg.norm(t,axis=2)[...,None]+1e-12;up=np.array([.13,.21,1.]);u=np.cross(t,up);u/=np.linalg.norm(u,axis=2)[...,None]+1e-9;w=np.cross(u,t)
        a=np.arange(k)*2*np.pi/k;N=u[:,:,None]*np.cos(a)[None,None,:,None]+w[:,:,None]*np.sin(a)[None,None,:,None];r=np.broadcast_to(np.asarray(r,np.float32),(n,q));V=P[:,:,None]+N*r[:,:,None,None]
        i,j,e=np.meshgrid(np.arange(n),np.arange(q-1),np.arange(k),indexing='ij');I=lambda j,e:((i*q+j)*k+e%k).ravel();f=np.r_[np.c_[I(j,e),I(j+1,e),I(j+1,e+1)],np.c_[I(j,e),I(j+1,e+1),I(j,e+1)]]
        c=np.asarray(c);c=np.tile(np.repeat(c,(q-1)*k,0),(2,1)) if c.ndim==2 else c
        s.add(V.reshape(-1,3),f,c,m,N=N.reshape(-1,3))
    def grid(s,V,h,w,c,m,smooth=True):
        i,j=np.meshgrid(np.arange(h-1),np.arange(w-1),indexing='ij');a=(i*w+j).ravel();f=np.r_[np.c_[a,a+1,a+w+1],np.c_[a,a+w+1,a+w]];s.add(V,f,c,m,smooth)
    def plane(s,z,sz,c,m):s.add([(-sz,-sz,z),(sz,-sz,z),(sz,sz,z),(-sz,sz,z)],[(0,1,2),(0,2,3)],c,m)
    def render(s,name,scale=1,spp=64,vol=None):
        T=np.concatenate(s.t);p=HERE+name;open(p+'.txt','w').write('\n'.join(s.p))
        with open(p+'.bin','wb') as f:
            f.write(np.int32(len(T)).tobytes());f.write(T.tobytes())
            if vol:G,lo,hi=vol;f.write(np.int32(G.shape[::-1]).tobytes());f.write(np.float32([*lo,*hi]).tobytes());f.write(np.float32(G).tobytes())
        W,H=round(1366*scale),round(1024*scale);t=time.time();subprocess.check_call([HERE+'pt',p+'.txt',p+'.bin',p+'.raw',str(W),str(H),str(spp)]);print(name,round(time.time()-t),'s');os.remove(p+'.bin')
        A=np.fromfile(p+'.raw',np.float32).reshape(H,W,3);np.save(p+'.npy',A);return A
def tone(A,ex=1,sh=.72,sat=1.0,desat=.12):
    """밝은 곳만 눌러 담는다. sh 아래는 그대로"""
    A=A*ex;m=A.max(2,keepdims=True);k=np.where(m>sh,sh+(1-sh)*(1-np.exp(-(m-sh)/(1-sh))),m);B=A*k/np.maximum(m,1e-6);g=np.clip((m-1)/(m+3),0,1);B=B*(1-g)+k*g
    l=(B*[.2126,.7152,.0722]).sum(2,keepdims=True);B=np.clip(l+(B-l)*sat,0,1);return np.where(B<=.0031308,B*12.92,1.055*B**(1/2.4)-.055)
def save(B,p,q=88):
    rng=np.random.default_rng(1);Image.fromarray(np.uint8(np.clip(B*255+rng.uniform(0,1,B.shape),0,255))).save(p,quality=q,subsampling=0 if q>85 else 2)
def glyph(t,font,px,W,H,at=(.5,.5),ls=0):
    f=ImageFont.truetype(F+font+'.ttf',px);im=Image.new('L',(W,H));d=ImageDraw.Draw(im);bb=d.textbbox((0,0),t,font=f);d.text((W*at[0]-(bb[0]+bb[2])/2,H*at[1]-(bb[1]+bb[3])/2),t,255,font=f);return np.asarray(im)>127
