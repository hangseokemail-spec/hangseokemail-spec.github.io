# render.py [장 이름…] [--q]  온담 주전자를 직접 모델링해 Cycles로 찍고, 뜬 조각을 합쳐 img/에 넣는다. --q는 작게 빨리.
import bpy, bmesh, math, sys, os, json, numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as wv
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); I=H+'/img'; os.makedirs(I,exist_ok=True)
Q='--q' in sys.argv; RX=560 if Q else 1600; SP=8 if Q else 14
HDR=os.path.abspath(H+'/studio_small_09.hdr')
# ---------- 재질
def mat(n,c,r=.5,bump=0,scale=60,coat=0,bev=0,var=0,metal=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.25
    nrm=None
    if bev:
        v=t.nodes.new('ShaderNodeBevel');v.samples=4;v.inputs['Radius'].default_value=bev;nrm=v.outputs[0]
    if bump:
        g=t.nodes.new('ShaderNodeTexCoord');z=t.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=scale;z.inputs['Detail'].default_value=8;z.inputs['Roughness'].default_value=.65
        t.links.new(g.outputs['Object'],z.inputs['Vector'])
        p=t.nodes.new('ShaderNodeBump');p.inputs['Strength'].default_value=bump;p.inputs['Distance'].default_value=.01
        t.links.new(z.outputs[0],p.inputs['Height'])
        if nrm:t.links.new(nrm,p.inputs['Normal'])
        nrm=p.outputs[0]
    if var:
        g=t.nodes.new('ShaderNodeTexCoord');z=t.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=.9;z.inputs['Detail'].default_value=9;z.inputs['Roughness'].default_value=.62
        t.links.new(g.outputs['Object'],z.inputs['Vector']);mr=t.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=.3;mr.inputs[2].default_value=.7;mr.inputs[3].default_value=1-var;mr.inputs[4].default_value=1+var
        t.links.new(z.outputs[0],mr.inputs[0]);mx=t.nodes.new('ShaderNodeVectorMath');mx.operation='SCALE';mx.inputs[0].default_value=c
        t.links.new(mr.outputs[0],mx.inputs['Scale']);t.links.new(mx.outputs[0],b.inputs['Base Color'])
    if nrm:t.links.new(nrm,b.inputs['Normal'])
    return m
COL={'white':((.80,.775,.73),.42),'black':((.018,.017,.017),.38),'olive':((.135,.155,.045),.42)}
# ---------- 모양 (단위 1 = 10cm)
def obj(n,vs,fs,m,smooth=True):
    me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    if smooth:
        for p in me.polygons:p.use_smooth=True
    me.materials.append(m);return o
def rnd(pts,r,k=8):   # 꺾인 단면의 모서리를 둥글린다. r은 점마다
    out=[Vector(pts[0])]
    for i in range(1,len(pts)-1):
        a,b,c=map(Vector,(pts[i-1],pts[i],pts[i+1]));q=min(r[i],(a-b).length*.49,(c-b).length*.49)
        if q<1e-5:out.append(b);continue
        p0=b+(a-b).normalized()*q;p1=b+(c-b).normalized()*q
        for j in range(k+1):
            t=j/k;out.append(p0*(1-t)**2+b*2*t*(1-t)+p1*t*t)
    return out+[Vector(pts[-1])]
def lathe(n,pr,m,N=160,at=(0,0)):
    vs=[(at[0]+p[0]*math.cos(2*math.pi*j/N),at[1]+p[0]*math.sin(2*math.pi*j/N),p[1]) for p in pr for j in range(N)]
    fs=[(i*N+j,i*N+(j+1)%N,(i+1)*N+(j+1)%N,(i+1)*N+j) for i in range(len(pr)-1) for j in range(N)]
    return obj(n,vs,fs,m)
def spline(P,n=90):   # 캣멀롬
    P=[Vector(p) for p in P];P=[P[0]*2-P[1]]+P+[P[-1]*2-P[-2]];o=[]
    S=len(P)-3
    for q in range(n+1):
        u=q/n*S;i=min(int(u),S-1);t=u-i;a,b,c,d=P[i:i+4]
        o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return o
def sweep(n,pts,wh,m,pw=2.,hollow=False,N=40):   # xz 평면 안의 길을 따라 (너비 y, 두께) 단면을 민다
    vs=[];L=len(pts)
    def ring(p,t,w,h):
        t=t.normalized();nn=Vector((-t.z,0,t.x))
        for j in range(N):
            a=2*math.pi*j/N;c,s=math.cos(a),math.sin(a)
            vs.append(tuple(p+Vector((0,1,0))*w*math.copysign(abs(c)**(2/pw),c)+nn*h*math.copysign(abs(s)**(2/pw),s)))
    R=0
    for i,p in enumerate(pts):
        t=pts[min(i+1,L-1)]-pts[max(i-1,0)];w,h=wh(i/(L-1));ring(p,t,w,h);R+=1
    t=pts[-1]-pts[-2];w,h=wh(1)
    if hollow:
        ring(pts[-1]+t.normalized()*.004,t,w*.9,h*.9);ring(pts[-1],t,w*.8,h*.8);ring(pts[-1]-t.normalized()*.16,t,w*.72,h*.72);R+=3
    fs=[(i*N+j,i*N+(j+1)%N,(i+1)*N+(j+1)%N,(i+1)*N+j) for i in range(R-1) for j in range(N)]
    fs+=[tuple(range(N)),tuple(range((R-1)*N,R*N))]
    return obj(n,vs,fs,m)
def body_r(z):  # 몸통 반지름: 아래가 넓고 어깨에서 조금 휘어 든다
    t=(z-.2)/1.62;return .66-.20*t-.035*math.sin(math.pi*t)*-1
def kettle(col='white',at=(0,0),rot=0,dial=True,turn=0):
    c,r=COL[col];M=mat('k'+col,c,r,bump=.035,scale=90,coat=.12,bev=.035);D=mat('dark'+col,(.02,.018,.016),.5)
    O=mat('orange'+col,(.70,.085,.012),.45)
    parts=[]
    zs=[.2+1.6*i/40 for i in range(41)]
    pr=rnd([(0,.175),(.55,.175)]+[(body_r(z)-(.0),z) for z in (.22,)]+[(body_r(z),z) for z in zs[2:]]+[(.425,1.835),(.0,1.835)],[0,.03,.05]+[0]*39+[.02,0][:2]+[0,0],6)
    b=lathe('body',pr,M);parts.append(b)
    sp=spline([(-.50,0,.46),(-.74,0,.52),(-.93,0,.78),(-1.02,0,1.12),(-1.11,0,1.46),(-1.27,0,1.68),(-1.46,0,1.725)],120)
    parts.append(sweep('spout',sp,lambda t:(.135-.082*t**.75,)*2,M,2,True))
    hd=spline([(.42,0,1.60),(.66,0,1.665),(.90,0,1.63),(1.035,0,1.44),(1.02,0,1.15),(.93,0,.90),(.83,0,.72)],120)
    def wh(t):
        e=min(1,((1-t)/.05))**.5 if t>.95 else 1
        return (.135-.02*t)*max(e,.15),.052*max(e,.15)
    parts.append(sweep('handle',hd,wh,M,3.2))
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:p.select_set(True)
    bpy.context.view_layer.objects.active=b;bpy.ops.object.join()
    grp=[b]
    grp.append(lathe('gap',[(0,1.80),(.447,1.80),(.447,1.846),(0,1.846)],D))
    grp.append(lathe('lid',rnd([(0,1.846),(.452,1.846),(.44,1.905),(.06,1.93),(.055,1.99),(.12,2.0),(.125,2.055),(0,2.06)],[0,.015,.03,.03,.02,.012,.02,0],6),M))
    # 받침: 앞으로 길게 뻗은 둥근 판, 앞쪽에 다이얼
    BY=-1.22
    W_,y0,hh=.86,BY,.15
    def stad(ins,z):
        R=W_-ins;v=[]
        for j in range(97):a=math.pi*j/96;v.append((R*math.cos(a),R*math.sin(a),z))
        for j in range(97):a=math.pi+math.pi*j/96;v.append((R*math.cos(a),y0+R*math.sin(a),z))
        return v
    prof=[(.05,.0),(.03,.02)]+[(.045*(1-math.sin(a)),hh-.045+.045*(1-math.cos(a)) ) for a in []]
    prof+=[(0,.04),(0,hh-.05)]+[(.05-.05*math.cos(q*math.pi/2/8),hh-.05+.05*math.sin(q*math.pi/2/8)) for q in range(1,9)]
    vs=[];
    for a_,z in prof:vs+=stad(a_,z)
    N=194;fs=[(i*N+j,i*N+(j+1)%N,(i+1)*N+(j+1)%N,(i+1)*N+j) for i in range(len(prof)-1) for j in range(N)]+[tuple(range((len(prof)-1)*N,len(prof)*N))]
    base=obj('base',vs,fs,M);base.modifiers.new('e','EDGE_SPLIT').split_angle=math.radians(35);grp.append(base)
    grp.append(lathe('ring',[(.25,hh+.001),(.384,hh+.001),(.384,hh-.0)],D,at=(0,BY)))
    # 다이얼: 옆면에 가는 홈
    N2=360;pr=rnd([(.36,hh+.004),(.36,hh+.18),(.335,hh+.20),(.325,hh+.192),(0,hh+.19)],[0,.02,.01,.01,0],6)
    vs=[];
    for p in pr:
        for j in range(N2):
            a=2*math.pi*j/N2;g=(.0045*(1 if j%6<3 else -1)) if p.y<hh+.17 and p.x>.35 else 0
            vs.append(((p.x+g)*math.cos(a),BY+(p.x+g)*math.sin(a),p.y))
    fs=[(i*N2+j,i*N2+(j+1)%N2,(i+1)*N2+(j+1)%N2,(i+1)*N2+j) for i in range(len(pr)-1) for j in range(N2)]
    dl=obj('dial',vs,fs,M);dl.modifiers.new('e','EDGE_SPLIT').split_angle=math.radians(30);grp.append(dl)
    def bar(n,a,r0,r1,w,z,h,m):
        d=Vector((math.cos(a),math.sin(a)));q=Vector((-d.y,d.x));P=[d*r0+q*w,d*r1+q*w,d*r1-q*w,d*r0-q*w]
        v=[(p.x,BY+p.y,z) for p in P]+[(p.x,BY+p.y,z+h) for p in P]
        return obj(n,v,[(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,False)
    grp.append(bar('mark',math.radians(turn),.14,.315,.012,hh+.188,.006,O))
    T=[]
    for k in range(100):
        a=math.radians(turn-3.6*k) ;T.append(bar('t',a,.42,.505 if k%5==0 else .47,.0035 if k%5 else .0048,hh-.001,.0022,D))
    bpy.ops.object.select_all(action='DESELECT')
    for p in T:p.select_set(True)
    bpy.context.view_layer.objects.active=T[0];bpy.ops.object.join();grp.append(T[0])
    e=bpy.data.objects.new('K',None);bpy.context.collection.objects.link(e)
    for o in grp:o.parent=e
    e.location=(*at,0);e.rotation_euler=(0,0,math.radians(rot));return grp
# ---------- 장면
def scene(sky=.3,floor=(.80,.60,.38)):
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;t=w.node_tree;e=t.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(HDR)
    t.links.new(e.outputs[0],t.nodes['Background'].inputs[0]);t.nodes['Background'].inputs[1].default_value=sky
    s.render.engine='CYCLES';s.cycles.samples=SP;s.cycles.use_denoising=True;s.cycles.max_bounces=4;s.render.use_persistent_data=True;s.cycles.adaptive_threshold=.05 if Q else .02
    s.render.resolution_x=RX;s.render.resolution_y=RX*9//16;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.35
    s.render.image_settings.file_format='PNG'
    bpy.ops.mesh.primitive_plane_add(size=60);f=bpy.context.object;f.name='floor';f.data.materials.append(mat('floor',floor,.9,bump=.22,scale=22,var=.05));return s,f
def cam(s,tgt,pitch,dist,lens=85,sx=0,sy=0,roll=0,yaw=0,f=0,foc=None):
    c=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',c);s.collection.objects.link(o);p,y=math.radians(pitch),math.radians(yaw)
    o.location=Vector(tgt)+dist*Vector((math.sin(y)*math.cos(p),-math.cos(y)*math.cos(p),math.sin(p)));o.rotation_euler=(math.pi/2-p,0,y);c.lens=lens;c.shift_x=sx;c.shift_y=sy;c.clip_end=500
    if f:c.dof.use_dof=True;c.dof.aperture_fstop=f;c.dof.focus_distance=foc or dist
    s.camera=o;bpy.context.view_layer.update();return o
def sun(s,az,el,col,E,ang=1.6):   # az: 해가 있는 쪽(0=오른쪽 +x, 90=뒤 +y)
    l=bpy.data.lights.new('s','SUN');l.energy=E;l.color=col;l.angle=math.radians(ang);o=bpy.data.objects.new('s',l);s.collection.objects.link(o)
    a,e=math.radians(az),math.radians(el);d=Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)));o.rotation_euler=d.to_track_quat('Z','Y').to_euler();return o
def shot(s,n,alpha=False,sp=0):
    n=f'_{TAG}{n}';s.cycles.samples=sp or SP
    s.render.film_transparent=alpha;s.render.image_settings.color_mode='RGBA' if alpha else 'RGB';s.render.filepath=f'{I}/{n}.png';bpy.ops.render.render(write_still=True)
    return np.asarray(Image.open(f'{I}/{n}.png')).astype(float)
def inch(s,p):
    v=wv(s,s.camera,Vector(p));return [round(v.x*13.333,3),round((1-v.y)*7.5,3)]
TAG='';P={}
def save(a,n,q=93):
    im=Image.fromarray(np.clip(a,0,255).astype('uint8'));im.save(f'{I}/{n}',**({'quality':q} if n.endswith('jpg') else {}))
def layers(s,f,ks,n,lo=0,sp=8):   # 바닥 그림(글 아래) + 주전자와 그림자(글 위, 투명)
    full=shot(s,'_full')
    for o in ks:o.hide_render=True
    flo=shot(s,'_floor',sp=sp)
    for o in ks:o.hide_render=False
    f.hide_render=True;k=shot(s,'_k',True,sp);f.hide_render=False
    dark=np.array([38,22,24.]);sh=np.clip(((flo-full)/(flo-dark)).mean(2),0,1);sh=np.clip((sh-lo)/(1-lo),0,1) if lo else np.where(sh<.03,0,sh)
    a=k[...,3]/255;out=np.zeros((*a.shape,4));A=a+(1-a)*sh
    out[...,:3]=(full*a[...,None]+dark*((1-a)*sh)[...,None])/np.maximum(A,1e-4)[...,None];out[...,3]=A*255
    save(flo,n+'-floor.jpg');save(out,n+'-top.png')
def s1():
    s,f=scene(.32,(.86,.60,.34));s.view_settings.exposure=.62;g=kettle(rot=0,turn=60);cam(s,(-.02,-.25,.75),50,17,lens=84)
    sun(s,-24,21,(1,.80,.56),4.6);layers(s,f,g,'s1')
def s2():
    s,f=scene(.32,(.84,.60,.36));g=kettle(rot=0,turn=60);cam(s,(-1.42,.96,0),62,19,lens=64)
    base=sun(s,200,42,(1,.93,.82),4.2);full=shot(s,'_full')
    for o in g:o.hide_render=True
    flo=shot(s,'_floor',sp=8);bpy.data.objects.remove(base)
    f.hide_render=True
    for o in g:o.hide_render=False
    a=shot(s,'_k',True,8)[...,3:]/255;f.hide_render=False
    w=s.world.node_tree.nodes['Background'].inputs[1];w.default_value=0;s.view_settings.view_transform='Raw';s.view_settings.look='None';s.cycles.max_bounces=0
    f.data.materials.clear();f.data.materials.append(mat('w',(1,1,1),1))
    for o in g:o.visible_camera=False
    m=np.ones(a.shape);tip=[]
    N=7;el=31.5
    for i in range(N):
        th=180-180*i/(N-1)      # 그림자가 눕는 쪽
        u=sun(s,th+180,el,(1,1,1),1.5,.9);r=shot(s,'_s',sp=4);bpy.data.objects.remove(u)
        r=r[...,:1]/np.median(r[r>40]);r=1-np.clip((1-r)*1.2-.12,0,1);k=.47
        m*=1-k*np.clip(1-r,0,1);L=2.06/math.tan(math.radians(el));t=math.radians(th);tip.append([inch(s,(math.cos(t)*(L+q),math.sin(t)*(L+q),0)) for q in (0,-.42)])
    tint=m**np.array([[[.86,1.0,1.06]]]);out=flo*tint
    full=full*a+out*(1-a);save(full,'s2.jpg');P['s2']=tip
def s3():   # 90도에서 95도까지 한 토막. 붉은 판과 모래빛 판 사이에 팬 짙은 호가 이전 제품의 빈 눈금이고, 온담의 눈금이 그 안에 솟는다
    s,f=scene(.24,(.03,.02,.015));s.view_settings.exposure=.5;cam(s,(0,0,0),90,6,lens=162)
    CX,CY,RO,RI,ST,A90=2.5,24.4,22.,19.7,6.05,-3.6     # 화면 인치: 호의 중심, 바깥과 안쪽 반지름, 한 칸의 각도, 90도의 각도
    U=lambda x,y:((x-6.6665)/10,(3.75-y)/10);c=U(CX,CY)
    R=mat('r3',(.50,.024,.004),.6,bump=.05,scale=70);D=mat('d3',(.018,.010,.007),.7,bump=.05,scale=70);S=mat('s3',(.86,.56,.29),.75,bump=.08,scale=50,var=.04);C=mat('c3',(.84,.76,.64),.5,bump=.03,scale=80)
    f.data.materials.clear();f.data.materials.append(D)
    def ring(n,a,b,z,m):lathe(n,rnd([(a,-.01),(a,z),(b,z),(b,-.01)],[0,.006,.006,0],5),m,N=1600,at=c)
    ring('red',RO/10,4.2,.018,R);ring('sand',.8,RI/10,.016,S)
    A=lambda k:math.radians(A90+ST*(k-90))
    def pt(k,r):return CX+r*math.sin(A(k)),CY-r*math.cos(A(k))
    def bar(k,r0,r1,w,h,m):   # w는 인치
        d=Vector((math.sin(A(k)),math.cos(A(k))));q=Vector((d.y,-d.x));o=Vector(c)
        B=[o+d*r0/10+q*w/20,o+d*r1/10+q*w/20,o+d*r1/10-q*w/20,o+d*r0/10-q*w/20]
        b=obj('b',[(p.x,p.y,-.005) for p in B]+[(p.x,p.y,h) for p in B],[(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,False)
        v=b.modifiers.new('v','BEVEL');v.width=.004;v.segments=3
    for k in (90,95):bar(k,RI-.1,RO+.1,.62,.022,C)
    for k in (91,93,94):bar(k,RI-.12,RI+1.4,.2,.032,C)
    bar(92,12,28,.26,.05,R)
    sun(s,28,27,(1,.84,.62),5.0,1.2);save(shot(s,'_full'),'s3.jpg')
    P['s3']={k:[pt(k,r) for r in (RI+1.78,RI,RO,RO+.45)] for k in range(90,96)}
def ground(s,x,y):   # 화면의 (x,y)인치가 닿는 바닥의 점
    c=s.camera;fr=c.data.view_frame(scene=s);w=max(v.x for v in fr);h=max(v.y for v in fr);z=-fr[0].z
    d=c.matrix_world.to_3x3()@Vector(((x/13.333*2-1)*w,(1-y/7.5*2)*h,-z));o=c.matrix_world.translation;return o+d*(-o.z/d.z)
def s4():   # 큰 올리브가 왼쪽에서 잘리고, 흰색과 검정이 값 옆에 선다. 저녁 해가 오른쪽에서 낮게 든다
    s,f=scene(.30,(.88,.58,.31));s.view_settings.exposure=.5;cam(s,(0,0,0),50,24,lens=88);g=[]
    for c,(x,y),k,rot in (('olive',(1.5,4.6),2.25,8),('white',(11.2,5.45),1.0,-12),('black',(12.05,1.95),.7,-22)):
        q=ground(s,x,y);h=kettle(c,at=(q.x,q.y),rot=rot,turn=60);h[0].parent.scale=(k,)*3;g+=h
    sun(s,-6,17,(1,.60,.31),5.6,1.2);layers(s,f,g,'s4',.05,12)
for n in [x for x in sys.argv[1:] if x[0]!='-'] or ['s1','s2','s3','s4']:
    TAG=n;P={};globals()[n]()
    json.dump(P,open(f'{I}/{n}.json','w'))
    for x in os.listdir(I):
        if x.startswith('_'+n):os.remove(I+'/'+x)
