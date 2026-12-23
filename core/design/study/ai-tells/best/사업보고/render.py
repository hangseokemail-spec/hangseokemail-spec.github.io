"""배경 네 장을 뜬다. python3 render.py [미리보기 배율] [장…]  1단위 = 슬라이드의 1인치.
상판 앞 모서리가 슬라이드 y4.40에 온다. 모형: Poly Haven croissant (CC0)"""
import bpy,math,sys,os
from mathutils import Vector,Matrix
H=os.path.dirname(os.path.abspath(__file__));BL=os.path.join(H,'../../bl')
q=float(sys.argv[1]) if len(sys.argv)>1 else 1
want=[int(a) for a in sys.argv[2:]] or [1,2,3,4]
def lin(h):
    f=lambda c:c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    return tuple(f(int(h[i:i+2],16)/255) for i in(0,2,4))+(1,)
def mat(n,h,r):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=lin(h);b.inputs['Roughness'].default_value=r;b.inputs['Specular IOR Level'].default_value=.12;return m
def box(n,x0,x1,y0,y1,z0,z1,m,bev=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2));o=bpy.context.object
    o.name=n;o.scale=(x1-x0,y1-y0,z1-z0);bpy.ops.object.transform_apply(scale=True);o.data.materials.append(m)
    if bev:
        k=o.modifiers.new('b','BEVEL');k.width=bev;k.segments=4
    return o
# 장마다: 크루아상 (가운데 x, 깊이, 폭, 돌림) 목록 / 창 그림자 옆 밀기
SC={2:([],5.2),3:([],3.4),4:([],2.5)}
def tray():
    """표지: 위에서 본 구이판. 빵 하나 = 1억 원, 열 개씩 다섯 줄. 48개와 조각 0.2개. 기름종이 끝이 y4.40"""
    import bmesh,random
    random.seed(7);bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    Y=lambda y:-y                                  # 슬라이드 y → 세계 y
    pap=mat('paper','F6DDB4',.8);nav=mat('navy','161E48',.6);inn=mat('crumb','E9BE78',.9);grease=mat('grease','EBC690',.4);crust=mat('crust','B86A24',.6)
    def bump(m,sc,st,dist):
        t=m.node_tree;n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=5
        g=t.nodes.new('ShaderNodeBump');g.inputs['Strength'].default_value=st;g.inputs['Distance'].default_value=dist
        c=t.nodes.new('ShaderNodeTexCoord');t.links.new(c.outputs['Object'],n.inputs['Vector'])
        t.links.new(n.outputs[0],g.inputs['Height']);t.links.new(g.outputs[0],t.nodes['Principled BSDF'].inputs['Normal'])
    bump(pap,1.3,.35,.12)
    box('tray',-6,20,-14,6,-.3,-.05,nav);box('paper',-6,20,Y(4.40),6,-.05,0,pap)
    bpy.ops.import_scene.gltf(filepath=f'{BL}/croissant/croissant.gltf')
    src=[o for o in bpy.data.objects if o.type=='MESH' and o.name not in('tray','paper')][0]
    me=src.data;me.transform(src.matrix_world);bpy.data.objects.remove(src)
    xs=[v.co.x for v in me.vertices];ys=[v.co.y for v in me.vertices];zs=[v.co.z for v in me.vertices]
    k=1.19/(max(xs)-min(xs));from_=Vector(((max(xs)+min(xs))/2,(max(ys)+min(ys))/2,min(zs)))
    me.transform(Matrix.Diagonal((k,k*1.2,k*1.15,1))@Matrix.Translation(-from_))
    for f in me.polygons:f.use_smooth=True
    for m in me.materials:                         # 버터 윤기
        t=m.node_tree;b=t.nodes['Principled BSDF']
        for l in list(b.inputs['Roughness'].links):t.links.remove(l)
        b.inputs['Roughness'].default_value=.42;b.inputs['Coat Weight'].default_value=.35;b.inputs['Coat Roughness'].default_value=.22
        l=b.inputs['Base Color'].links[0];h=t.nodes.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=1.08;h.inputs['Value'].default_value=1.45
        src_=l.from_socket;t.links.new(src_,h.inputs['Color']);t.links.new(h.outputs[0],b.inputs['Base Color'])
    CW,RH=1.235,.835;X0,Y0=6.6667-4.5*CW,.50
    def put(d,c,r,rz):
        o=bpy.data.objects.new('c',d);o.location=(X0+c*CW+random.uniform(-.02,.02),Y(Y0+r*RH)+random.uniform(-.015,.015),0)
        o.rotation_euler=(0,0,math.radians(rz));s.collection.objects.link(o);return o
    for i in range(48):put(me,i%10,i//10,random.uniform(-7,7)+(180 if random.random()<.5 else 0))
    # 0.2개: 끝에서 자른 조각, 자른 면은 속살
    pc=me.copy();pc.materials.append(inn);bm=bmesh.new();bm.from_mesh(pc)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
    r=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(-.24,0,0),plane_no=(1,.25,0),clear_outer=True)
    ed=[e for e in r['geom_cut'] if isinstance(e,bmesh.types.BMEdge)]
    for f in bmesh.ops.triangle_fill(bm,edges=ed,use_beauty=True)['geom']:
        if isinstance(f,bmesh.types.BMFace):f.material_index=len(pc.materials)-1;f.smooth=False
    bm.to_mesh(pc);bm.free();put(pc,8,4,4)
    # 빈자리: 버터 자국과 부스러기
    def stain(cx,cy,w,h):
        n=60;v=[(cx+w*math.cos(2*math.pi*i/n)*(1+.05*math.sin(3*i*.7)),cy+h*math.sin(2*math.pi*i/n)*(1+.07*math.cos(i*.5)),.002) for i in range(n)]
        m=bpy.data.meshes.new('st');m.from_pydata(v,[],[list(range(n))]);m.materials.append(grease);s.collection.objects.link(bpy.data.objects.new('st',m))
    ex,ey=X0+9*CW,Y(Y0+4*RH);stain(ex,ey,.52,.23);stain(ex-CW+.1,ey,.44,.22)
    for i in range(90):
        cx=ex-(CW if i%2 else 0)+(.15 if i%2 else 0);bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=random.choice((.006,.008,.012,.02)),location=(cx+random.gauss(0,.27),ey+random.gauss(0,.13),.008))
        o=bpy.context.object;o.scale=(1,random.uniform(.5,1),.5);o.rotation_euler=(0,0,random.random()*6);o.data.materials.append(crust)
    def L(kind,loc,to,en,co,sz):
        l=bpy.data.lights.new('l',kind);l.energy=en;l.color=co
        if kind=='SUN':l.angle=math.radians(sz)
        else:l.size=sz
        o=bpy.data.objects.new('l',l);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(o)
    L('SUN',(-8,5,5.2),(0,0,0),4.6,(1,.80,.56),1.2)
    L('AREA',(6,8,6),(6.7,-2,0),260,(1,.9,.78),5)
    w=bpy.data.worlds.new('w');s.world=w;b=w.node_tree.nodes['Background'];b.inputs[0].default_value=(.86,.88,1,1);b.inputs[1].default_value=.42
    c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);s.collection.objects.link(co);s.camera=co
    c.type='ORTHO';c.ortho_scale=13.333;co.location=(6.6667,-3.75,20)
    s.render.engine='CYCLES';s.cycles.samples=40;s.cycles.use_denoising=True;s.view_settings.view_transform='Standard'
    s.render.resolution_x=int(2400*q);s.render.resolution_y=int(1350*q)
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
    s.render.filepath=os.path.join(H,'bg-1.jpg');bpy.ops.render.render(write_still=True)
def table():
    """3장: 위에서 본 식탁. 구독자 1,000명당 떠나는 사람 58명 = 접시 58. 한 식탁보 위 벌집 배열, 빈 접시 46과 크루아상 접시 12. 왼쪽 아래 빈터 열여섯 칸이 글 자리"""
    import random
    random.seed(11);bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    def gl(n,h,ro,coat):
        m=mat(n,h,ro);b=m.node_tree.nodes['Principled BSDF'];b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.12;b.inputs['Specular IOR Level'].default_value=.4;return m
    cloth=mat('cloth','F6DDB4',.9);nav=mat('navy','161E48',.7);dark=gl('dark','1C2656',.3,.5);cream=gl('cream','FFEFD6',.3,.4);crust=mat('crust','D08A3C',.6)
    t=cloth.node_tree;n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1.1;g=t.nodes.new('ShaderNodeBump');g.inputs['Strength'].default_value=.3;g.inputs['Distance'].default_value=.12
    c=t.nodes.new('ShaderNodeTexCoord');t.links.new(c.outputs['Object'],n.inputs['Vector']);t.links.new(n.outputs[0],g.inputs['Height']);t.links.new(g.outputs[0],t.nodes['Principled BSDF'].inputs['Normal'])
    box('tab',-6,20,-14,6,-.3,-.04,nav);box('cloth',-6,20,-14,6,-.04,0,cloth)
    # 접시: 옆모습을 돌려 만든다 (반지름 .5)
    pr=[(0,.035),(.27,.035),(.305,.042),(.335,.075),(.40,.098),(.47,.112),(.492,.116),(.5,.108),(.495,.098),(.40,.07),(.33,.03),(.30,0),(0,0)]
    N=96;v=[];f=[]
    for i in range(N):
        a=2*math.pi*i/N;v+=[(x*math.cos(a),x*math.sin(a),z) for x,z in pr]
    K=len(pr)
    for i in range(N):
        for j in range(K-1):a=i*K+j;b=((i+1)%N)*K+j;f.append((a,b,b+1,a+1))
    pm=[]
    for m in(dark,cream):
        me=bpy.data.meshes.new('plate');me.from_pydata(v,[],f);me.materials.append(m)
        for q_ in me.polygons:q_.use_smooth=True
        pm.append(me)
    bpy.ops.import_scene.gltf(filepath=f'{BL}/croissant/croissant.gltf')
    src=[o for o in bpy.data.objects if o.type=='MESH' and o.name not in('tab','cloth')][0];cr=src.data;cr.transform(src.matrix_world);bpy.data.objects.remove(src)
    B=[[w.co[i] for w in cr.vertices] for i in range(3)];k=1.08/(max(B[0])-min(B[0]))
    cr.transform(Matrix.Diagonal((k,k*1.2,k*1.15,1))@Matrix.Translation((-(max(B[0])+min(B[0]))/2,-(max(B[1])+min(B[1]))/2,-min(B[2]))))
    for q_ in cr.polygons:q_.use_smooth=True
    for m in cr.materials:
        t=m.node_tree;b=t.nodes['Principled BSDF']
        for l in list(b.inputs['Roughness'].links):t.links.remove(l)
        b.inputs['Roughness'].default_value=.42;b.inputs['Coat Weight'].default_value=.35;b.inputs['Coat Roughness'].default_value=.22
        l=b.inputs['Base Color'].links[0];h=t.nodes.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=1.08;h.inputs['Value'].default_value=1.55
        a=l.from_socket;t.links.new(a,h.inputs['Color']);t.links.new(h.outputs[0],b.inputs['Base Color'])
    cm=[]
    for sz in(.006,.010,.016,.024):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=sz,location=(0,0,-5));o=bpy.context.object;o.data.materials.append(crust);cm.append(o.data)
    def put(d,x,y,z,rz=0,sc=(1,1,1)):
        o=bpy.data.objects.new('o',d);o.location=(x,-y,z);o.rotation_euler=(0,0,rz);o.scale=sc;s.collection.objects.link(o)
    P,D=1.24,1.20;cnt=[0,0]
    for r_ in range(7):
        for i in range(11-r_%2):
            if i<{3:5,4:5,5:3,6:3}.get(r_,0):continue          # 글 자리
            x=6.6667+(i-5)*P+(P/2 if r_%2 else 0);y=3.75+(r_-3)*1.075
            full=(r_==4 and i in(5,6,7)) or (r_==5 and i in(3,4,5,6)) or (r_==6 and i in(3,4,5,6,7))
            put(pm[full],x,y,0,random.random()*6,(D,D,1.1));cnt[full]+=1
            if full:put(cr,x,y,.045,math.radians(random.uniform(-26,26)+random.choice((0,180))+12));continue
            ax,ay=random.gauss(0,.09),random.gauss(0,.09)
            for _ in range(random.randint(8,22)):
                a=random.random()*6.28;d=abs(random.gauss(0,.15));dx=ax+d*math.cos(a);dy=ay+d*math.sin(a)
                if math.hypot(dx,dy)<.34:put(random.choice(cm),x+dx,y+dy,.045,a,(1,random.uniform(.5,1),.6))
    assert cnt==[46,12];cnt=sum(cnt)
    assert cnt==58
    def L(kind,loc,to,en,co,sz):
        l=bpy.data.lights.new('l',kind);l.energy=en;l.color=co
        if kind=='SUN':l.angle=math.radians(sz)
        else:l.size=sz
        o=bpy.data.objects.new('l',l);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(o)
    L('SUN',(-8,5,4.6),(0,0,0),4.8,(1,.80,.56),1.2);L('AREA',(6,8,6),(6.7,-2,0),260,(1,.9,.78),5)
    w=bpy.data.worlds.new('w');s.world=w;b=w.node_tree.nodes['Background'];b.inputs[0].default_value=(.86,.88,1,1);b.inputs[1].default_value=.42
    c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);s.collection.objects.link(co);s.camera=co
    c.type='ORTHO';c.ortho_scale=13.333;co.location=(6.6667,-3.75,20)
    s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True;s.view_settings.view_transform='Standard'
    s.render.resolution_x=int(2400*q);s.render.resolution_y=int(1350*q)
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
    s.render.filepath=os.path.join(H,'bg-3.jpg');bpy.ops.render.render(write_still=True)
def rise():
    """4장: 두꺼운 종이로 세운 숫자 2,000. 앞면은 금색, 옆면은 살구색. 밑동은 남색에, 앞면은 경계 y4.40을 넘어 크림색에.
    위에서 곧게 내려다보고 덩어리를 아래 왼쪽으로 기울여 옆면이 보인다"""
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    def grain(m,sc,st,dist):
        t=m.node_tree;n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=6;g=t.nodes.new('ShaderNodeBump');g.inputs['Strength'].default_value=st;g.inputs['Distance'].default_value=dist
        c=t.nodes.new('ShaderNodeTexCoord');t.links.new(c.outputs['Object'],n.inputs['Vector']);t.links.new(n.outputs[0],g.inputs['Height']);t.links.new(g.outputs[0],t.nodes['Principled BSDF'].inputs['Normal']);return m
    pap=grain(mat('paper','F6DDB4',.85),1.2,.3,.12);nav=mat('navy','161E48',.8)
    gold=grain(mat('gold','F7AE35',.8),20,.25,.02);left=grain(mat('left','FF7350',.8),20,.2,.02);low=grain(mat('low','C2413A',.8),20,.2,.02)
    box('tab',-6,20,-14,6,-.3,-.03,nav);box('cloth',-6,20,-4.40,6,-.03,0,pap)
    H_,V,T,CH,HT=3.70,.88,.84,.42,1.7;SX,SY=.62,1.02      # 글자 높이, 세로획, 가로획, 모따기, 두께 / 밑동이 밀린 거리
    a,b=(H_-T)/2,(H_+T)/2;W=2.78;GAP=.24;CM=.62
    two=[[(0,0),(W-CH,0),(W,CH),(W,b-CH),(W-CH,b),(V,b),(V,H_-T),(W,H_-T),(W,H_),(0,H_),(0,a+CH),(CH,a),(W-V,a),(W-V,T),(0,T)]]
    c2=.2;zero=[[(CH,0),(W-CH,0),(W,CH),(W,H_-CH),(W-CH,H_),(CH,H_),(0,H_-CH),(0,CH)],[(V+c2,T),(V,T+c2),(V,H_-T-c2),(V+c2,H_-T),(W-V-c2,H_-T),(W-V,H_-T-c2),(W-V,T+c2),(W-V-c2,T)]]
    comma=[[(0,H_-T),(CM,H_-T),(CM,H_+.12),(CM-.36,H_+.50),(0,H_+.50)]]
    x=6.6667+SX/2-(4*W+4*GAP+CM)/2;Y0=1.22
    for q_,w in((two,W),(comma,CM),(zero,W),(zero,W),(zero,W)):
        c=bpy.data.curves.new('g','CURVE');c.dimensions='2D';c.fill_mode='BOTH';c.extrude=HT/2
        for pts in q_:
            sp=c.splines.new('POLY');sp.points.add(len(pts)-1);sp.use_cyclic_u=True
            for p_,(px,py) in zip(sp.points,pts):p_.co=(px,-py,0,1)
        o=bpy.data.objects.new('g',c);s.collection.objects.link(o);bpy.context.view_layer.update()
        me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(o)
        me.materials.clear()
        for m in(gold,left,low):me.materials.append(m)
        for f in me.polygons:
            n=f.normal;f.use_smooth=False;f.material_index=0 if abs(n.z)>.5 else (1 if abs(n.x)>abs(n.y) else 2)
        for v_ in me.vertices:
            z=v_.co.z+HT/2;v_.co=(v_.co.x+(z-HT)/HT*SX,v_.co.y+(z-HT)/HT*SY,z)
        o=bpy.data.objects.new('g',me);o.location=(x,-Y0,0);s.collection.objects.link(o)
        x+=w+GAP
    def L(kind,loc,to,en,co,sz):
        l=bpy.data.lights.new('l',kind);l.energy=en;l.color=co
        if kind=='SUN':l.angle=math.radians(sz)
        else:l.size=sz
        o=bpy.data.objects.new('l',l);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(o)
    L('SUN',(-8,-2.2,6.2),(0,0,0),3.6,(1,.84,.62),1.2);L('AREA',(6,8,8),(6.7,-2,0),240,(1,.9,.78),5)
    w=bpy.data.worlds.new('w');s.world=w;b=w.node_tree.nodes['Background'];b.inputs[0].default_value=(.90,.90,1,1);b.inputs[1].default_value=.45
    c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);s.collection.objects.link(co);s.camera=co
    c.type='ORTHO';c.ortho_scale=13.333;co.location=(6.6667,-3.75,20)
    s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True;s.view_settings.view_transform='Standard'
    s.render.resolution_x=int(2400*q);s.render.resolution_y=int(1350*q)
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
    s.render.filepath=os.path.join(H,'bg-4.jpg');bpy.ops.render.render(write_still=True)
LINE={2:1.90}                               # 2장만 수평선을 끌어올린다
for p in want:
    if p==1:tray();continue
    if p==3:table();continue
    if p==4:rise();continue
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    wall=mat('wall','FBEBD0',.95);navy=mat('navy','161E48',.9);gob=mat('g','000000',1)
    box('wall',-30,45,5,5.2,-10,30,wall);box('table',-30,45,0,5,-10,0,navy,.02)
    cs,dx=SC[p]
    for cx,cy,w,rz in cs:
        old=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=f'{BL}/croissant/croissant.gltf')
        new=[o for o in bpy.data.objects if o not in old];e=bpy.data.objects.new('e',None);s.collection.objects.link(e)
        for o in new:
            if not o.parent:o.parent=e
        e.rotation_euler=(0,0,math.radians(rz));bpy.context.view_layer.update()
        def bb():
            v=[o.matrix_world@x.co for o in new if o.type=='MESH' for x in o.data.vertices]
            return [(min(a[i] for a in v),max(a[i] for a in v)) for i in range(3)]
        b=bb();k=w/(b[0][1]-b[0][0]);e.scale=(k,)*3;bpy.context.view_layer.update();b=bb()
        e.location=(cx-(b[0][0]+b[0][1])/2,cy-(b[1][0]+b[1][1])/2,-b[2][0]-.02);print(p,b)
    # 창틀: 해와 벽 사이
    d=Vector((.80,.62,-.42)).normalized()          # 해가 가는 쪽
    sun=bpy.data.lights.new('sun','SUN');sun.energy=2.3;sun.angle=math.radians(1.6);sun.color=(1,.82,.60)
    so=bpy.data.objects.new('sun',sun);so.rotation_euler=d.to_track_quat('-Z','Y').to_euler();s.collection.objects.link(so)
    t=26;ox=6.67-d.x*t+dx;oy=5-d.y*t;oz=2.2-d.z*t
    piv=bpy.data.objects.new('piv',None);s.collection.objects.link(piv);piv.location=(ox,oy,oz);piv.rotation_euler=(0,math.radians(16),0)
    def bar(a,b,c,e):
        g=box('gb',ox+a,ox+b,oy,oy+.05,oz+c,oz+e,gob);g.visible_camera=g.visible_diffuse=g.visible_glossy=False;g.parent=piv;g.matrix_parent_inverse=Matrix.Translation((-ox,-oy,-oz))
    bar(-60,-7.5,-40,40);bar(7.5,60,-40,40);bar(-8,8,3.6,40);bar(-8,8,-40,-6)
    bar(-2.6,-2.4,-7,4);bar(2.4,2.6,-7,4);bar(-8,8,-.1,.1)
    def area(loc,to,sz,en,co):
        l=bpy.data.lights.new('a','AREA');l.size=sz;l.energy=en;l.color=co;o=bpy.data.objects.new('a',l);o.location=loc
        o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(o)
    area((-6,-12,9),(4,2,0),8,1500,(1,.86,.68))
    w=bpy.data.worlds.new('w');s.world=w;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(1,.93,.84,1);bg.inputs[1].default_value=.80
    c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);s.collection.objects.link(co);s.camera=co
    D=34;ch=.28;c.sensor_width=36;c.lens=36*D/13.333;co.location=(6.6667,-D,ch);co.rotation_euler=(math.pi/2,0,0)
    c.shift_y=(LINE.get(p,4.40)-3.75-ch)/13.333; c.clip_end=200   # 상판 앞 모서리 z0 → y4.40
    s.render.engine='CYCLES';s.cycles.samples=48 if SC[p][0] else 16;s.cycles.use_denoising=True
    s.view_settings.view_transform='Standard'
    s.render.resolution_x=int(2400*q);s.render.resolution_y=int(1350*q)
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=93
    s.render.filepath=os.path.join(H,f'bg-{p}.jpg');bpy.ops.render.render(write_still=True)
