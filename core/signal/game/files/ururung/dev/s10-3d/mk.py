# 형태식 → 낮은 삼각형 → 펼친 그림. python mk.py 이름 [그림크기]   (모델은 m_이름.py 의 P 와 AO/마감)
import sys,os,time,pickle,json,importlib;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,bmesh,numpy as np
from sdf import *
from skimage.measure import marching_cubes
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as CC
from scipy import ndimage as ndi;from PIL import Image
import numba as nb,multiprocessing as mp
name=sys.argv[1];S=int(sys.argv[2]) if len(sys.argv)>2 else 512;SS=S*2
M=importlib.import_module('m_'+name);P=M.P;OUT=os.environ.get('OUT','/home/user/k10/out')+'/';t0=time.time()
OPT=getattr(M,'OPT',{});COOL=np.array(OPT.get('cool',(.55,.62,.62)),np.float32);GY=OPT.get('gy',.14);BR=OPT.get('br',.10);FLAT=set(OPT.get('flat',()));GRP=OPT.get('grp',{})
bpy.ops.wm.read_factory_settings(use_empty=True);low={}
for n,q in P.items():
    f,c,h,lo,hi,tri,uvs=q[:7];lo=np.array(lo)+h*np.array([.371,.413,.287]);N=np.ceil((np.array(hi)-lo)/h).astype(int)+1
    g=np.stack(np.meshgrid(*[lo[i]+np.arange(N[i])*h for i in range(3)],indexing='ij'),-1).astype(np.float32);v=f(g)
    if min(v[0].min(),v[-1].min(),v[:,0].min(),v[:,-1].min(),v[...,0].min(),v[...,-1].min())<0:print('!! 상자 밖',n)
    vs,fs,_,_=marching_cubes(v,0,spacing=(h,)*3);vs=vs+lo;fs=fs[:,::-1]
    k,lb=CC(coo_matrix((np.ones(len(fs)*2),(np.r_[fs[:,0],fs[:,1]],np.r_[fs[:,1],fs[:,2]])),shape=(len(vs),)*2),False);cnt=np.bincount(lb);kp=cnt>(.0 if n in OPT.get('many',()) else .06)*cnt.max();fs=fs[kp[lb[fs[:,0]]]]
    u,fs=np.unique(fs,return_inverse=True);vs=vs[u];fs=fs.reshape(-1,3);a,b,cc=vs[fs[:,0]],vs[fs[:,1]],vs[fs[:,2]]
    if np.einsum('ij,ij->i',a,np.cross(b,cc)).sum()<0:fs=fs[:,::-1]
    me=bpy.data.meshes.new(n);me.from_pydata(vs[:,[0,2,1]]*[1,-1,1],[],fs.tolist());o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=h*.12);bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=h*.02);bmesh.ops.triangulate(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    for _ in range(6):
        if len(me.polygons)<=tri*1.03:break
        m=o.modifiers.new('d','DECIMATE');m.ratio=tri/len(me.polygons);bpy.ops.object.modifier_apply(modifier='d')
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.uv.smart_project(angle_limit=np.radians(75),island_margin=0.0,area_weight=.3);bpy.ops.uv.average_islands_scale();bpy.ops.object.mode_set(mode='OBJECT')
    uv=me.uv_layers.active.data;U=np.zeros(len(uv)*2);uv.foreach_get('uv',U);U=U.reshape(-1,2);me.calc_loop_triangles();ar=sum(t.area for t in me.loop_triangles);T=np.array([t.loops[:] for t in me.loop_triangles]);e1=U[T[:,1]]-U[T[:,0]];e2=U[T[:,2]]-U[T[:,0]];ua=np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]).sum()/2
    U*=np.sqrt(ar/ua)*uvs;uv.foreach_set('uv',U.ravel().astype(np.float32));o.select_set(False);low[n]=o;print(n,len(fs),'->',len(me.polygons),round(time.time()-t0,1),flush=True)
same=lambda a,b:GRP.get(a)==GRP.get(b) # 같은 물건끼리만 서로 가린다
def rd(o):return np.array([v.co[:] for v in o.data.vertices],np.float32)[:,[0,2,1]]*A(1,1,-1)
for n,o in low.items(): # 속에 파묻힌 면은 버린다
    me=o.data;vs=rd(o);T=[f.vertices[:] for f in me.polygons];ce=vs[np.array(T)].mean(1);pts=np.concatenate([vs,ce]);d=np.full(len(pts),9.,np.float32)
    for m in low:
        if m!=n and same(m,n):d=np.minimum(d,P[m][0](pts))
    hid=d<-.015;kill=[i for i,t in enumerate(T) if hid[len(vs)+i] and all(hid[j] for j in t)]
    if kill:bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table();bmesh.ops.delete(bm,geom=[bm.faces[i] for i in kill],context='FACES');bm.to_mesh(me);bm.free()
for o in low.values():o.select_set(True)
bpy.context.view_layer.objects.active=next(iter(low.values()));bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(margin=.005,rotate=True,scale=True);bpy.ops.object.mode_set(mode='OBJECT')
L_={}
for n,o in low.items():
    me=o.data;me.calc_loop_triangles();uv=np.array([d.uv[:] for d in me.uv_layers.active.data]);L_[n]=(rd(o),np.array([t.vertices[:] for t in me.loop_triangles]),uv[np.array([t.loops[:] for t in me.loop_triangles])])
tot=sum(len(v[1]) for v in L_.values());print('합',tot)
@nb.njit(cache=True)
def rast(uv,P3,W,buf,idx,k):
    for t in range(uv.shape[0]):
        x=uv[t,:,0]*W;y=(1-uv[t,:,1])*W;A_=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
        if abs(A_)<1e-9:continue
        for j in range(max(0,int(y.min())-1),min(W,int(y.max())+2)):
            for i in range(max(0,int(x.min())-1),min(W,int(x.max())+2)):
                px=i+.5;py=j+.5;a=((x[1]-px)*(y[2]-py)-(x[2]-px)*(y[1]-py))/A_;b=((x[2]-px)*(y[0]-py)-(x[0]-px)*(y[2]-py))/A_;c=1-a-b
                if a>=-.02 and b>=-.02 and c>=-.02 and idx[j,i]<0:
                    for d in range(3):buf[j,i,d]=a*P3[t,0,d]+b*P3[t,1,d]+c*P3[t,2,d]
                    idx[j,i]=k
buf=np.zeros((SS,SS,3),np.float32);idx=np.full((SS,SS),-1,np.int32);names=list(L_)
for k,n in enumerate(names):v,V,uv=L_[n];rast(uv.astype(np.float64),v[V].astype(np.float64),SS,buf,idx,k)
def union(p,me_):
    d=np.full(p.shape[:-1],.2,np.float32)
    for n in names:
        if not same(n,me_):continue
        m=((p>np.array(P[n][3])-.02)&(p<np.array(P[n][4])+.02)).all(-1)
        if m.any():d[m]=np.minimum(d[m],P[n][0](p[m]))
    return d
def work(a):
    n,p=a;f=P[n][0]
    for _ in range(3):p=p-np.clip(f(p),-.03,.03)[:,None]*grad(f,p,.002)*.9
    N=grad(f,p,.0025);cv=sum(f(p+A(*(.009*s*np.eye(3)[i]))) for i in range(3) for s in(1,-1))/.009
    col=np.clip(P[n][1](p,N,cv),0,1);ao=np.zeros(len(p),np.float32);w=0
    for h,wt in((.012,1.),(.03,1.),(.065,.9),(.12,.6)):ao+=wt*np.clip((h-union(p+N*h,n))/h,0,1);w+=wt
    if n in FLAT:return col
    raw=col
    ao=np.clip(ao/w,0,1);shade=1-ao[:,None]*COOL;lit=(.90+.13*N[:,1]+.06*N[:,2])[:,None];col=col*shade*lit*((1-GY)+GY*ss(0,.12,p[:,1]))[:,None]
    ed=ss(.35,1.3,cv);col=mix(col,np.clip(col*1.25+.05,0,1),.55*ed);ca=ss(-.2,-1.2,cv);col=mix(col,col*A(.62,.57,.62),.6*ca)
    col=np.clip(col*(1-BR/2+BR*noise(p*A(1,.6,1),34,55,2))[:,None],0,1)
    for l in OPT.get('lum',()):col=mix(col,raw,ss(.22,.06,L(raw-l)))
    return col
jobs=[]
for k,n in enumerate(names):
    ii=np.flatnonzero((idx==k).ravel())
    if len(ii):jobs+=[(n,c) for c in np.array_split(ii,max(1,len(ii)//30000))]
fl=buf.reshape(-1,3)
with mp.get_context('fork').Pool(4) as po:R=po.map(work,[(n,fl[c]) for n,c in jobs],chunksize=1)
img=np.zeros((SS*SS,3),np.float32)
for (n,c),r in zip(jobs,R):img[c]=r
img=img.reshape(SS,SS,3);i_=ndi.distance_transform_edt(idx<0,return_distances=False,return_indices=True);img=img[i_[0],i_[1]]
Image.fromarray((img*255).astype(np.uint8)).resize((S,S),Image.LANCZOS).save(OUT+name+'.png')
gs={}
for n,(v,V,uv) in L_.items():
    f=P[n][0];nr=grad(f,v.astype(np.float32),.004);p=v[V].reshape(-1,3);g=gs.setdefault(GRP.get(n,'body'),dict(p=[],n=[],uv=[]));u=uv.reshape(-1,2).copy();u[:,1]=1-u[:,1]
    nn=nr[V];fn=np.cross(v[V][:,1]-v[V][:,0],v[V][:,2]-v[V][:,0]);fn/=np.maximum(np.linalg.norm(fn,axis=1),1e-9)[:,None];bad=(nn*fn[:,None]).sum(-1)<.15;nn=np.where(bad[...,None],fn[:,None],nn).reshape(-1,3) # 뒤집힌 법선은 면을 따른다
    g['p']+=p.ravel().round(5).tolist();g['n']+=nn.ravel().round(4).tolist();g['uv']+=u.ravel().round(5).tolist()
json.dump(gs,open(OUT+name+'.json','w'));print(name,'끝',round(time.time()-t0,1),'채움',round(float((idx>=0).mean()),2),'삼각형',tot)
