# 캐릭터 하나의 몸 만들기: python3 make.py <이름>. <이름>/cfg.py의 값만 바꾸면 됨
import sys,os,trimesh,numpy as np,cv2,json,struct,fast_simplification as fs,scipy.sparse as sp
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt as E
nm=sys.argv[1];os.chdir(nm);sys.path[:0]=['.','..'];import cfg as C
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
m=trimesh.load('tsr.ply',process=False);col=np.asarray(m.visual.vertex_colors)[:,:3].astype(float);src=np.array(m.vertices)
m=max(m.split(only_watertight=False),key=lambda x:len(x.faces));m=trimesh.Trimesh(m.vertices,m.faces[:,::-1],process=True)
col=col[cKDTree(src).query(m.vertices)[1]]
v0=np.array(m.vertices);v0=C.pre(v0) if hasattr(C,'pre') else v0;m.vertices=C.shape(v0.copy()) if hasattr(C,'shape') else v0
def adj(F,n):
    e=np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);A=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)).tocsr();A=((A+A.T)>0).astype(float);return A,np.maximum(np.asarray(A.sum(1)).ravel()[:,None],1)
ext=C.extra(trimesh) if hasattr(C,'extra') else None   # 뽑히지 않은 꼬리 같은 것을 더함
if ext is not None: v0=np.r_[v0,np.array(ext[0].vertices)];m=trimesh.Trimesh(np.r_[np.array(m.vertices),np.array(ext[0].vertices)],np.r_[np.array(m.faces),np.array(ext[0].faces)+len(m.vertices)],process=False);col=np.r_[col,np.tile(np.array(ext[1],float),(len(ext[0].vertices),1))]
trimesh.smoothing.filter_taubin(m,.5,.52,12);v=np.array(m.vertices)
A,D=adj(np.array(m.faces),len(v))
if hasattr(C,'flat'):
    k=C.flat(v)
    for _ in range(40): v[k]=(A@v/D)[k]
V,F=fs.simplify(v.astype(np.float32),np.array(m.faces,dtype=np.int32),target_count=C.tris);V=V.astype(float);F=np.array(F)
near=cKDTree(v).query(V,k=4)[1];cv_=col[near].mean(1);n0=v0[near[:,0]]   # 그림 자리는 옮기기 전 모양에서
q=np.load('fit.npy')
def P(v): s,k,ox,oy,a=q;t=s/(1-k*v[:,0]);return np.stack([ox+v[:,1]*t*a,oy-v[:,2]*t],1)
M=trimesh.Trimesh(V,F,process=False);N=np.array(M.vertex_normals);N=C.fixn(V,N) if hasattr(C,'fixn') else N
# 앞 그림: 바탕 쪽으로 색을 번지게
a=cv2.imread('bare.png');w=(cv2.imread('src.png').min(2)>243).astype(np.uint8);ff=np.zeros((1602,1602),np.uint8);im=w.copy();ff[1:-1,1:-1]=1-w;cv2.floodFill(im,ff,(0,0),2);k=cv2.erode((im!=2).astype(np.uint8),np.ones((9,9)))
i=E(k==0,return_indices=True)[1];b=a[i[0],i[1]];front=np.where(k[...,None]>0,b,cv2.GaussianBlur(b,(0,0),5));S=1024
cv2.imwrite('front.webp',cv2.resize(front,(S,S),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,88])
pf=P(np.where((np.abs(n0-V).sum(1)>.03)[:,None],n0,V));uf=pf/1600
A,D=adj(F,len(V));sn=N.copy()
for _ in range(8): sn=.4*sn+.6*(A@sn/D)
sn/=np.linalg.norm(sn,axis=1,keepdims=True)+1e-9
fb=ss(*getattr(C,'fb',(.12,.62)),sn[:,0])
if hasattr(C,'nofront'): fb=np.where(C.nofront(*V.T),0,fb)
bb=ss(.10,.55,-sn[:,0])*(np.where(C.noback(*V.T),0,1) if hasattr(C,'noback') else 1);HB=os.path.exists('back.webp')
# 옆과 뒤의 색: 모양을 뽑을 때 나온 점 색을, 앞에서 바로 보이는 자리의 그림 색에 맞춤
px=front[np.clip(pf[:,1].astype(int),0,1599),np.clip(pf[:,0].astype(int),0,1599)][:,::-1].astype(float);g=(sn[:,0]>.75)
cv_*=np.median(px[g].sum(1)/np.maximum(cv_[g].sum(1),1));lab=lambda c:cv2.cvtColor((np.clip(c,0,255)/255).astype(np.float32)[None],cv2.COLOR_RGB2LAB)[0]
# 그림에 있는 색 몇 가지로 맞춤: 색조는 그림 색으로, 밝기는 위에서 받는 빛만 조금
fp=front[k>0][::97][:,::-1];fl=lab(fp);cen=cv2.kmeans(fl*[.35,1,1],C.pal,None,(3,60,.1),3,cv2.KMEANS_PP_CENTERS) if 0 else cv2.kmeans((fl*[.35,1,1]).astype(np.float32),C.pal,None,(3,60,.1),3,cv2.KMEANS_PP_CENTERS)
lb,ce=cen[1].ravel(),cen[2];pal=np.array([np.median(fl[lb==i],0) for i in range(C.pal)]);vl=lab(cv_);dd=((vl[:,None]*[.35,1,1]-ce[None])**2).sum(2);w=np.exp(-(dd-dd.min(1,keepdims=True))/60);w/=w.sum(1,keepdims=True)
nl=(w[...,None]*pal).sum(1);nl[:,0]=nl[:,0]*.8+np.clip(vl[:,0],0,100)*.2;nl[:,0]*=.93+.09*np.clip(sn[:,2],-1,1)
cv_=cv2.cvtColor(nl[None].astype(np.float32),cv2.COLOR_LAB2RGB)[0]*255
if hasattr(C,'paint'): cv_=C.paint(V,N,cv_,*([P(V)] if getattr(C,'proj',0) else []))
if hasattr(C,'dark'):   # 옆과 뒤의 점 색에도 같은 그늘: 뒤는 relief 그림에서, 옆은 방향으로
    S=np.load('relief.npy').astype(float)[np.clip(pf[:,1].astype(int),0,1599),np.clip(pf[:,0].astype(int),0,1599)];sv=.84+.17*sn[:,2]+.12*np.abs(sn[:,0]);k_=ss(-.12,-.6,sn[:,0])*(np.where(C.noback(*V.T),0,1) if hasattr(C,'noback') else 1);sv=np.clip(sv*(1-k_)+S*k_,.4,1.06)[:,None];dk_=np.array([C.dark(np.array([[x]]),np.array([[y]]))[0,0] for x,y in pf]);cv_=np.where(sv<1,cv_*sv+dk_*(1-sv),cv_*sv)
lin=lambda x:np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
# 뼈와 무게
J=C.J;names=list(J);I={n:i for i,n in enumerate(names)};W=np.zeros((len(V),len(names)));X,Y,Z=V.T
hd=ss(*C.neck,Z)*(C.headx(X,Y,Z) if hasattr(C,'headx') else 1);r=np.array(C.arm[0]);t_=np.array(C.arm[1])-r;L_=np.linalg.norm(t_);d=t_/L_;ay=np.abs(Y)-r[0];az=Z-r[1];t=(ay*d[0]+az*d[1])/L_;pr=np.abs(-ay*d[1]+az*d[0])
arm=ss(*C.armt,t)*np.clip((C.armr-pr)/.03,0,1)*(1-hd);fore=ss(*C.foret,t);hand=ss(*C.handt,t)
arm=arm*(C.armx(X) if hasattr(C,'armx') else 1)
leg,foot=C.legs(X,Y,Z,cv_);leg=leg*(1-hd)*(1-arm);ear=C.ears(X,Y,Z);hipw=ss(*C.hipz,Z)
W[:,I['head']]=hd*(1-ear)
for s,l in((-1,'L'),(1,'R')):
    on=(Y*s>0);e=on if C.earside else .5
    W[:,I['ear'+l]]=hd*ear*e;W[:,I['arm'+l]]=arm*(1-fore)*on;W[:,I['fore'+l]]=arm*(fore-fore*hand)*on;W[:,I['hand'+l]]=arm*fore*hand*on
    on=ss(-.02,.02,Y*s);W[:,I['leg'+l]]=leg*on*(1-foot);W[:,I['foot'+l]]=leg*on*foot
tl=C.tail(X,Y,Z)
W*=1-tl.sum(1)[:,None]
for i in range(4): W[:,I[f'tail{i}']]=tl[:,i]
r_=np.clip(1-W.sum(1),0,1);W[:,I['hip']]+=r_*hipw;W[:,I['body']]+=r_*(1-hipw)
for _ in range(5): W=.4*W+.6*(A@W/D)
o=np.argsort(-W,1)[:,:4];w4=np.take_along_axis(W,o,1);w4/=w4.sum(1,keepdims=True)
G=lambda a:np.asarray(a)[...,[1,2,0]];off=np.array([0,-V[:,2].min(),0]);pos=G(V)+off;nr=G(N)
bins=b'';views=[];acc=[]
def add(a,ct,ty,tgt=None,mm=False,norm=False):
    global bins
    bins+=b'\0'*(-len(bins)%4);b=a.tobytes();views.append(dict(buffer=0,byteOffset=len(bins),byteLength=len(b),**({'target':tgt} if tgt else {})));bins+=b
    x=dict(bufferView=len(views)-1,componentType=ct,count=len(a),type=ty,**({'normalized':True} if norm else {}))
    if mm:x.update(min=a.min(0).tolist(),max=a.max(0).tolist())
    acc.append(x);return len(acc)-1
cl=np.c_[lin(np.clip(cv_/255,0,1)),.5+.5*fb-.5*bb]
# 파일을 줄임: 자리는 16비트, 방향과 무게는 8비트로(KHR_mesh_quantization, 겉모습 차이 없음)
pq=np.round(np.clip(pos,-1,1)*32767).astype('<i2');nq=np.round(nr/np.maximum(np.linalg.norm(nr,axis=1,keepdims=True),1e-9)*127).astype('i1');wq=np.floor(w4*255).astype(int);wq[:,0]+=255-wq.sum(1);pad=lambda a:np.c_[a,np.zeros((len(a),1),a.dtype)]
def add4(a,ct,ty,mm=False):   # 셋짜리 값은 넷 자리로 맞춰 넣음
    i=add(pad(a),ct,ty,34962,False,True);views[-1]['byteStride']=4*a.dtype.itemsize
    if mm: acc[i].update(min=a.min(0).tolist(),max=a.max(0).tolist())
    return i
big=np.abs(pos).max()>1   # 키가 1을 넘으면 자리만 실수로
at=dict(POSITION=add(pos.astype('<f4'),5126,'VEC3',34962,True) if big else add4(pq,5122,'VEC3',True),NORMAL=add4(nq,5120,'VEC3'),TEXCOORD_0=add(np.round(np.clip(uf,0,1)*65535).astype('<u2'),5123,'VEC2',34962,norm=True),_COL=add((cl*65535).round().astype('<u2'),5123,'VEC4',34962,norm=True),JOINTS_0=add(o.astype('u1'),5121,'VEC4',34962),WEIGHTS_0=add(wq.astype('u1'),5121,'VEC4',34962,norm=True))
idx=add(F.astype('<u2').ravel(),5123,'SCALAR',34963);jp={n:G(np.array(J[n][1],float))+off for n in names};ibm=[]
for n in names: a=np.eye(4);a[:3,3]=-jp[n];ibm.append(a.T.ravel())
ib=add(np.array(ibm,'<f4'),5126,'MAT4')
nodes=[dict(name=n,translation=(jp[n]-(jp[J[n][0]] if J[n][0] else 0)).tolist(),children=[I[c] for c in names if J[c][0]==n]) for n in names]
for n in nodes:
    if not n['children']:del n['children']
nodes.append(dict(name=nm,mesh=0,skin=0));nodes.append(dict(name='root',children=[0,len(names)]))
ims=[]
for f in('front.webp','parts.webp')+(('back.webp',) if HB else ()): b=open(f,'rb').read();bins+=b'\0'*(-len(bins)%4);views.append(dict(buffer=0,byteOffset=len(bins),byteLength=len(b)));bins+=b;ims.append(dict(bufferView=len(views)-1,mimeType='image/webp'))
bins+=b'\0'*(-len(bins)%4)
g=dict(asset=dict(version='2.0'),extensionsUsed=['EXT_texture_webp','KHR_mesh_quantization'],extensionsRequired=['KHR_mesh_quantization'],scene=0,scenes=[dict(nodes=[len(nodes)-1])],nodes=nodes,meshes=[dict(primitives=[dict(attributes=at,indices=idx,material=0)])],skins=[dict(joints=list(range(len(names))),inverseBindMatrices=ib)],
 materials=[dict(name=nm,extras=dict(face=json.load(open('face.json'))),pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=1),emissiveTexture=dict(index=1),**(dict(occlusionTexture=dict(index=2)) if HB else {}))],textures=[dict(extensions=dict(EXT_texture_webp=dict(source=i))) for i in range(len(ims))],images=ims,accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(bins))])
js=json.dumps(g).encode();js+=b' '*(-len(js)%4)
open(f'../web/{nm}.glb','wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(bins))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(bins),0x004E4942)+bins);print(nm,'점',len(V),'삼각형',len(F),len(bins)//1024,'KB')
