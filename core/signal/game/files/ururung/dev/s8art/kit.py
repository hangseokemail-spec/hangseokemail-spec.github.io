# 태엽 궁 3D 도구: 부위를 만들고, 겉면(놋쇠, 옻칠, 돌, 종이)을 입히고, 빛과 그늘을 그림에 굽는다
# 블렌더 좌표: 위 +z, 앞 -y. glb 로 나가면 위 +y, 앞 +z 가 된다
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Euler
OUT=os.environ.get('OUT','/home/user/w/out');os.makedirs(OUT,exist_ok=True)
SAMP=int(os.environ.get('SAMP','96'))
pi=math.pi
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=SAMP;s.cycles.use_adaptive_sampling=False
    s.view_settings.view_transform='Standard';s.cycles.max_bounces=5;s.render.threads_mode='AUTO';M.clear()
# ---------- 모양 ----------
def mk(name,v,f,mat,uv=None,smooth=40,w=1):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,p)) for p in v],[],[tuple(map(int,q)) for q in f]);me.validate()
    o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
    pl=me.uv_layers.new(name='P')
    if uv is not None:
        i=0
        for q,p in zip(f,me.polygons):
            for k,li in enumerate(p.loop_indices): pl.data[li].uv=uv[p.index][k] if isinstance(uv,list) else uv(p.index,k)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    fin(o,mat,smooth,w);return o
def fin(o,mat,smooth=40,w=1):
    me=o.data;me.materials.clear();me.materials.append(M_(mat));
    if smooth is None: me.shade_flat()
    else: me.shade_smooth();me.set_sharp_from_angle(angle=math.radians(smooth))
    o['w']=w;return o
def lathe(prof,n,mat,smooth=40,w=1,a0=0,a1=2*pi,wob=None,name='l'):
    full=abs(a1-a0-2*pi)<1e-6;m=n if full else n+1;v=[];idx=[]
    for r,z in prof:
        if r<1e-6: idx.append([len(v)]*(n+1));v.append((0,0,z));continue
        row=[]
        for i in range(m):
            a=a0+(a1-a0)*i/n;k=wob(a,z) if wob else 1;row.append(len(v));v.append((math.sin(a)*r*k,-math.cos(a)*r*k,z))
        if full: row.append(row[0])
        idx.append(row)
    L=[0]
    for i in range(1,len(prof)): L.append(L[-1]+math.hypot(prof[i][0]-prof[i-1][0],prof[i][1]-prof[i-1][1]))
    f=[];uv=[]
    for j in range(len(prof)-1):
        for i in range(n):
            q=[idx[j][i],idx[j][i+1],idx[j+1][i+1],idx[j+1][i]];t=[(i/n,L[j]/L[-1]),((i+1)/n,L[j]/L[-1]),((i+1)/n,L[j+1]/L[-1]),(i/n,L[j+1]/L[-1])]
            qq=[];tt=[]
            for a,b in zip(q,t):
                if a not in qq: qq.append(a);tt.append(b)
            if len(qq)>2: f.append(qq);uv.append(tt)
    return mk(name,v,f,mat,uv,smooth,w)
def ball(r,mat,n=16,m=10,s=(1,1,1),at=(0,0,0),rot=(0,0,0),w=1):
    o=lathe([(math.sin(pi*i/m)*r,-math.cos(pi*i/m)*r) for i in range(m+1)],n,mat,80,w);return tf(o,at,rot,s)
def box(x,y,z,mat,at=(0,0,0),rot=(0,0,0),b=0,seg=1,w=1,top=1):
    v=[(sx*x/2*(top if sz>0 else 1),sy*y/2*(top if sz>0 else 1),sz*z/2) for sz in(-1,1) for sy in(-1,1) for sx in(-1,1)]
    f=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)];o=mk('b',v,f,mat,lambda i,k:[(0,0),(1,0),(1,1),(0,1)][k],40,w)
    if b: bev(o,b,seg)
    return tf(o,at,rot)
def bev(o,b,seg=1,ang=35):
    m=o.modifiers.new('b','BEVEL');m.width=b;m.segments=seg;m.limit_method='ANGLE';m.angle_limit=math.radians(ang);ap(o,m);o.data.set_sharp_from_angle(angle=math.radians(50));return o
def ap(o,m):
    bpy.context.view_layer.objects.active=o
    with bpy.context.temp_override(object=o,active_object=o): bpy.ops.object.modifier_apply(modifier=m.name)
def tf(o,at=(0,0,0),rot=(0,0,0),s=(1,1,1)):
    if not hasattr(s,'__len__'): s=(s,s,s)
    m=Matrix.Translation(at)@Euler(rot).to_matrix().to_4x4()@Matrix.Diagonal((*s,1));o.data.transform(m)
    if s[0]*s[1]*s[2]<0: o.data.flip_normals()
    o.data.update();return o
def cyl(r0,r1,h,mat,n=12,at=(0,0,0),rot=(0,0,0),w=1,b=0,smooth=40):
    p=[(0,0),(r0,0),(r1,h),(0,h)] if not b else [(0,0),(r0-b,0),(r0,b),(r1,h-b),(r1-b,h),(0,h)]
    return tf(lathe(p,n,mat,smooth,w),at,rot)
def torus(R,r,mat,n=20,m=6,at=(0,0,0),rot=(0,0,0),s=(1,1,1),w=1,a0=0,a1=2*pi): return tube([(math.cos(a0+(a1-a0)*i/n)*R,math.sin(a0+(a1-a0)*i/n)*R,0) for i in range(n+(0 if abs(a1-a0-2*pi)<1e-6 else 1))],r,mat,m,closed=abs(a1-a0-2*pi)<1e-6,at=at,rot=rot,s=s,w=w)
def tube(P,r,mat,m=6,closed=False,at=(0,0,0),rot=(0,0,0),s=(1,1,1),w=1,flat=1):
    P=[Vector(p) for p in P];n=len(P);v=[];f=[];uv=[];N=None;rr=r if callable(r) else(lambda t:r)
    for i,p in enumerate(P):
        T=(P[(i+1)%n]-P[i-1]) if closed else(P[min(n-1,i+1)]-P[max(0,i-1)]);T.normalize()
        if N is None: N=T.orthogonal().normalized() if abs(T.z)>.9 else T.cross(Vector((0,0,1))).normalized()
        N=(N-T*N.dot(T)).normalized();B=T.cross(N);q=rr(i/max(1,n-1))
        for k in range(m): a=2*pi*k/m;v.append(p+N*math.cos(a)*q+B*math.sin(a)*q*flat)
    for i in range(n if closed else n-1):
        for k in range(m): a=i*m+k;b=i*m+(k+1)%m;c=((i+1)%n)*m+(k+1)%m;d=((i+1)%n)*m+k;f.append((a,b,c,d));uv.append([(i/n,k/m),(i/n,(k+1)/m),((i+1)/n,(k+1)/m),((i+1)/n,k/m)])
    if not closed: f.append(tuple(range(m))[::-1]);uv.append([(0,0)]*m);f.append(tuple((n-1)*m+k for k in range(m)));uv.append([(0,0)]*m)
    return tf(mk('t',v,f,mat,uv,60,w),at,rot,s)
def prism(pts,h,mat,at=(0,0,0),rot=(0,0,0),b=0,w=1,hole=None,seg=1,smooth=35):
    n=len(pts);v=[(x,y,0) for x,y in pts]+[(x,y,h) for x,y in pts]
    if hole:
        k=len(v);m=len(hole);assert m==n;v+=[(x,y,0) for x,y in hole]+[(x,y,h) for x,y in hole];f=[]
        for i in range(n): j=(i+1)%n;f+=[(i,j,n+j,n+i),(k+j,k+i,k+n+i,k+n+j),(n+i,n+j,k+n+j,k+n+i),(j,i,k+i,k+j)]
    else: f=[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    o=mk('p',v,f,mat,None,smooth,w)
    if b: bev(o,b,seg)
    return tf(o,at,rot)
def gearpts(R,r,T,duty=.5,tip=.62):
    P=[]
    for i in range(T):
        a=2*pi*i/T;d=2*pi/T
        for k,q in((-.5*duty,r),(-.5*duty*tip,R),(.5*duty*tip,R),(.5*duty,r)): P.append((math.sin(a+d*k)*q,-math.cos(a+d*k)*q))
    return P
# 톱니바퀴: 이 T개, 살 K개, 가운데 굴대
def gear(R,h,T,mat,mat2=None,K=5,b=.0,tooth=.16,rim=.2,at=(0,0,0),rot=(0,0,0),w=1,hub=.24):
    r=R*(1-tooth);P=gearpts(R,r,T);L=[]
    ri=r-R*rim;H=[(math.sin(math.atan2(x,-y))*ri,-math.cos(math.atan2(x,-y))*ri) for x,y in P];L.append(prism(P,h,mat,hole=H,b=b,w=w,at=(0,0,-h/2)))
    m2=mat2 or mat
    L.append(tf(cyl(R*hub,R*hub,h*1.3,m2,12,b=h*.12,w=w),(0,0,-h*.65)));L.append(tf(ball(R*hub*.5,m2,10,6,(1,1,.7),w=w),(0,0,h*.65)))
    for i in range(K):
        a=2*pi*i/K;L.append(tf(box(R*.17,ri-R*hub*.7,h*.62,m2,b=h*.08,w=w),rot=(0,0,a),at=(math.sin(a)*(ri+R*hub*.7)/2,-math.cos(a)*(ri+R*hub*.7)/2,0)))
    o=join(L);return tf(o,at,rot)
def join(L):
    L=[o for o in L if o];
    if len(L)==1: return L[0]
    for o in bpy.context.selected_objects: o.select_set(False)
    # 부위마다의 그림 넓이 무게를 면에 적어 두고 합친다
    for o in L:
        if 'w' not in o.data.attributes:
            a=o.data.attributes.new('w','FLOAT','FACE');a.data.foreach_set('value',[o.get('w',1)]*len(o.data.polygons))
        if 'k' not in o.data.attributes: o.data.attributes.new('k','FLOAT','FACE')
    for o in L: o.select_set(True)
    bpy.context.view_layer.objects.active=L[0]
    with bpy.context.temp_override(active_object=L[0],object=L[0],selected_editable_objects=L,selected_objects=L): bpy.ops.object.join()
    return L[0]
# 윤곽을 만드는 부위(고리, 테두리, 바퀴, 귀)는 줄일 때 건드리지 않는다
def keep(o,k=1): # 2면 파묻힌 면을 지울 때도 건드리지 않는다
    a=o.data.attributes.get('k') or o.data.attributes.new('k','FLOAT','FACE');a.data.foreach_set('value',[k]*len(o.data.polygons));return o
def copy(o):
    q=o.copy();q.data=o.data.copy();bpy.context.collection.objects.link(q);return q
# ---------- 겉면 ----------
M={}
def rgb(h): h=h.lstrip('#');c=[int(h[i:i+2],16)/255 for i in(0,2,4)];return tuple(x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c)+(1,)
class NT:
    def __init__(s,name): s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.t.nodes.clear();s.o=s.n('ShaderNodeOutputMaterial')
    def n(s,k,**p):
        q=s.t.nodes.new(k)
        for a,b in p.items(): setattr(q,a,b)
        return q
    def l(s,a,b): s.t.links.new(a,b)
    def set(s,q,**k):
        for a,b in k.items():
            i=q.inputs[int(a[1:])] if a[0]=='i' and a[1:].isdigit() else q.inputs[a.replace('_',' ')]
            if hasattr(b,'links') or isinstance(b,bpy.types.NodeSocket): s.l(b,i)
            else: i.default_value=b
        return q
    def math(s,op,a,b=0,c=0): q=s.n('ShaderNodeMath',operation=op);s.set(q,i0=a,i1=b);op=='MULTIPLY_ADD' and s.set(q,i2=c);return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        q=s.n('ShaderNodeMix',data_type='RGBA',blend_type=mode);s.set(q,i0=f)
        for i,x in((6,a),(7,b)):
            if isinstance(x,bpy.types.NodeSocket): s.l(x,q.inputs[i])
            else: q.inputs[i].default_value=rgb(x) if isinstance(x,str) else x
        return q.outputs[2]
    def ramp(s,f,*st,mode='LINEAR'):
        q=s.n('ShaderNodeValToRGB');q.color_ramp.interpolation=mode;e=q.color_ramp.elements
        while len(e)<len(st): e.new(.5)
        for x,(p,c) in zip(e,st): x.position=p;x.color=rgb(c) if isinstance(c,str) else(c,c,c,1)
        s.l(f,q.inputs[0]);return q.outputs[0]
    def obj(s): return s.n('ShaderNodeTexCoord').outputs['Object']
    def noise(s,sc,det=4,rough=.6,scale=(1,1,1),dist=0):
        mp=s.n('ShaderNodeMapping');mp.inputs['Scale'].default_value=scale;s.l(s.obj(),mp.inputs[0]);q=s.n('ShaderNodeTexNoise');s.set(q,Vector=mp.outputs[0],Scale=sc,Detail=det,Roughness=rough,Distortion=dist);return q.outputs[0]
    # 모서리: 둥글린 법선과 견줘 얼마나 꺾였나
    def edge(s,r):
        b=s.n('ShaderNodeBevel',samples=6);b.inputs['Radius'].default_value=r;g=s.n('ShaderNodeNewGeometry');d=s.n('ShaderNodeVectorMath',operation='DOT_PRODUCT');s.l(b.outputs[0],d.inputs[0]);s.l(g.outputs['Normal'],d.inputs[1]);return s.math('SUBTRACT',1,d.outputs['Value'])
    def ao(s,d): q=s.n('ShaderNodeAmbientOcclusion',samples=8);q.inputs['Distance'].default_value=d;return q.outputs['AO']
    def out(s,col,rough=.5,metal=0,bump=None,bs=.2,emit=None,es=0,coat=0,spec=.5,bd=.02):
        p=s.n('ShaderNodeBsdfPrincipled');s.set(p,Base_Color=col if not isinstance(col,str) else rgb(col),Roughness=rough,Metallic=metal,Coat_Weight=coat,Specular_IOR_Level=spec)
        if bump is not None: b=s.n('ShaderNodeBump');s.set(b,Height=bump,Strength=bs,Distance=bd);s.l(b.outputs[0],p.inputs['Normal'])
        if emit is not None: s.set(p,Emission_Color=emit if not isinstance(emit,str) else rgb(emit),Emission_Strength=es)
        s.l(p.outputs[0],s.o.inputs[0]);return s.m
K=1.0 # 물건 크기에 맞춘 결의 크기(키 1 기준). 큰 배경은 몇 배로
def scaleK(k): global K;K=k
def metal(nm,base,dark,lite,cav,rough=.34,met=.72,hammer=.25,edge=.5):
    t=NT(nm);n=t.noise(5/K);c=t.mix(t.ramp(n,(.32,0),(.68,1)),dark,base);sc=t.ramp(t.noise(26/K,3,.7,(1,1,14)),(.62,0),(.68,1));c=t.mix(t.math('MULTIPLY',sc,.38),c,lite);sc2=t.ramp(t.noise(22/K,3,.7,(12,1.4,1)),(.63,0),(.69,1));c=t.mix(t.math('MULTIPLY',sc2,.3),c,lite)
    e=t.ramp(t.edge(.012*K),(.02,0),(.16,1));c=t.mix(t.math('MULTIPLY',e,edge),c,lite);a=t.ramp(t.ao(.1*K),(.35,1),(.8,0));g=t.ramp(t.noise(9/K),(.35,.35),(.65,1));c=t.mix(t.math('MULTIPLY',a,t.math('MULTIPLY',g,.8)),c,cav)
    return t.out(c,t.ramp(t.noise(12/K),(.3,rough-.1),(.7,rough+.16)),met,t.noise(11/K,2),hammer,bd=.03*K)
def lacq(nm,base,dark,lite,chip,rough=.3,grain=(1,1,.12),edge=.7,coat=.4,bs=.12):
    t=NT(nm);g=t.noise(16/K,5,.65,grain,.4);c=t.mix(t.ramp(g,(.3,0),(.7,1)),dark,base);c=t.mix(t.math('MULTIPLY',t.ramp(t.noise(4/K),(.5,0),(.8,1)),.4),c,lite)
    e=t.ramp(t.edge(.012*K),(.03,0),(.2,1));w=t.ramp(t.noise(30/K,4),(.42,0),(.55,1));c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',e,w),edge),c,chip);a=t.ramp(t.ao(.12*K),(.3,1),(.8,0));c=t.mix(t.math('MULTIPLY',a,.55),c,dark);return t.out(c,rough,0,g,bs,coat=coat,bd=.02*K)
def stone(nm,base,dark,lite,moss='#5f7a52',mk=.35):
    t=NT(nm);n=t.noise(7/K,8,.7);c=t.mix(t.ramp(n,(.3,0),(.7,1)),dark,base);c=t.mix(t.ramp(t.noise(60/K,2),(.6,0),(.75,.5)),c,lite);e=t.ramp(t.edge(.02*K),(.02,0),(.2,1));c=t.mix(t.math('MULTIPLY',e,.45),c,lite);a=t.ramp(t.ao(.18*K),(.35,1),(.85,0));c=t.mix(t.math('MULTIPLY',a,mk),c,moss);return t.out(c,.85,0,n,.5,bd=.03*K)
def plain(nm,base,rough=.6,dark=None,coat=0,sc=8):
    t=NT(nm)
    c=t.mix(t.ramp(t.noise(sc/K),(.35,0),(.65,1)),dark or base,base);return t.out(c,rough,0,coat=coat)
def glow(nm,base,emit,es=1.2): t=NT(nm);return t.out(base,.6,0,emit=emit,es=es)
def pic(nm,path,rough=.45,coat=.3,met=0,edge=.5,chip='#e8c87a'):
    t=NT(nm);u=t.n('ShaderNodeUVMap',uv_map='P');i=t.n('ShaderNodeTexImage',interpolation='Cubic');i.image=bpy.data.images.load(path);t.l(u.outputs[0],i.inputs[0]);c=t.mix(t.math('MULTIPLY',t.ramp(t.noise(14/K,5),(.5,0),(.75,1)),.28),i.outputs[0],'#3a2a22');e=t.ramp(t.edge(.012*K),(.03,0),(.2,1));c=t.mix(t.math('MULTIPLY',e,edge),c,chip);a=t.ramp(t.ao(.12*K),(.3,1),(.8,0));c=t.mix(t.math('MULTIPLY',a,.5),c,'#2a1a18');return t.out(c,rough,met,t.noise(30/K,3),.08,coat=coat)
MAT={
 'brass':lambda:metal('brass','#e0ab45','#a06a24','#fff0b4','#3f7a68',.24,.88),
 'gold':lambda:metal('gold','#ffd05a','#d09a30','#fff8d0','#7a4a1c',.2,.88),
 'copper':lambda:metal('copper','#c86a3c','#8a3f24','#ffb98a','#3f7f70',.26,.88),
 'iron':lambda:metal('iron','#5a6272','#363c4a','#a9b6c8','#2a2430',.3,.75),
 'red':lambda:lacq('red','#c5352a','#7c1a1c','#e2584a','#e8b060'),
 'green':lambda:lacq('green','#2f8a72','#1c5a52','#54b092','#e8c880'),
 'blue':lambda:lacq('blue','#2f5fa8','#1c3870','#5a8ad0','#e8d8a8'),
 'wood':lambda:lacq('wood','#a8683a','#6e3f22','#c98a54','#e0b078',.5,edge=.5,coat=.1,bs=.35),
 'dwood':lambda:lacq('dwood','#6a3c28','#40221a','#8a543a','#b8845a',.5,edge=.5,coat=.1,bs=.35),
 'stone':lambda:stone('stone','#a9a8ae','#7d7c88','#d4d4da'),
 'tile':lambda:stone('tile','#4a5668','#2f384a','#8a9ab0','#3c5a58',.4),
 'ivory':lambda:plain('ivory','#fff3d9',.4,'#f0dcb4',.3),
 'cream':lambda:plain('cream','#ffe9c4',.7,'#f6d5a2'),
 'pink':lambda:plain('pink','#ff9a94',.6,'#f07f80'),
 'blush':lambda:plain('blush','#ff8a7a',.8),
 'black':lambda:plain('black','#1c1420',.18,coat=.8),
 'white':lambda:plain('white','#ffffff',.3,coat=.4),
 'mouth':lambda:plain('mouth','#7a1c26',.6),
 'rope':lambda:plain('rope','#d8432f',.8,'#9e2620',sc=40),
 'lamp':lambda:glow('lamp','#ffd98a','#ffc45a',.75),
 'teal':lambda:lacq('teal','#38b8ae','#1f7f86','#8ae8d8','#ffe6a0',.2,coat=.8),
 'amber':lambda:lacq('amber','#ff9a3c','#d8602a','#ffd07a','#ffe6a0',.2,coat=.8),
}
def M_(k):
    if k not in M: M[k]=MAT[k]()
    return M[k]
# ---------- 굽기와 내보내기 ----------
def world(top=1.1,mid=.78,bot=.42,band=2.6):
    w=bpy.data.worlds.new('w');bpy.context.scene.world=w;w.use_nodes=True;t=w.node_tree;g=t.nodes.new('ShaderNodeTexCoord');s=t.nodes.new('ShaderNodeSeparateXYZ');r=t.nodes.new('ShaderNodeValToRGB');t.links.new(g.outputs['Generated'],s.inputs[0]);m=t.nodes.new('ShaderNodeMath');m.operation='MULTIPLY_ADD';m.inputs[1].default_value=.5;m.inputs[2].default_value=.5;t.links.new(s.outputs[2],m.inputs[0]);t.links.new(m.outputs[0],r.inputs[0])
    e=r.color_ramp.elements;St=[(0,(bot*.9,bot*.85,bot)),(.42,(bot,bot*.95,bot)),(.5,(mid*.8,mid*.78,mid*.85)),(.66,(mid,mid,mid*1.05)),(.74,(band,band*.97,band*.9)),(.8,(band,band*.97,band*.9)),(.86,(top,top,top*1.04)),(1,(top,top,top*1.04))]
    while len(e)<len(St): e.new(.5)
    for x,(p,c) in zip(e,St): x.position=p;x.color=(*[q/3 for q in c],1)
    b=t.nodes['Background'];b.inputs[1].default_value=3;t.links.new(r.outputs[0],b.inputs[0])
def sun(e=1.2,rot=(.6,.35,0),ang=.3,col=(1,.95,.86)):
    l=bpy.data.lights.new('s','SUN');l.energy=e;l.angle=ang;l.color=col;o=bpy.data.objects.new('s',l);o.rotation_euler=rot;bpy.context.collection.objects.link(o);return o
def tris(o): o.data.calc_loop_triangles();return len(o.data.loop_triangles)
# 다른 부위에 파묻혀 밖에서 보이지 않는 면을 지운다
def cull(o,n=40):
    from mathutils.bvhtree import BVHTree
    bm=bmesh.new();bm.from_mesh(o.data);bm.faces.ensure_lookup_table();t=BVHTree.FromBMesh(bm);D=[]
    for i in range(n): z=1-(i+.5)/n;a=i*2.39996;r=math.sqrt(1-z*z);D.append(Vector((math.cos(a)*r,math.sin(a)*r,z)))
    kill=[]
    A=sum(f.calc_area() for f in bm.faces)
    K=bm.faces.layers.float.get('k')
    for f in bm.faces:
        if K and f[K]>1.5: continue
        if f.calc_area()>A*.004: continue # 넓은 면은 몇 점만 보고는 모른다
        q=Vector((0,0,1)).rotation_difference(f.normal);P=[f.calc_center_median()]+[v.co*.85+f.calc_center_median()*.15 for v in f.verts]
        if all(t.ray_cast(p+f.normal*1e-4,q@d)[0] is not None for p in P for d in D[::1 if len(P)<2 else 2]): kill.append(f)
    bmesh.ops.delete(bm,geom=kill,context='FACES');bm.to_mesh(o.data);bm.free();return len(kill)
def lift(o): # 지킬 부위를 떼어 낸다
    a=o.data.attributes.get('k')
    if not a: return None
    v=[d.value>.5 for d in a.data]
    if not any(v): return None
    q=copy(o)
    for p,x in((o,True),(q,False)):
        bm=bmesh.new();bm.from_mesh(p.data);bm.faces.ensure_lookup_table();bmesh.ops.delete(bm,geom=[f for f,y in zip(bm.faces,v) if y==x],context='FACES');bm.to_mesh(p.data);bm.free()
    return q
def slim(objs,target):
    for o in objs:cull(o)
    n=sum(tris(o) for o in objs)
    if n>target:
        K=[lift(o) for o in objs];k=sum(tris(q) for q in K if q);r=max(.2,(target-k)/max(1,n-k));print('지킨 면',k,'나머지 비율',round(r,2))
        for o,q in zip(objs,K):
            if len(o.data.polygons):
                m=o.modifiers.new('d','DECIMATE');m.ratio=r;m.use_collapse_triangulate=True;ap(o,m);o.data.set_sharp_from_angle(angle=math.radians(48))
            if q: join([o,q])
    print('면',n,'→',sum(tris(o) for o in objs))
def unwrap(objs,margin=.004):
    A=bpy.context
    for o in A.selected_objects:o.select_set(False)
    for o in objs:
        o.data.uv_layers.new(name='B');o.data.uv_layers['B'].active=True;o.data.uv_layers['B'].active_render=True;o.select_set(True)
    A.view_layer.objects.active=objs[0]
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(62),island_margin=0,area_weight=.3,correct_aspect=False);bpy.ops.uv.average_islands_scale();bpy.ops.object.mode_set(mode='OBJECT')
    for o in objs:
        me=o.data;u=np.zeros(len(me.loops)*2);me.uv_layers['B'].data.foreach_get('uv',u);u=u.reshape(-1,2);
        if 'w' in me.attributes: w=np.zeros(len(me.polygons));me.attributes['w'].data.foreach_get('value',w)
        else: w=np.full(len(me.polygons),o.get('w',1))
        for p in me.polygons: u[list(p.loop_indices)]*=w[p.index]
        me.uv_layers['B'].data.foreach_set('uv',u.ravel())
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(rotate=True,margin=margin,scale=True,margin_method='FRACTION');bpy.ops.object.mode_set(mode='OBJECT')
def bake(name,objs,size=512,gain=1,target=3500):
    slim(objs,target)
    unwrap(objs,2.2/size);img=bpy.data.images.new('bk',size,size,alpha=False)
    for m in M.values():
        q=m.node_tree.nodes.new('ShaderNodeTexImage');q.image=img;m.node_tree.nodes.active=q
    for o in bpy.context.selected_objects:o.select_set(False)
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0];bpy.context.scene.view_settings.exposure=0
    bpy.ops.object.bake(type='COMBINED',margin=0,use_clear=True)
    a=np.zeros(size*size*4,np.float32);img.pixels.foreach_get(a);a=a.reshape(size,size,4)
    from PIL import Image;from scipy.ndimage import distance_transform_edt as E
    m=a[:,:,:3].sum(2)>1e-6;from scipy.ndimage import binary_erosion as ER;c=ER(m,np.ones((3,3)));m=c|(m&(E(~c)>2.3)) # 조각 가장자리 한 줄은 어둡게 구워지므로 버리고 안쪽 색으로 채운다
    ix=E(~m,return_distances=False,return_indices=True);a=a[ix[0],ix[1]] # 빈 곳을 가까운 색으로 채워 이음매에 검은 줄이 없게
    im=Image.fromarray((np.clip(a[::-1,:,:3]*gain,0,1)*255+.5).astype('uint8'));im.save(f'{OUT}/{name}.png')
    mt=bpy.data.materials.new(name);mt.use_nodes=True;t=mt.node_tree;q=t.nodes.new('ShaderNodeTexImage');q.image=bpy.data.images.load(f'{OUT}/{name}.png');b=t.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=.9;t.links.new(q.outputs[0],b.inputs[0])
    for o in objs:
        o.data.materials.clear();o.data.materials.append(mt)
        for p in o.data.polygons:p.material_index=0
        o.data.uv_layers.remove(o.data.uv_layers['P'])
        for x in('w','k'):
            if x in o.data.attributes:o.data.attributes.remove(o.data.attributes[x])
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/{name}.glb',export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_tangents=False)
    print('만듦',name,'삼각형',sum(tris(o) for o in objs),size,flush=True)
