# 금융 카드의 유리 물건을 Blender(pip install bpy)로 그린다: python glass.py all 640 56 → /tmp/glass/, 이어서 python cut.py
import bpy, math, sys, time
from mathutils import Vector
C=dict(sky='#4aa8f0',blue='#3b74ea',aqua='#2fc4c0',mint='#4fd1a0',lilac='#9a86f0',violet='#7a5fe6',pink='#f583a8',coral='#ff6b5e',peach='#ffa070',lemon='#ffd23f',red='#f0323c',green='#25b566',ink='#1c2740',white='#ffffff')
def lin(h):
    h=h.lstrip('#'); f=lambda v:(v/12.92 if v<=.04045 else((v+.055)/1.055)**2.4); return tuple(f(int(h[i:i+2],16)/255) for i in(0,2,4))+(1,)
def setin(b,**k):
    for n,v in k.items():
        if n in b.inputs: b.inputs[n].default_value=v
def lt(h,k=.5):
    return tuple(v+(1-v)*k for v in lin(h)[:3])+(1,)
def glass(a,b=None,rough=.06,axis='Z',trans=.92,soft=.0,k=0):
    m=bpy.data.materials.new('g'); m.use_nodes=True; nt=m.node_tree; p=nt.nodes['Principled BSDF']
    setin(p,**{'Roughness':rough,'IOR':1.42,'Transmission Weight':trans,'Coat Weight':.6,'Coat Roughness':.02,'Subsurface Weight':0})
    if b:
        t=nt.nodes.new('ShaderNodeTexCoord'); s=nt.nodes.new('ShaderNodeSeparateXYZ'); r=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(t.outputs['Generated'],s.inputs[0]); nt.links.new(s.outputs[axis],r.inputs[0]); r.color_ramp.elements[0].color=lt(C[b],k or .42); r.color_ramp.elements[1].color=lt(C[a],k or .5); r.color_ramp.elements[0].position=.05; r.color_ramp.elements[1].position=.95; nt.links.new(r.outputs[0],p.inputs['Base Color'])
    else: p.inputs['Base Color'].default_value=lt(C[a],k or .45)
    return m
def solid(a,rough=.25,metal=0):
    m=bpy.data.materials.new('s'); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=lin(C[a]); setin(p,**{'Roughness':rough,'Metallic':metal,'Coat Weight':.5}); return m
ROOT=None
def fin(o,m,bev=0,seg=5,smooth=True):
    o.data.materials.append(m)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg; b.limit_method='ANGLE'
    if smooth:
        for f in o.data.polygons: f.use_smooth=True
    o.parent=ROOT; return o
def box(x,y,z,w,d,h,m,bev=.06,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z),rotation=rot); o=bpy.context.object; o.scale=(w,d,h); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); return fin(o,m,bev)
def cyl(x,y,z,r,h,m,bev=.03,rot=(0,0,0),v=96):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,location=(x,y,z),rotation=rot,vertices=v); return fin(bpy.context.object,m,bev)
def sph(x,y,z,r,m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=(x,y,z),segments=96,ring_count=48); return fin(bpy.context.object,m)
def tor(x,y,z,R,r,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,location=(x,y,z),rotation=rot,major_segments=128,minor_segments=24); return fin(bpy.context.object,m)
def lathe(pts,m,x=0,y=0,z=0,s=1,shell=0):
    import bmesh
    me=bpy.data.meshes.new('l'); bm=bmesh.new(); N=128; rings=[]
    for r,h in pts: rings.append([bm.verts.new((r*s*math.cos(2*math.pi*i/N),r*s*math.sin(2*math.pi*i/N),h*s)) for i in range(N)])
    for a,b in zip(rings,rings[1:]):
        for i in range(N): bm.faces.new((a[i],a[(i+1)%N],b[(i+1)%N],b[i]))
    if not shell: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); o=bpy.data.objects.new('l',me); bpy.context.collection.objects.link(o); o.location=(x,y,z)
    if shell: q=o.modifiers.new('s','SOLIDIFY'); q.thickness=shell; q.offset=0
    return fin(o,m)
def smoothpts(p,n=10):
    out=[]
    for i in range(len(p)-1):
        a,b,c,d=p[max(i-1,0)],p[i],p[i+1],p[min(i+2,len(p)-1)]
        for k in range(n):
            t=k/n; out.append(tuple(.5*(2*b[j]+(c[j]-a[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(3*b[j]-a[j]-3*c[j]+d[j])*t**3) for j in(0,1)))
    return [(max(r,.001),h) for r,h in out+[p[-1]]]
def rod(a,b,r,m):
    a,b=Vector(a),Vector(b); d=b-a; bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=d.length,location=(a+b)/2,rotation=d.to_track_quat('Z','Y').to_euler(),vertices=48); return fin(bpy.context.object,m,r*.6)
P=math.pi
# 물건은 정면이 -Y, 크기는 2.2 안쪽
def brief():
    g=glass('sky','blue',.1); w=solid('white',.35); k=solid('ink',.3)
    box(.16,.24,1.2,1.75,.12,2.2,glass('aqua','sky',.12),.05,(0,.12,0)); box(0,0,1.15,1.8,.16,2.25,g,.06)
    box(0,-.1,1.93,1.4,.06,.24,w,.03); box(-.36,-.1,1.28,.68,.06,.72,solid('lemon',.3),.03); cyl(-.36,-.14,1.22,.2,.05,solid('coral'),.02,(P/2,0,0))
    for i in range(4): box(.4,-.1,1.55-i*.18,.62,.05,.07,w,.02)
    for i in range(3): box(0,-.1,.72-i*.18,1.4,.05,.07,w,.02)
def globaldaily():
    sph(0,0,1.32,.92,glass('sky','violet',.03)); w=solid('white',.2)
    for a in(0,P/3,2*P/3): tor(0,0,1.32,.93,.018,w,(P/2,0,a))
    for z in(-.45,0,.45): tor(0,0,1.32+z,math.sqrt(.93**2-z*z),.018,w)
    for x,y,z in((-.5,-.68,1.72),(.35,-.86,1.45),(.55,-.6,.95)): sph(x,y,z,.085,solid('coral'))
    for i in range(3): box(.05*i,-.05*i,.05+.11*i,1.9,1.4,.07,glass('lilac','sky',.12) if i%2 else solid('white',.4),.03,(0,0,.12*(i-1)))
def seokonomy(): # 접은 경제 신문
    w=solid('white',.35); k=glass('peach','coral',.1)
    box(.1,.22,1.05,2.0,.1,2.0,solid('white',.4),.03,(0,.09,0)); box(0,0,1.0,2.05,.16,1.95,k,.05)
    box(0,-.1,1.68,1.66,.05,.26,w,.03)
    for i,h in enumerate((.3,.48,.4,.72)): box(-.68+i*.25,-.1,.62+h/2,.17,.06,h,w if i<3 else solid('red',.25),.02)
    for i in range(4): box(.52,-.1,1.32-i*.19,.58,.05,.075,w,.02)
    box(0,-.1,.32,1.66,.05,.075,w,.02)
def guru13f():
    K=smoothpts([(.62,0),(.64,.12),(.56,.22),(.5,.3),(.32,.46),(.23,.8),(.2,1.2),(.26,1.4),(.4,1.48),(.27,1.56),(.27,1.62),(.42,2.0),(.36,2.06),(.12,2.14)]); m=glass('lilac','violet',.05)
    lathe(K,m,-.3,.1); box(-.3,.1,2.33,.1,.1,.42,m,.03); box(-.3,.1,2.38,.3,.1,.1,m,.03)
    q=smoothpts([(.42,0),(.44,.1),(.36,.2),(.2,.38),(.15,.7),(.27,.78),(.15,.86)]); a=glass('pink','peach',.05); lathe(q,a,.68,-.35); sph(.68,-.35,1.05,.27,a)
def radar():
    m=glass('aqua','green',.05,k=.72); prof=[(r,.55*r*r) for r in[.001+i*1.05/30 for i in range(31)]]
    o=lathe(prof,m,0,0,1.25,1,.07); o.rotation_euler=(math.radians(52),0,math.radians(28)); 
    d=(Vector((0,0,1))); import mathutils; e=mathutils.Euler(o.rotation_euler).to_matrix()@d; b=Vector((0,0,1.25)); tip=b+e*.82; rod(b,tip,.06,solid('white',.2)); sph(*tip,.19,solid('coral'))
    lathe(smoothpts([(.55,0),(.55,.1),(.3,.2),(.12,.5),(.1,1.2)]),glass('mint','green',.08,k=.6))
def regime(): # 나침반. 바늘이 상승장이나 하락장을 가리키는 것으로 읽히지 않게 눈금에 색을 쓰지 않는다
    cyl(0,0,1.15,1.12,.34,glass('lemon','peach',.08),.1,(P/2,0,0)); cyl(0,-.14,1.15,.92,.12,solid('white',.35),.04,(P/2,0,0)); tor(0,0,2.38,.16,.05,glass('lemon','peach',.08),(P/2,0,0))
    for i in range(12):
        a=2*P*i/12; b=i%3==0; box(.76*math.cos(a),-.22,1.15+.76*math.sin(a),.2 if b else .11,.05,.07 if b else .04,solid('ink'),.015,(0,-a,0))
    for sgn,c in((1,'coral'),(-1,'ink')):
        import bmesh
        a=math.radians(62); u=Vector((math.cos(a),0,math.sin(a)))*sgn; v=Vector((-u.z,0,u.x)); o=Vector((0,-.3,1.15)); me=bpy.data.meshes.new('n'); bm=bmesh.new(); q=[o+u*.66,o+v*.15,o-v*.15]; f=[bm.verts.new(p) for p in q]; g=[bm.verts.new(p+Vector((0,-.07,0))) for p in q]
        bm.faces.new(f); bm.faces.new(g[::-1]); [bm.faces.new((f[i],f[(i+1)%3],g[(i+1)%3],g[i])) for i in range(3)]; bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); ob=bpy.data.objects.new('n',me); bpy.context.collection.objects.link(ob); fin(ob,solid(c,.2),0,5,False)
    sph(0,-.36,1.15,.09,solid('white',.2))
def ta():
    for x,l,h,c in((-.95,.35,.75,'blue'),(-.32,.2,.95,'red'),(.32,.75,.85,'red'),(.95,1.15,1.05,'red')):
        rod((x,0,l-.2),(x,0,l+h+.28),.05,solid('red' if c=='red' else 'blue',.25)); box(x,0,l+h/2,.5,.5,h,glass('coral' if c=='red' else 'sky',c,.05),.08)
def fund():
    k=glass('sky','blue',.05); lathe(smoothpts([(.72,0),(.72,.12),(.26,.24),(.11,.42),(.1,1.95)]),k); sph(0,0,2.05,.2,solid('coral')); t=.17
    L=(-.98,0,2.0-t); R=(.98,0,2.0+t); rod(L,R,.085,k); w=solid('white',.3)
    for (x,_,z),n in((L,1),(R,0)):
        zz=z-.88; sph(x,0,z,.09,w)
        for a in(0,2*P/3,4*P/3): rod((x,0,z),(x+.56*math.cos(a+.4),.56*math.sin(a+.4),zz),.022,w)
        lathe(smoothpts([(.02,-.3),(.38,-.2),(.6,.02),(.63,.06)]),glass('violet','lilac',.05,k=.35),x,0,zz,1,.05)
        if n: sph(x-.2,-.05,zz+.12,.27,solid('coral',.2)); sph(x+.24,-.1,zz+.08,.22,solid('coral',.2))
        else: sph(x,-.05,zz+.08,.24,solid('lemon',.2))
def pb():
    box(0,0,1.25,1.0,.5,2.4,glass('sky','violet',.1),.2)
    for z,c in((1.98,'green'),(1.25,'lemon'),(.52,'red')): 
        cyl(0,-.25,z,.33,.1,solid('white',.2),.04,(P/2,0,0)); o=sph(0,-.28,z,.27,solid(c,.08)); o.scale=(1,.55,1)
def lab():
    fl=smoothpts([(.02,.0),(.92,.02),(1.04,.14),(.9,.42),(.36,1.35),(.29,1.55),(.29,1.95),(.4,2.06)]); lathe(fl,glass('mint','aqua',.03,trans=1,k=.8),0,0,0,1,.05)
    lathe(smoothpts([(.02,.06),(.84,.08),(.95,.17),(.85,.4),(.58,.86),(.001,.86)]),glass('mint','mint',.06,trans=.55,k=.35))
    for x,y,z,r,c in((-.3,-.62,.62,.13,'white'),(.14,-.7,.42,.1,'white'),(.42,-.5,.62,.08,'white'),(0,0,1.25,.09,'lemon'),(.05,0,1.6,.075,'coral')): sph(x,y,z,r,solid(c,.1))
    sph(.0,0,2.38,.17,solid('lemon',.15)); sph(.34,0,2.7,.11,solid('coral',.15))
def wealth():
    box(0,0,1.12,1.95,1.3,1.8,glass('lilac','blue',.1),.16); box(0,-.64,1.12,1.6,.12,1.45,glass('sky','lilac',.12),.08)
    cyl(-.1,-.76,1.12,.44,.14,solid('white',.2),.04,(P/2,0,0)); 
    for i in range(3): a=P/3*i+.3; d=Vector((math.cos(a),0,math.sin(a)))*.32; c=Vector((-.1,-.88,1.12)); rod(c-d,c+d,.045,solid('lemon',.2,.3))
    sph(-.1,-.88,1.12,.12,solid('coral')); 
    for x in(-.7,.7): cyl(x,-.3,.12,.13,.24,solid('white',.3),.04)
    for z in(.75,1.5): box(.72,-.72,z,.1,.12,.26,solid('white',.25),.03)
def retire():
    import bmesh
    n=8; Rr=1.42
    for i in range(n):
        pts=[]; me=bpy.data.meshes.new('u'); bm=bmesh.new(); g=[]
        for a in range(9):
            row=[]; th=2*P*(i+a/8)/n
            for q in range(13):
                f=q/12*math.radians(68); sag=1-.05*math.sin(P*a/8)*(q/12)**2; row.append(bm.verts.new((Rr*math.sin(f)*math.cos(th)*sag,Rr*math.sin(f)*math.sin(th)*sag,Rr*math.cos(f)-.0+.06*math.sin(P*a/8)*(q/12)**3)))
            g.append(row)
        for a in range(8):
            for q in range(12): bm.faces.new((g[a][q],g[a+1][q],g[a+1][q+1],g[a][q+1]))
        bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); o=bpy.data.objects.new('u',me); bpy.context.collection.objects.link(o); o.location=(-.1,0,1.15); o.rotation_euler=(.12,.25,0); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.05; fin(o,glass('peach','coral',.06) if i%2 else solid('white',.3))
    rod((-.42,0,.0),(.24,0,2.5),.06,solid('white',.2)); sph(.24,0,2.5,.1,solid('coral')); sph(.66,-.5,.36,.33,solid('coral',.15)); cyl(0,0,-.02,1.15,.14,solid('lemon',.4),.06)
def helix(n=1.7,L=5.6,R=1.0): # 이중 나선. 염기 넷은 네 가지 색
    N=220; pt=lambda t,ph:(L*(t-.5),R*math.cos(2*P*n*t+ph),1.1+R*math.sin(2*P*n*t+ph)); off=2.3
    for ph,m in((0,glass('sky','blue',.05,k=.4)),(off,glass('lilac','violet',.05,k=.4))):
        cu=bpy.data.curves.new('c','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.17; cu.bevel_resolution=8; cu.use_fill_caps=True; sp=cu.splines.new('POLY'); sp.points.add(N)
        for i in range(N+1): sp.points[i].co=(*pt(i/N,ph),1)
        o=bpy.data.objects.new('c',cu); bpy.context.collection.objects.link(o); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.convert(target='MESH'); o=bpy.context.object; fin(o,m); o.select_set(False)
    B=[('coral','lemon'),('green','sky'),('lemon','coral'),('sky','green'),('green','sky')]; M={c:solid(c,.18) for c in('coral','lemon','green','sky')}; q=20
    for i in range(q):
        t=(i+.5)/q; a,b=Vector(pt(t,0)),Vector(pt(t,off)); c=(a+b)/2; x,y=B[(i*7)%5]; rod(a,c,.1,M[x]); rod(c,b,.1,M[y])
def bioinfo(): helix()
def bioinfo_v(): helix() # 휴대폰에서 세워 쓰는 것
def aimanual(): # 말풍선 둘
    w=solid('white',.3); g=glass('sky','blue',.08); box(-.12,.2,1.55,1.95,.3,1.25,g,.24); box(-.72,.2,.86,.3,.22,.3,g,.05,(0,.78,0))
    for i,l in enumerate((1.3,1.3,.8)): box(-.12-(1.3-l)/2,0,1.86-i*.29,l,.06,.11,w,.03)
    p=solid('lemon',.2); box(.5,-.35,.55,1.15,.3,.75,p,.2); box(.85,-.35,.2,.22,.2,.22,p,.04,(0,.78,0)); k=solid('ink',.3)
    rod((.22,-.55,.56),(.42,-.55,.36),.06,k); rod((.42,-.55,.36),(.8,-.55,.78),.06,k)
def workroom(): # 로봇 얼굴
    g=glass('lilac','violet',.08); w=solid('white',.3); box(0,0,1.15,1.95,1.1,1.5,g,.36); box(0,-.56,1.15,1.5,.1,.95,w,.2); k=solid('ink',.2)
    for x in(-.36,.36): o=sph(x,-.62,1.24,.13,k); o.scale=(1,.5,1.25)
    for i in range(24):
        a=P+P*(i)/24; b=P+P*(i+1)/24; rod((.2*math.cos(a),-.64,.98+.14*math.sin(a)),(.2*math.cos(b),-.64,.98+.14*math.sin(b)),.032,k)
    for x in(-1.06,1.06): cyl(x,0,1.15,.24,.2,solid('lemon',.2),.06,(0,P/2,0))
    rod((0,0,1.85),(0,0,2.25),.05,w); sph(0,0,2.34,.15,solid('coral',.15)); box(0,0,.2,1.0,.7,.3,g,.12)
def dangol(): # 책 더미와 영화 필름
    w=solid('white',.4)
    for z,h,x,r,c in((.2,.36,0,.06,('sky','blue')),(.6,.36,.08,-.1,('pink','coral')),(.96,.3,-.06,.08,('mint','green'))):
        o=box(x,0,z,2.0,1.35,h,glass(*c,.08),.05,(0,0,r)); box(x+.05,-.06,z,1.94,1.32,h*.62,w,.02,(0,0,r))
    cyl(.1,-.1,1.72,.62,.26,glass('lemon','peach',.08),.06,(P/2,0,0)); cyl(.1,-.26,1.72,.13,.06,w,.02,(P/2,0,0))
    for i in range(5): a=2*P*i/5+P/2; cyl(.1+.37*math.cos(a),-.26,1.72+.37*math.sin(a),.12,.06,w,.02,(P/2,0,0))
def gugutop(): # 층층이 올라가는 탑
    z=0
    for i,c in enumerate((('sky','blue'),('lilac','violet'),('pink','coral'))):
        r=.95-i*.22; cyl(0,0,z+.3,r,.56,glass(*c,.08),.06); cyl(0,0,z+.62,r+.14,.12,solid('white',.3),.05)
        for a in(-1.9,-1.15,-.4): cyl(r*math.cos(a)*1.0,r*math.sin(a),z+.3,.11,.12,solid('lemon',.2),.03,(P/2,0,a+P/2))
        z+=.68
    bpy.ops.mesh.primitive_cone_add(radius1=.52,radius2=.02,depth=.62,location=(0,0,z+.3),vertices=96); fin(bpy.context.object,glass('peach','coral',.08),.03); rod((0,0,z+.55),(0,0,z+.95),.03,solid('white')); box(.17,0,z+.85,.34,.04,.2,solid('red',.2),.01)
def blockpang(): # 동물 얼굴 블록
    k=solid('ink',.2)
    for x,z,c in((-.56,.55,('sky','blue')),(.56,.55,('lemon','peach')),(0,1.62,('pink','coral'))):
        g=glass(*c,.08); box(x,0,z,1.0,.9,1.0,g,.26)
        for s in(-.28,.28): sph(x+s,0,z+.52,.17,g); o=sph(x+s*.62,-.46,z+.06,.075,k)
        o=sph(x,-.47,z-.1,.09,solid('white',.2)); o.scale=(1.3,.5,.9)
def album(): # 사진 두 장
    w=solid('white',.35); box(.3,.25,1.25,1.5,.08,1.75,w,.03,(0,.16,0)); box(.33,.2,1.38,1.24,.05,1.2,glass('lemon','peach',.1),.02,(0,.16,0))
    box(-.2,-.05,1.05,1.6,.1,1.9,w,.03,(0,-.1,0)); box(-.2,-.12,1.2,1.32,.06,1.3,glass('sky','blue',.08),.02,(0,-.1,0)); sph(.12,-.18,1.52,.16,solid('lemon',.15))
    for x,r in((-.48,.42),(.02,.3)): o=sph(x,-.17,.62,r,glass('mint','green',.1)); o.scale=(1.2,.12,.95)
def travel(): # 접은 지도와 핀
    w=solid('white',.35)
    for i,c in enumerate(('mint','sky','mint')): box(-.74+i*.74,0,.12+(.0 if i!=1 else .0),.76,1.7,.1,glass(c,'aqua',.12),.02,(0,(-.16 if i%2 else .16),0))
    for a,b in(((-.85,-.5),(-.3,.1)),((-.3,.1),(.35,-.3))): rod((*a,.27),(*b,.27),.045,w)
    lathe(smoothpts([(.01,0),(.12,.32),(.42,.78),(.54,1.15),(.42,1.5),(.18,1.66),(.001,1.7)]),glass('peach','coral',.06),.45,-.2,.3); sph(.45,-.66,1.42,.19,w)
# 카드 색 다섯: 읽을거리, 시장과 생명, 내 돈, 놀이, 사람과 서재. projects.json의 tile.tint와 같아야 유리에 비친 색이 맞는다
BG=dict(brief='#dfeafb',globaldaily='#dfeafb',seokonomy='#dfeafb',guru13f='#dfeafb',aimanual='#dfeafb',radar='#dcf3ec',regime='#dcf3ec',ta='#dcf3ec',fund='#dcf3ec',pb='#dcf3ec',lab='#dcf3ec',bioinfo='#dcf3ec',wealth='#fbeecf',retire='#fbeecf',gugutop='#fde5e3',blockpang='#fde5e3',album='#eae5fb',travel='#eae5fb',dangol='#eae5fb',workroom='#eae5fb',bioinfo_v='#dcf3ec')
ids='brief globaldaily seokonomy guru13f aimanual radar regime ta fund pb lab bioinfo wealth retire gugutop blockpang album travel dangol workroom bioinfo_v'.split()
def render(i,out,size,samp):
    global ROOT
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; ROOT=bpy.data.objects.new('root',None); sc.collection.objects.link(ROOT)
    globals()[i](); ROOT.rotation_euler=(0,0,math.radians(-9 if i=='bioinfo' else 0 if i=='bioinfo_v' else -24)); ROOT.rotation_euler.y=math.radians(-62) if i=='bioinfo_v' else 0
    bpy.context.view_layer.update()
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background'] if 'Background' in nt.nodes else nt.nodes.new('ShaderNodeBackground'); t=nt.nodes.new('ShaderNodeTexCoord'); s=nt.nodes.new('ShaderNodeSeparateXYZ'); r=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(t.outputs['Generated'],s.inputs[0]); nt.links.new(s.outputs['Z'],r.inputs[0]); e=r.color_ramp.elements; e[0].position=.0; e[0].color=(.78,.86,1,1); e[1].position=.75; e[1].color=(1,1,1,1); nt.links.new(r.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=1.0
    b2=nt.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value=lin(BG[i]); lp=nt.nodes.new('ShaderNodeLightPath'); mx=nt.nodes.new('ShaderNodeMath'); mx.operation='MAXIMUM'; nt.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); nt.links.new(lp.outputs['Is Transmission Ray'],mx.inputs[1]); ms=nt.nodes.new('ShaderNodeMixShader'); nt.links.new(mx.outputs[0],ms.inputs[0]); nt.links.new(bg.outputs[0],ms.inputs[1]); nt.links.new(b2.outputs[0],ms.inputs[2]); ot=[n for n in nt.nodes if n.type=='OUTPUT_WORLD'][0]; nt.links.new(ms.outputs[0],ot.inputs[0]); sc.render.resolution_x=sc.render.resolution_y=size
    def area(loc,sz,pw,col=(1,1,1)):
        l=bpy.data.lights.new('a','AREA'); l.size=sz; l.energy=pw; l.color=col; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector((0,0,1.1))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    area((-4,-3,5),2.2,520); area((4,-1,2.5),1.2,160,(1,.93,.85)); area((1,4,4),3,360,(.85,.93,1))
    cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.lens=95; co.location=(0,-11,4.1); 
    dg=bpy.context.evaluated_depsgraph_get(); V=[]
    for o in sc.objects:
        if o.type=='MESH': 
            ev=o.evaluated_get(dg); V+=[ev.matrix_world@Vector(c) for c in ev.bound_box]
    ctr=sum(((min(v[k] for v in V)+max(v[k] for v in V))/2*Vector([j==k for j in range(3)]) for k in range(3)),Vector()); co.rotation_euler=(ctr-co.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update(); from bpy_extras.object_utils import world_to_camera_view as wv
    q=[wv(sc,co,v) for v in V]; ext=max(max(p.x for p in q)-min(p.x for p in q),max(p.y for p in q)-min(p.y for p in q)); cam.lens*=.94/ext; bpy.context.view_layer.update(); q=[wv(sc,co,v) for v in V]; cam.shift_x=(max(p.x for p in q)+min(p.x for p in q))/2-.5; cam.shift_y=(max(p.y for p in q)+min(p.y for p in q))/2-.5
    sc.render.engine='CYCLES'; c=sc.cycles; c.samples=samp; c.use_denoising=True; c.film_transparent_glass=True; c.max_bounces=14; c.transmission_bounces=12; c.sample_clamp_indirect=6; sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'; sc.render.resolution_x=sc.render.resolution_y=size; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.film_transparent=False; sc.render.filepath=out; bpy.ops.render.render(write_still=True); sc.render.film_transparent=True; c.film_transparent_glass=False; c.samples=8; sc.render.filepath=out.replace('.png','_m.png'); bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    a=sys.argv; sz,sm=int(a[2]),int(a[3])
    for i in(ids if a[1]=='all' else a[1].split(',')): t=time.time(); render(i,f'/tmp/glass/{i}.png',sz,sm); print('OK',i,round(time.time()-t,1),flush=True)
