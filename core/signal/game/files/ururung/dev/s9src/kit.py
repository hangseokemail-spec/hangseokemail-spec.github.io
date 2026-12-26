# 형태식(SDF)으로 만든 몸을 한 덩어리로 뽑아 줄이고, 펼친 그림에 색과 그늘을 칠한다
# 쓰는 법: python kit.py <모형 이름> <나올 폴더>. 모형은 models.py 의 MODELS[이름]
import sys,os,time,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from sdf import *
from scipy import ndimage as ndi
from PIL import Image
import multiprocessing as mp
from skimage.measure import marching_cubes
FAST=os.environ.get('FAST')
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
def chunked(f,p,n=60000):
    s=p.shape[:-1];q=p.reshape(-1,3);return np.concatenate([f(q[i:i+n]) for i in range(0,len(q),n)]).reshape(s)
def bake(a):
    g,p=a;parts=PT[g];U=lambda q:np.min(np.stack([f(q) for _,f,_ in parts]),0)
    for _ in range(3):
        G=grad(U,p,.002);p=p-np.clip(U(p),-.03,.03)[:,None]*G*.9
    N=grad(U,p,.003);cv=sum(U(p+A(*(.010*s*np.eye(3)[i]))) for i in range(3) for s in(1,-1))/.010
    who=np.argmin(np.stack([f(p) for _,f,_ in parts]),0);col=np.zeros((len(p),3),np.float32);glow=np.zeros(len(p),np.float32)
    for k,(n,f,c) in enumerate(parts):
        m=who==k
        if not m.any():continue
        r=c(p[m],N[m],cv[m]);
        if isinstance(r,tuple):col[m],glow[m]=r
        else:col[m]=r
    ao=np.zeros(len(p),np.float32);w=0
    for h,wt in((.015,1.),(.035,1.),(.075,.9),(.14,.7)):ao+=wt*np.clip((h-U(p+N*h))/h,0,1);w+=wt
    ao=np.clip(ao/w,0,1)*(1-glow);gy=ss(-.02,.16,p[:,1])
    lit=(.86+.17*N[:,1]+.07*N[:,2])[:,None];k=(1-glow)[:,None]
    c2=col*(1-ao[:,None]*A(.58,.52,.44))*lit*(.80+.20*gy)[:,None]
    ed=ss(.35,1.4,cv);c2=mix(c2,np.clip(c2*1.25+.06,0,1),.6*ed);ca=ss(-.2,-1.3,cv);c2=mix(c2,c2*A(.72,.60,.62),.55*ca)
    br=noise(p*A(1,.6,1),30,55,2);c2=c2*(.92+.16*br)[:,None]
    return np.clip(col*(1-k)+c2*k,0,1)
def build(name,out):
    import bpy,bmesh
    M=MODELS[name];t0=time.time();S=M.get('S',512);SS=S if FAST else S*2;global PT;PT={g:v['parts'] for g,v in M['groups'].items()};low={}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for g,v in M['groups'].items():
        h=v.get('h',.012);lo=np.array(v['lo'])+h*np.array([.371,.413,.287]);hi=np.array(v['hi']);n=np.ceil((hi-lo)/h).astype(int)+1
        G=np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*h for i in range(3)],indexing='ij'),-1).astype(np.float32)
        U=lambda q:np.min(np.stack([f(q) for _,f,_ in v['parts']]),0)
        d=chunked(U,G);vs,fs,_,_=marching_cubes(d,0,spacing=(h,)*3);vs=vs+lo
        if min(d[0].min(),d[-1].min(),d[:,0].min(),d[:,-1].min(),d[...,0].min(),d[...,-1].min())<0:print('!! 상자 밖',g)
        fs=fs[:,::-1];from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as CC
        k,lb=CC(coo_matrix((np.ones(len(fs)*2),(np.r_[fs[:,0],fs[:,1]],np.r_[fs[:,1],fs[:,2]])),shape=(len(vs),)*2),False);cnt=np.bincount(lb);kp=cnt>.004*cnt.max()
        # 속이 빈 안쪽 껍데기는 버린다(밖에서 안 보임)
        fs=fs[kp[lb[fs[:,0]]]];u,fs=np.unique(fs,return_inverse=True);vs=vs[u];fs=fs.reshape(-1,3)
        a,b,c=vs[fs[:,0]],vs[fs[:,1]],vs[fs[:,2]]
        if np.einsum('ij,ij->i',a,np.cross(b,c)).sum()<0:fs=fs[:,::-1]
        me=bpy.data.meshes.new(g);me.from_pydata(vs[:,[0,2,1]]*[1,-1,1],[],fs.tolist());o=bpy.data.objects.new(g,me);bpy.context.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=h*.12);bmesh.ops.triangulate(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
        n0=len(me.polygons);keep=v.get('keep')
        if keep: # 얼굴처럼 남겨야 할 곳
            q=np.array([x.co[:] for x in me.vertices],np.float32)[:,[0,2,1]]*A(1,1,-1);w=np.clip(keep(q),0,1);vg=o.vertex_groups.new(name='k')
            for i,x in enumerate(w):vg.add([i],float(1-x*.85),'REPLACE')
        for _ in range(8):
            if len(me.polygons)<=v['tri']*1.03:break
            m=o.modifiers.new('d','DECIMATE');m.ratio=max(.25,v['tri']/len(me.polygons))
            if keep:m.vertex_group='k';m.vertex_group_factor=1.
            bpy.ops.object.modifier_apply(modifier='d')
        q=np.array([x.co[:] for x in me.vertices],np.float32)[:,[0,2,1]]*A(1,1,-1) # 줄인 꼭짓점을 매끈한 곡면 위로 되돌린다
        for _ in range(3):q=q-np.clip(U(q),-.02,.02)[:,None]*grad(U,q,.003)*.8
        me.vertices.foreach_set('co',(q[:,[0,2,1]]*A(1,-1,1)).ravel());me.update()
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=np.radians(72),island_margin=0.0,area_weight=.4);bpy.ops.object.mode_set(mode='OBJECT')
        uv=me.uv_layers.active.data;U_=np.zeros(len(uv)*2);uv.foreach_get('uv',U_);U_=U_.reshape(-1,2);me.calc_loop_triangles();ar=sum(t.area for t in me.loop_triangles);T=np.array([t.loops[:] for t in me.loop_triangles]);e1=U_[T[:,1]]-U_[T[:,0]];e2=U_[T[:,2]]-U_[T[:,0]];ua=np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]).sum()/2
        U_*=np.sqrt(ar/ua)*v.get('uv',1);uv.foreach_set('uv',U_.ravel().astype(np.float32));o.select_set(False);low[g]=o;print(name,g,n0,'->',len(me.polygons),round(time.time()-t0,1),flush=True)
    for o in low.values():o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(margin=.004,rotate=True,scale=True);bpy.ops.object.mode_set(mode='OBJECT')
    res={};buf=np.zeros((SS,SS,3),np.float32);idx=np.full((SS,SS),-1,np.int32)
    for k,(g,o) in enumerate(low.items()):
        me=o.data;me.calc_loop_triangles();vs=np.array([v.co[:] for v in me.vertices])[:,[0,2,1]]*[1,1,-1];uv=np.array([d.uv[:] for d in me.uv_layers.active.data]);T=np.array([t.loops[:] for t in me.loop_triangles]);V=np.array([t.vertices[:] for t in me.loop_triangles]);res[g]=(vs,V,uv[T]);rast(uv[T].astype(np.float64),vs[V].astype(np.float64),SS,buf,idx,k)
    jobs=[];fl=buf.reshape(-1,3);gs=list(low)
    for k,g in enumerate(gs):
        ii=np.flatnonzero((idx==k).ravel())
        for c in np.array_split(ii,max(1,len(ii)//20000)):jobs.append((g,c))
    with mp.get_context('fork').Pool(4) as po:R=po.map(bake,[(g,fl[c]) for g,c in jobs],chunksize=1)
    img=np.zeros((SS*SS,3),np.float32)
    for (g,c),r in zip(jobs,R):img[c]=r
    img=img.reshape(SS,SS,3);i_=ndi.distance_transform_edt(idx<0,return_distances=False,return_indices=True);img=img[i_[0],i_[1]];im=Image.fromarray((img*255).astype(np.uint8))
    if SS!=S:im=im.resize((S,S),Image.LANCZOS)
    os.makedirs(out,exist_ok=True);im.save(f'{out}/{name}.png');J={'pivot':{g:v.get('pivot',[0,0,0]) for g,v in M['groups'].items()},'groups':{}}
    for g,(vs,V,uvt) in res.items():
        U=lambda q:np.min(np.stack([f(q) for _,f,_ in PT[g]]),0);pv=np.array(M['groups'][g].get('pivot',[0,0,0]));nm=grad(U,vs.astype(np.float32),.006)
        # 면과 크게 어긋난 곳은 면의 법선을 쓴다(날카로운 모서리)
        fn=np.cross(vs[V[:,1]]-vs[V[:,0]],vs[V[:,2]]-vs[V[:,0]]);fn/=np.maximum(np.linalg.norm(fn,axis=1)[:,None],1e-9);n3=nm[V];bad=np.einsum('tij,tj->ti',n3,fn)<.35;n3[bad]=np.repeat(fn[:,None],3,1)[bad]
        J['groups'][g]={'p':np.round(vs[V].reshape(-1,3)-pv,5).ravel().tolist(),'n':np.round(n3.reshape(-1,3),3).ravel().tolist(),'uv':np.round(np.stack([uvt[...,0],1-uvt[...,1]],-1).reshape(-1,2),5).ravel().tolist()}
    json.dump(J,open(f'{out}/{name}.json','w'));print(name,'채움',round(float((idx>=0).mean()),2),round(time.time()-t0,1),'초',flush=True)
if __name__=='__main__':
    from models import MODELS
    build(sys.argv[1],sys.argv[2])
