# 몬스터를 찰흙처럼 빚어(거리장) 매끈한 삼각형 모형과 뼈대로 굽는 도구
import numpy as np, json, struct, time
from scipy.spatial import cKDTree
A=np.array
def hexc(h):return A([int(h[i:i+2],16)/255 for i in(1,3,5)])
def nrm(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def ss(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def rotm(rx=0,ry=0,rz=0):
    rx,ry,rz=np.radians([rx,ry,rz]);cx,sx,cy,sy,cz,sz=np.cos(rx),np.sin(rx),np.cos(ry),np.sin(ry),np.cos(rz),np.sin(rz)
    return A([[cz,-sz,0],[sz,cz,0],[0,0,1]])@A([[cy,0,sy],[0,1,0],[-sy,0,cy]])@A([[1,0,0],[0,cx,-sx],[0,sx,cx]])
_rng=np.random.default_rng(7);_lat=_rng.random((32,32,32))
def noise(P,f=1.):
    Q=P*f+50;i=np.floor(Q).astype(int);t=Q-i;t=t*t*(3-2*t);r=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):
                r=r+_lat[(i[...,0]+a)&31,(i[...,1]+b)&31,(i[...,2]+c)&31]*(t[...,0] if a else 1-t[...,0])*(t[...,1] if b else 1-t[...,1])*(t[...,2] if c else 1-t[...,2])
    return r*2-1
def fbm(P,f=1.,o=3):
    r=0;a=.5
    for k in range(o):r=r+a*noise(P+k*7.3,f*2**k);a*=.5
    return r
_vor={}
def vor(P,n=9.):
    if n not in _vor:
        g=np.stack(np.meshgrid(*[np.arange(-1.6,1.7,1/n)]*3,indexing='ij'),-1).reshape(-1,3);_vor[n]=cKDTree(g+np.random.default_rng(3).uniform(-.45,.45,g.shape)/n)
    d,i=_vor[n].query(P.reshape(-1,3),k=2,workers=-1);return ((d[:,1]-d[:,0])*n).reshape(P.shape[:-1]),i[:,0].reshape(P.shape[:-1])
# --- 덩어리 ---
def ell(c,r,R=None):
    c=A(c,float);r=A([r]*3 if np.isscalar(r) else r,float)
    def f(P):
        q=P-c;q=q@R if R is not None else q;k0=np.linalg.norm(q/r,axis=-1);k1=np.linalg.norm(q/r**2,axis=-1);return k0*(k0-1)/np.maximum(k1,1e-6)
    return f
def cone(a,b,ra,rb):
    a,b=A(a,float),A(b,float)
    def f(P):
        ba=b-a;pa=P-a;h=np.clip(pa@ba/(ba@ba),0,1);return np.linalg.norm(pa-h[...,None]*ba,axis=-1)-(ra+(rb-ra)*h)
    return f
def chain(pts,rs):
    fs=[cone(pts[i],pts[i+1],rs[i],rs[i+1]) for i in range(len(pts)-1)]
    return lambda P:np.min([g(P) for g in fs],0)
def box(c,h,r=.03,R=None):
    c=A(c,float);h=A(h,float)-r
    def f(P):
        q=P-c;q=q@R if R is not None else q;q=np.abs(q)-h;return np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-r
    return f
def bulge(c,rad,R):return ell(c,rad,R)
class Mob:
    def __init__(s,name,bones):s.name=name;s.b=list(bones);s.bones=bones;s.p=[];s.x=[];s.eyes=[]
    def add(s,f,col,bone='body',k=.05,disp=None,emi=0,cut=False,pr=1.,ck=.006):s.p.append(dict(f=f,col=hexc(col) if isinstance(col,str) else col,bone=s.b.index(bone),k=k,disp=disp,emi=emi,cut=cut,pr=pr,ck=ck));return s
    def sym(s,mk,col,bone='body',**k):
        for sg,t in((1,'R'),(-1,'L')):s.add(mk(sg),col,bone+t if bone+t in s.b else bone,**k)
        return s
    def sdf(s,P,full=False):
        d=None;ds=[]
        for q in s.p:
            e=q['f'](P)
            if q['disp'] is not None:
                near=np.abs(e)<.12;t=np.zeros_like(e)
                if near.any():t[near]=q['disp'](P[near])
                e=e-t
            ds.append(e);k=q['k']
            if d is None:d=e
            elif q['cut']:h=np.maximum(k-np.abs(d+e),0)/k;d=np.maximum(d,-e)+h*h*k*.25
            else:h=np.maximum(k-np.abs(d-e),0)/k;d=np.minimum(d,e)-h*h*k*.25
        return (d,np.stack(ds)) if full else d
    def bake(s,out,cell=.0145,lo=(-.8,-.05,-.8),hi=(.8,1.45,.8)):
        t0=time.time();lo,hi=A(lo),A(hi)
        # 거친 격자로 자리를 찾아 그 둘레만 곱게 잰다
        c4=cell*4;ax=[np.arange(lo[i],hi[i]+c4,c4) for i in range(3)];G=np.stack(np.meshgrid(*ax,indexing='ij'),-1);dc=s.sdf(G);on=dc<c4*1.4
        w=np.argwhere(on);a,b=np.maximum(w.min(0)-1,0),w.max(0)+2;lo2=lo+a*c4;n=(b-a)*4+1
        D=np.full(tuple(n),1.);sh=np.argwhere(np.abs(dc[a[0]:b[0],a[1]:b[1],a[2]:b[2]])<c4*1.9);o=np.stack(np.meshgrid(*[np.arange(5)]*3,indexing='ij'),-1).reshape(-1,3)
        ins=dc[a[0]:b[0],a[1]:b[1],a[2]:b[2]]<0;D[:-1,:-1,:-1][np.kron(ins,np.ones((4,4,4)))[:n[0]-1,:n[1]-1,:n[2]-1]>0]=-1
        I=np.unique((sh[:,None]*4+o).reshape(-1,3),axis=0);I=I[(I<n).all(1)];D[I[:,0],I[:,1],I[:,2]]=np.concatenate([s.sdf(lo2+q*cell) for q in np.array_split(I,max(1,len(I)//200000))])
        V,F=nets(D);V=lo2+V*cell
        def grad(P,h=.004):
            E=np.eye(3)*h;return nrm(np.stack([s.sdf(P+E[i])-s.sdf(P-E[i]) for i in range(3)],-1))
        for _ in range(2):N=grad(V);V=V-N*np.clip(s.sdf(V),-cell,cell)[:,None]*.8
        N=grad(V,.006);V[:,1]=np.maximum(V[:,1],0)
        d,ds=s.sdf(V,True);col=np.zeros((len(V),3));W=np.zeros(len(V));emi=np.zeros(len(V));bw=np.zeros((len(s.b),len(V)))
        for q,e in zip(s.p,ds):
            e=np.abs(e) if q['cut'] else np.maximum(e,0);w=np.exp(-e/q['ck'])*q['pr']*(4 if q['cut'] else 1)+1e-12
            c=q['col'];em=q['emi']
            if callable(c):
                r=c(V,N)
                if isinstance(r,tuple):r,em=r
                c=r
            elif callable(em):em=em(V,N)
            col+=c*w[:,None];W+=w;emi+=em*w
            if not q['cut']:bw[q['bone']]=np.maximum(bw[q['bone']],np.exp(-np.maximum(e,0)/.03))
        col/=W[:,None];emi/=W
        ao=1.;
        for h,g in((.03,.9),(.08,.7),(.17,.45)):ao=ao-g*np.clip(1-s.sdf(V+N*h)/h,0,1)*.36
        ao=np.clip(ao,.3,1);ao=ao+(1-ao)*emi
        o=np.argsort(-bw,0)[:2];w=np.take_along_axis(bw,o,0);w/=w.sum(0)+1e-9
        q=np.abs(V).max();nv=len(V);C=np.concatenate([col*ao[:,None],np.clip(emi,0,1)[:,None]],1)
        H=dict(name=s.name,n=nv,t=len(F),q=float(q),bones=[[b,*map(float,s.bones[b][0]),s.b.index(s.bones[b][1]) if s.bones[b][1] else -1] for b in s.b],eyes=s.eyes,x=s.x)
        j=json.dumps(H,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
        P=np.zeros((nv,4),'<i2');P[:,:3]=np.round(V/q*32767);Nn=np.zeros((nv,4),'i1');Nn[:,:3]=np.round(N*127)
        B=np.zeros((nv,4),'u1');B[:,0]=o[0];B[:,1]=o[1];B[:,2]=np.round(w[0]*255);B[:,3]=255-B[:,2]
        ib=F.astype('<u2' if nv<65536 else '<u4').tobytes();ib+=b'\0'*(-len(ib)%4)
        open(out,'wb').write(struct.pack('<4sI',b'HM3D',len(j))+j+P.tobytes()+Nn.tobytes()+np.round(C.clip(0,1)*255).astype('u1').tobytes()+B.tobytes()+ib)
        print(s.name,nv,'점',len(F),'면',round(time.time()-t0,1),'초');return s
def nets(D):
    s=D<0;n=A(D.shape)-1;c=np.zeros(tuple(n),int)
    for i in(0,1):
        for j in(0,1):
            for k in(0,1):c+=s[i:n[0]+i,j:n[1]+j,k:n[2]+k]
    act=(c>0)&(c<8);I=np.argwhere(act);idx=-np.ones(tuple(n),int);idx[act]=np.arange(len(I));S=np.zeros((len(I),3));K=np.zeros(len(I));cor=[(i,j,k) for i in(0,1) for j in(0,1) for k in(0,1)]
    for a in cor:
        for ax in range(3):
            if a[ax]:continue
            b=list(a);b[ax]=1;d0=D[tuple((I+a).T)];d1=D[tuple((I+b).T)];m=(d0<0)!=(d1<0);t=np.where(m,d0/np.where(m,d0-d1,1),0);p=np.tile(A(a,float),(len(I),1));p[:,ax]+=t;S+=p*m[:,None];K+=m
    V=I+S/K[:,None];F=[]
    for ax in range(3):
        u,v=(ax+1)%3,(ax+2)%3;sl=[slice(None)]*3;s0=list(sl);s1=list(sl);s0[ax]=slice(0,-1);s1[ax]=slice(1,None);a,b=s[tuple(s0)],s[tuple(s1)];E=np.argwhere(a!=b);E=E[(E[:,u]>0)&(E[:,v]>0)&(E[:,u]<n[u])&(E[:,v]<n[v])]
        fl=a[tuple(E.T)]
        def g(du,dv):e=E.copy();e[:,u]-=du;e[:,v]-=dv;return idx[tuple(e.T)]
        p,q,r,t=g(1,1),g(0,1),g(0,0),g(1,0);A1=np.stack([p,q,r],1);A2=np.stack([p,r,t],1);A1[~fl]=A1[~fl][:,::-1];A2[~fl]=A2[~fl][:,::-1];F+=[A1,A2]
    return V,np.concatenate(F)
# --- 자주 쓰는 살갗 ---
def lava(base='#4a3a3f',hi='#6b5558',glow=('#ff4a08','#ffb02a'),n=7.,wd=.085,amt=1.,mask=None):
    b,h,g0,g1=map(hexc,(base,hi,*glow))
    def disp(P):v,_=vor(P,n);return -.02*(1-ss(0,.12,v))+.006*fbm(P,14)
    def col(P,N):
        v,i=vor(P,n);r=((i*7919)%97/97.);m=(1-ss(wd*.25,wd,v))*ss(-.02,.16,fbm(P+3,3.1))*amt
        if mask is not None:m=m*mask(P,N)
        c=(b+(h-b)*(r*.55+.6*np.clip(N[:,1],0,1))[:,None]+.05*fbm(P,20)[:,None])*(.55+.45*ss(0,.12,v))[:,None];t=ss(.45,1,m)[:,None];c=c*(1-ss(0,.4,m)[:,None])+(g0*(1-t)+g1*t)*ss(0,.4,m)[:,None];return c,m
    return dict(col=col,disp=disp)
def fur(base,tip,f=30,amp=.007,st=(1,.35,1)):
    b,t=hexc(base),hexc(tip);st=A(st)
    return dict(col=lambda P,N:b+(t-b)*np.clip(.5+.9*fbm(P*st,f)+.25*N[:,1],0,1)[:,None],disp=lambda P:amp*2*fbm(P*st,f))
def two(front,back,fn):
    a,b=hexc(front),hexc(back);return lambda P,N:b+(a-b)*fn(P,N)[:,None]
