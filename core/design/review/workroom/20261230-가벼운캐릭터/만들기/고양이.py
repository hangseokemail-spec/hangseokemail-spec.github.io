import trimesh,numpy as np,cv2,json,struct,fast_simplification as fs
from scipy.spatial import cKDTree
from scipy.interpolate import splprep,splev
m=trimesh.load('tsr.ply',process=False)
m=max(m.split(only_watertight=False),key=lambda x:len(x.faces)); m=trimesh.Trimesh(m.vertices,m.faces[:,::-1],process=True)
v=np.array(m.vertices)
z=v[:,2];k=np.clip((-.17-z)/.05,0,1);lim=-.055-0*z
v[:,0]=np.where(v[:,0]<lim,v[:,0]*(1-k)+lim*k,v[:,0])
m.vertices=v
st=(v[:,0]<=lim+.03)&(z<-.17)
trimesh.smoothing.filter_taubin(m,.5,.52,12)
# 밀어 넣은 자리만 더 매끈하게
v=np.array(m.vertices);A=trimesh.graph.edges_to_coo(m.edges_unique,count=len(v)).tocsr();A=A+A.T;dg=np.asarray(A.sum(1)).ravel()
for _ in range(60): v[st]=(A@v/dg[:,None])[st]
c_=np.clip((.088-np.abs(v[:,1]))/.05,0,1);zm=-.340+.38*np.clip(v[:,0]-.02,0,.4)**2+.55*np.clip(.0-v[:,0],0,.3)**2+1.2*v[:,1]**2;v[:,2]=np.where((v[:,0]<.28)&(v[:,2]<zm),v[:,2]*(1-c_)+zm*c_,v[:,2])   # 가랑이와 엉덩이 밑을 그릇처럼 둥글게
fc=(v[:,0]>.12)&(v[:,2]>.1)&(v[:,2]<.36)&~((np.abs(v[:,1])<.075)&(v[:,2]<.235))
for _ in range(45): v[fc]=(A@v/dg[:,None])[fc]
nz0=len(v)
V,F=fs.simplify(v.astype(np.float32),np.array(m.faces,dtype=np.int32),target_count=8000);V=V.astype(float)
q=np.load('fit.npy')
def P(v):
    s,k,ox,oy,a=q;t=s/(1-k*v[:,0]);return np.stack([ox+v[:,1]*t*a,oy-v[:,2]*t],1)
def invP(px,py,x): s,k,ox,oy,a=q;t=s/(1-k*x);return np.stack([x,(px-ox)/t/a,(oy-py)/t],-1)
# 꼬리: 두 그림의 꼬리 길을 따라 새로 만든 관
c=600;pts=np.array([[330,398],[352,446],[395,468],[445,452],[480,415],[492,402]])*1600/600
xs=np.array([-.0,-.13,-.19,-.17,-.12,-.10]);C=np.array([invP(p[0],p[1],x) for p,x in zip(pts,xs)])
tck,_=splprep(C.T,s=0,k=3);T=np.linspace(0,1,34);c3=np.array(splev(T,tck)).T;d=np.array(splev(T,tck,der=1)).T;d/=np.linalg.norm(d,axis=1)[:,None]
R=np.interp(T,[0,.15,.5,.8,.93,1],[.050,.055,.062,.062,.045,.0]);R=np.where(T>.8,.062*np.sqrt(np.clip(1-((T-.8)/.2)**2,0,1)),R)
tv=[];N=18
up=np.array([1.,0,0])
for i in range(34):
    a=np.cross(d[i],up);a/=np.linalg.norm(a);b=np.cross(d[i],a)
    for j in range(N):
        t=2*np.pi*j/N;r=R[i]*(1+.05*np.sin(3*t+i*1.3)*(T[i]>.55));tv.append(c3[i]+r*(np.cos(t)*a+np.sin(t)*b))
tv=np.array(tv);tf=[]
for i in range(33):
    for j in range(N):
        a,b,c_,e=i*N+j,i*N+(j+1)%N,(i+1)*N+j,(i+1)*N+(j+1)%N;tf+=[[a,b,c_],[b,e,c_]]
tm=trimesh.Trimesh(tv,tf,process=False)
if (np.array(tm.vertex_normals)*(tv-np.repeat(c3,N,0))).sum()<0: tf=[t[::-1] for t in tf]
nb=len(V);V=np.vstack([V,tv]);F=np.vstack([F,np.array(tf)+nb]);tT=np.repeat(T,N)
ng=len(V)
_,ti=None,None
bm=trimesh.Trimesh(V[:nb],F[(F<nb).all(1)],process=False)
def surf(px,py):   # 그림의 한 점이 닿는 얼굴 앞면의 깊이
    x=np.full(len(px),.3)
    P0_=invP(px,py,np.full(len(px),.6));P1_=invP(px,py,np.full(len(px),0.));d=P1_-P0_
    loc,ray,_t=bm.ray.intersects_location(P0_,d,multiple_hits=False);o=np.full((len(px),3),np.nan);o[ray]=loc;return o
gv,gf=[],[]
def tube(path,r,closed=False,n=8):
    path=np.array(path);k=len(path);b0=sum(len(g) for g in gv);vs=[]
    for i in range(k):
        t_=path[(i+1)%k]-path[i-1] if closed else path[min(i+1,k-1)]-path[max(i-1,0)];t_=t_/np.linalg.norm(t_);a=np.cross(t_,[1,0,.01]);a/=np.linalg.norm(a) if np.linalg.norm(a)>.05 else 1
        if np.linalg.norm(a)<.5:a=np.cross(t_,[0,0,1]);a/=np.linalg.norm(a)
        b=np.cross(t_,a)
        for j in range(n): q_=2*np.pi*j/n;vs.append(path[i]+r*(np.cos(q_)*a+np.sin(q_)*b))
    for i in range(k if closed else k-1):
        for j in range(n):
            a,b,c_,e=b0+i*n+j,b0+i*n+(j+1)%n,b0+((i+1)%k)*n+j,b0+((i+1)%k)*n+(j+1)%n;gf.extend([[a,b,c_],[b,e,c_]])
    gv.append(np.array(vs))
rim={}
for sd,cx in((-1,600),(1,952)):
    q_=np.linspace(0,2*np.pi,40,endpoint=False);px,py=cx+116*np.cos(q_),433+116*np.sin(q_)
    sp_=surf(px,py);ok=~np.isnan(sp_[:,0]);G_=np.c_[px,py,np.ones(40)];cf=np.linalg.lstsq(G_[ok],sp_[ok,0],rcond=None)[0]
    cf[0]*=.75;cf[1]*=.6;dep=G_@cf;dep+=np.nanmax(sp_[:,0]-dep)*.8+.004;rim[sd]=invP(px,py,dep);tube(rim[sd],.0098,True)
    o_=rim[sd][0 if sd>0 else 20];zt=o_[2]+.012
    side=V[:nb][(np.abs(V[:nb,2]-zt)<.018)&(V[:nb,1]*sd>.1)]
    xs_=np.linspace(o_[0],.08,12);ys_=[]
    for x_ in xs_: near=side[np.abs(side[:,0]-x_)<.02];ys_.append(np.abs(near[:,1]).max()+.005 if len(near) else np.nan)
    ys_=np.array(ys_);ys_[0]=abs(o_[1]);ys_=np.where(np.isnan(ys_),np.interp(np.arange(12),np.nonzero(~np.isnan(ys_))[0],ys_[~np.isnan(ys_)]),ys_);ys_=np.maximum(ys_,abs(o_[1]))
    ys_=np.maximum(ys_,np.convolve(np.pad(ys_,1,'edge'),[.25,.5,.25],'valid'));path=np.c_[xs_,sd*ys_,np.linspace(o_[2],zt,12)];tube(path,.0072)
a_=rim[-1][0];b_=rim[1][20];u_=np.linspace(0,1,9)[:,None];br_=a_*(1-u_)+b_*u_;br_[:,2]+=.022*np.sin(np.pi*u_[:,0]);br_[:,0]+=.02*np.sin(np.pi*u_[:,0]);tube(br_,.009)
gv=np.vstack(gv);gf=np.array(gf);tg=trimesh.Trimesh(gv,gf,process=False)
V=np.vstack([V,gv]);F=np.vstack([F,gf+ng]);print('안경',len(gf))
M=trimesh.Trimesh(V,F,process=False);nrm=np.array(M.vertex_normals)
# 두 그림: 바탕 쪽으로 색을 번지게 해 가장자리에 흰 줄이 안 생기게
def cut(fn):
    a=cv2.imread(fn);w=(a.min(2)>243).astype(np.uint8);ff=np.zeros((1602,1602),np.uint8);im=w.copy();ff[1:-1,1:-1]=1-w;cv2.floodFill(im,ff,(0,0),2);k=cv2.erode((im!=2).astype(np.uint8),np.ones((9,9)));return a,k
def spread(a,k):
    from scipy.ndimage import distance_transform_edt as E
    i=E(k==0,return_indices=True)[1];b=a[i[0],i[1]];g=cv2.GaussianBlur(b,(0,0),5);return np.where(k[...,None]>0,b,g)
fa,fk=cut('bare.png');ba,bk=cut('back.png');bb=lambda k:(np.nonzero(k)[1].min(),np.nonzero(k)[1].max(),np.nonzero(k)[0].min(),np.nonzero(k)[0].max())
fb,kb=bb(fk),bb(bk);print(fb,kb)
# 뒤 그림에서 몸에 겹친 꼬리를 털색으로 메운 판은 몸에, 원래 판은 꼬리에
tailm=np.zeros((1600,1600),np.uint8);tl=(np.array([[318,405],[290,440],[240,470],[180,480],[130,455],[108,420]])*1600/600).astype(np.int32);cv2.polylines(tailm,[tl],False,1,190)
body=ba.astype(float).copy();c0=796;mi=body.copy();mi[:,:c0]=body[:,c0:2*c0][:,::-1];mk=bk.copy();mk[:,:c0]=bk[:,c0:2*c0][:,::-1]
yy=ss_=np.clip((np.arange(1600)-960)/80,0,1)[:,None,None];body=body*(1-yy)+mi*yy;bk2=np.where(yy[...,0]>.5,mk,bk).astype(np.uint8)
dk=cv2.dilate((ba.max(2)<175).astype(np.uint8),np.ones((15,15)));bk2[dk>0]=0
S=1024
imgs=[spread(fa,fk),spread(body.astype(np.uint8),bk2)]
# 등과 뒤통수: 털 결을 또렷하게, 목 아래와 등줄기와 엉덩이에 옅은 그늘
b_=imgs[1].astype(float);hp=b_-cv2.GaussianBlur(b_,(0,0),22);h1=hp.mean(2,keepdims=True)
yy,xx=np.mgrid[0:1600,0:1600].astype(float);G2=lambda x,y,sx,sy:np.exp(-((xx-x)/sx)**2-((yy-y)/sy)**2)
tf_=np.zeros((1600,1600),np.float32)   # 가슴 털과 같은 뭉친 털끝을 몇 가닥만
for x0,y0,l_,w_ in [(800,470,62,30),(728,440,50,24),(872,440,50,24),(700,560,46,22),(900,560,46,22),(800,600,56,26),(620,520,40,20),(980,520,40,20),
                    (800,850,66,32),(722,830,52,26),(878,830,52,26),(655,815,42,20),(945,815,42,20),(760,950,48,24),(842,950,48,24),(800,1050,44,22),(640,1000,38,18),(960,1000,38,18),(690,1110,40,20),(910,1110,40,20)]:
    ln=(x0-800)*.10;U=np.linspace(0,1,16)
    for sg in(-1,1): 
        p=np.array([[x0+sg*w_*np.cos(u*np.pi/2)**.8+ln*u,y0+l_*u] for u in U]);
        for i in range(15): cv2.line(tf_,tuple(int(v*8) for v in p[i]),tuple(int(v*8) for v in p[i+1]),float(.25+.75*U[i]),4+int(4*U[i]),cv2.LINE_AA,3)
tf_=cv2.GaussianBlur(tf_,(0,0),2.4);inr=np.clip((cv2.distanceTransform(bk2,cv2.DIST_L2,5)-14)/40,0,1);tf_*=inr
sd=.20*G2(800,790,330,55)+.05*G2(800,1010,90,190)+.13*G2(800,1290,260,80)+.10*(1-np.clip(cv2.distanceTransform(bk2,cv2.DIST_L2,5)/70,0,1))
b_=(b_+h1*2.1-tf_[...,None]*np.array([34,36,20.]))*(1-sd[...,None]*np.array([1.15,1.05,.62]));imgs[1]=b_.clip(0,255).astype(np.uint8)
cv2.imwrite('t_front.png',cv2.resize(imgs[0],(S,S),interpolation=cv2.INTER_AREA));cv2.imwrite('t_back.png',cv2.resize(imgs[1],(S,S),interpolation=cv2.INTER_AREA))
# 앞뒤 자리
pf=P(V);uf=pf/1600
T2=np.where(T<.5,.5+(.5-T)*.5,T);c4=np.array(splev(T2,tck)).T;d4=np.array(splev(T2,tck,der=1)).T
for i in range(34):
    e=d4[i][[1,2]];e=e/np.linalg.norm(e);nn=np.array([-e[1],e[0]])
    for j in range(N):
        k=nb+i*N+j;t_=2*np.pi*j/N;w=R[i]*.86*np.cos(t_)*(1 if i else 1)
        # 관의 둘레를 그림 속 꼬리의 폭에 맞춤
        rel=tv[i*N+j]-c3[i];dd=d[i][[1,2]];dd=dd/np.linalg.norm(dd);w=rel[1]*-dd[1]+rel[2]*dd[0]
        p=c4[i].copy();p[1]+=nn[0]*w*.82;p[2]+=nn[1]*w*.82;uf[k]=P(p[None])[0]/1600
pb=np.stack([1600-pf[:,0],pf[:,1]],1)
pb[:,0]=(pb[:,0]-(1600-fb[1]))/(fb[1]-fb[0])*(kb[1]-kb[0])+kb[0];pb[:,1]=(pb[:,1]-fb[2])/(fb[3]-fb[2])*(kb[3]-kb[2])+kb[2]
ub=pb/1600
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
# 뼈
J=dict(hip=(None,[.13,0,-.30]),body=('hip',[.13,0,-.27]),head=('body',[.12,0,.045]),earL=('head',[.1,-.17,.36]),earR=('head',[.1,.17,.36]),
 armL=('body',[.12,-.165,.0]),foreL=('armL',[.115,-.238,-.042]),handL=('foreL',[.105,-.325,-.093]),armR=('body',[.12,.165,.0]),foreR=('armR',[.115,.238,-.042]),handR=('foreR',[.105,.325,-.093]),
 legL=('hip',[.13,-.12,-.33]),footL=('legL',[.13,-.12,-.435]),legR=('hip',[.13,.12,-.33]),footR=('legR',[.13,.12,-.435]),glasses=('head',[.3,0,.23]))
names=list(J)
for i in range(4):
    p=np.array(splev([0,.3,.55,.78][i],tck));J[f'tail{i}']=(f'tail{i-1}' if i else 'hip',p.tolist());names.append(f'tail{i}')
W=np.zeros((len(V),len(names)));I={n:i for i,n in enumerate(names)}
X,Y,Z=V.T;tl=(np.arange(len(V))>=nb)&(np.arange(len(V))<ng);gl=np.arange(len(V))>=ng
hd=ss(.02,.075,Z);ay=np.abs(Y)-.19;az=Z+.015;t=ay*.86-az*.51;pr=np.abs(ay*.51+az*.86)
arm=ss(-.025,.055,t)*np.clip((.082+.09*ss(.07,.15,t)-pr)/.035,0,1)*(1-hd)*ss(-.27,-.2,Z);fore=ss(.015,.085,t);hand=ss(.125,.185,t);foot=ss(-.405,-.455,Z)
leg=ss(-.29,-.39,Z)*(1-hd)
ear=ss(.33,.41,Z)*ss(.09,.16,np.abs(Y))
hipw=ss(-.2,-.33,Z)
W[:,I['head']]=hd*(1-ear);
for s,l in((-1,'L'),(1,'R')):
    on=ss(-.02,.02,Y*s) if 1 else 0
    W[:,I['ear'+l]]=hd*ear*(Y*s>0);W[:,I['arm'+l]]=arm*(1-fore)*(Y*s>0);W[:,I['fore'+l]]=arm*(fore-hand)*(Y*s>0);W[:,I['hand'+l]]=arm*hand*(Y*s>0);W[:,I['leg'+l]]=leg*on*(1-foot);W[:,I['foot'+l]]=leg*on*foot
r=np.clip(1-W.sum(1),0,1);W[:,I['hip']]+=r*hipw;W[:,I['body']]+=r*(1-hipw)
W[gl]=0;W[gl,I['glasses']]=1;W[tl]=0;B=[0,.3,.55,.78]
for i in range(4):
    a=ss(B[i]-.12,B[i]+.12,tT) if i else np.ones_like(tT);b=ss(B[i+1]-.12,B[i+1]+.12,tT) if i<3 else 0;W[tl,I[f'tail{i}']]=a*(1-b)
W/=W.sum(1,keepdims=True)
nE=len(V);E_=np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);import scipy.sparse as sp
AD=sp.coo_matrix((np.ones(len(E_)),(E_[:,0],E_[:,1])),(nE,nE)).tocsr();AD=((AD+AD.T)>0).astype(float);DG=np.maximum(np.asarray(AD.sum(1)).ravel()[:,None],1)
for _ in range(6): W[:nb]=(.4*W+.6*(AD@W/DG))[:nb]
wa=W[:,[I[a+b] for a in('arm','fore','hand') for b in'LR']].sum(1);prof=np.interp(Z,[-.26,-.16,-.08,0,.04],[.215,.192,.15,.10,.09])
fx=-np.sign(Y)*np.clip(np.abs(Y)-prof,0,.17)*ss(.13,.03,t)*ss(.0,-.05,Z-.0*Y)*ss(-.27,-.2,Z);fx[nb:]=0
for _ in range(3): fx[:nb]=(.5*fx+.5*(AD@fx)/DG[:,0])[:nb]
blend=ss(-.45,.25,nrm[:,0]);blend[tl]=1;blend[gl]=2
sn=nrm.copy()
for _ in range(10): sn[:nb]=(.4*sn+.6*(AD@sn/np.maximum(DG,1)))[:nb]
sn/=np.linalg.norm(sn,axis=1,keepdims=True)+1e-9;sdw=ss(.66,.30,np.abs(sn[:,0]));sdw[nb:]=0;sdw[tl]=1-ss(.60,.74,tT)
blend[:nb]=ss(-.4,.3,sn[:nb,0])
o=np.argsort(-W,1)[:,:4];w4=np.take_along_axis(W,o,1);w4/=w4.sum(1,keepdims=True)
# three.js 축: 오른쪽 x=Y, 위 y=Z, 앞 z=X
G=lambda a:np.asarray(a)[...,[1,2,0]]
base=V[:,2].min();off=np.array([0,-base,0])
pos=G(V)+off;nr=G(nrm)
np.savez('rig.npz',pos=pos)
bins=b'';views=[];acc=[]
def add(a,ct,ty,tgt=None,mm=False,norm=False):
    global bins
    bins+=b'\0'*(-len(bins)%4);b=a.tobytes();views.append(dict(buffer=0,byteOffset=len(bins),byteLength=len(b),**({'target':tgt} if tgt else {})));bins+=b
    x=dict(bufferView=len(views)-1,componentType=ct,count=len(a),type=ty,**({'normalized':True} if norm else {}))
    if mm:x.update(min=a.min(0).tolist(),max=a.max(0).tolist())
    acc.append(x);return len(acc)-1
pq=np.round(pos*32767).astype('<i2');nq=np.round(nr/np.maximum(np.linalg.norm(nr,axis=1,keepdims=True),1e-9)*127).astype('i1');wq=np.floor(w4/w4.sum(1,keepdims=True)*255).astype(int);wq[:,0]+=255-wq.sum(1)
def add4(a,ct,ty,mm=False):
    i=add(np.c_[a,np.zeros((len(a),1),a.dtype)],ct,ty,34962,False,True);views[-1]['byteStride']=4*a.dtype.itemsize
    if mm: acc[i].update(min=a.min(0).tolist(),max=a.max(0).tolist())
    return i
FB=np.stack([blend,fx,sdw],1);print('범위',np.abs(pos).max(),uf.min(),uf.max(),ub.min(),ub.max(),FB.min(0),FB.max(0));u2=lambda a:np.round(np.clip(a,0,1)*65535).astype('<u2');ok=lambda a:a.min()>=0 and a.max()<=1
uv=lambda a:add(u2(a),5123,'VEC2',34962,norm=True) if ok(a) else add(a.astype('<f4'),5126,'VEC2',34962)
at=dict(POSITION=add(pos.astype('<f4'),5126,'VEC3',34962,True) if np.abs(pos).max()>1 else add4(pq,5122,'VEC3',True),NORMAL=add4(nq,5120,'VEC3'),TEXCOORD_0=uv(uf),TEXCOORD_1=uv(ub),_FB=add4(u2(FB),5123,'VEC3') if ok(FB) else add(FB.astype('<f4'),5126,'VEC3',34962),JOINTS_0=add(o.astype('u1'),5121,'VEC4',34962),WEIGHTS_0=add(wq.astype('u1'),5121,'VEC4',34962,norm=True))
idx=add(F.astype('<u2').ravel(),5123,'SCALAR',34963)
jp={n:G(np.array(J[n][1]))+off for n in names};ibm=[]
for n in names: a=np.eye(4);a[:3,3]=-jp[n];ibm.append(a.T.ravel())
ib=add(np.array(ibm,'<f4'),5126,'MAT4')
nodes=[dict(name=n,translation=(jp[n]-(jp[J[n][0]] if J[n][0] else 0)).tolist(),children=[I[c] for c in names if J[c][0]==n]) for n in names]
for n in nodes:
    if not n['children']:del n['children']
nodes.append(dict(name='cat',mesh=0,skin=0));nodes.append(dict(name='root',children=[0,len(names)]))

dt=cv2.imread('noglass.png')[170:298,690:818].astype(float);dt=dt-cv2.GaussianBlur(dt,(0,0),14)+128;dt=np.vstack([np.hstack([dt,dt[:,::-1]]),np.hstack([dt[::-1],dt[::-1,::-1]])]);cv2.imwrite('t_fur.png',dt)
ims=[]
for f,qv in(('t_front.png',88),('t_back.png',84),('t_fur.png',70),('t_parts.png',90)):
    (f!='t_parts.png') and cv2.imwrite(f[:-4]+'.webp',cv2.imread(f),[cv2.IMWRITE_WEBP_QUALITY,qv]);b=open(f[:-4]+'.webp','rb').read();bins+=b'\0'*(-len(bins)%4);views.append(dict(buffer=0,byteOffset=len(bins),byteLength=len(b)));bins+=b;ims.append(dict(bufferView=len(views)-1,mimeType='image/webp'))
bins+=b'\0'*(-len(bins)%4)
g=dict(asset=dict(version='2.0'),extensionsUsed=['EXT_texture_webp','KHR_mesh_quantization'],extensionsRequired=['KHR_mesh_quantization'],scene=0,scenes=[dict(nodes=[len(nodes)-1])],nodes=nodes,meshes=[dict(primitives=[dict(attributes=at,indices=idx,material=0)])],skins=[dict(joints=list(range(len(names))),inverseBindMatrices=ib)],
 materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=1),emissiveTexture=dict(index=1,texCoord=1),normalTexture=dict(index=2),occlusionTexture=dict(index=3))],textures=[dict(extensions=dict(EXT_texture_webp=dict(source=i))) for i in range(4)],images=ims,accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(bins))])
js=json.dumps(g).encode();js+=b' '*(-len(js)%4)
open('../two/web/cat8.glb','wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(bins))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(bins),0x004E4942)+bins)
print(len(V),len(F),len(bins)//1024,'KB',[v['byteLength']//1024 for v in views])
cv2.imwrite('tx.jpg',np.hstack([cv2.imread('t_front.png'),cv2.imread('t_back.png')])[::2,::2])
