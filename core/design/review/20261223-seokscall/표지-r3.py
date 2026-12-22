import bpy,sys,math
kind,out,W,S=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; c=sc.cycles; c.samples=S; c.use_denoising=True; c.device='CPU'; c.max_bounces=12; c.transmission_bounces=10; c.caustics_refractive=True
sc.render.resolution_x=W; sc.render.resolution_y=W*4//3; sc.render.threads_mode='FIXED'; sc.render.threads=4
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
P='/tmp/f/x_pretendard-1.3.9.tgz/package/dist/public/static/Pretendard-%s.otf'
BL=bpy.data.fonts.load(P%'Black'); EB=bpy.data.fonts.load(P%'ExtraBold')
def lin(h): return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/255/12.92 for i in(1,3,5))+(1,)
def mat(name,col,rough=.3,trans=0,em=0,coat=0,ior=1.45,sss=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=lin(col); I['Roughness'].default_value=rough; I['Transmission Weight'].default_value=trans; I['IOR'].default_value=ior; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.04
    I['Emission Color'].default_value=lin(col); I['Emission Strength'].default_value=em
    if sss: I['Subsurface Weight'].default_value=sss; I['Subsurface Radius'].default_value=(1,1,1); I['Subsurface Scale'].default_value=.3
    return m
def rbox(w,h,d,r,x,y,z,m,seg=24,edge=.1):
    cu=bpy.data.curves.new('r','CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; sp=cu.splines.new('POLY'); pts=[]
    r=min(r,w/2-1e-4,h/2-1e-4)
    for cx,cy,a0 in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
        for i in range(seg+1): a=math.radians(a0+90*i/seg); pts.append((cx+(r-edge)*math.cos(a) if r>edge else cx,cy+(r-edge)*math.sin(a) if r>edge else cy,0,1))
    sp.points.add(len(pts)-1); sp.use_cyclic_u=True
    for p,q in zip(sp.points,pts): p.co=q
    cu.extrude=d/2-edge; cu.bevel_depth=edge; cu.bevel_resolution=10
    o=bpy.data.objects.new('r',cu); sc.collection.objects.link(o); o.location=(x,y,z); o.data.materials.append(m)
    for s in cu.splines: s.use_smooth=True
    return o
def text(t,size,x,y,z,m,f=BL,align='CENTER',ex=.02,bev=.006,sp=.96):
    cu=bpy.data.curves.new('t','FONT'); cu.body=t; cu.font=f; cu.size=size; cu.align_x=align; cu.align_y='CENTER'; cu.extrude=ex; cu.bevel_depth=bev; cu.bevel_resolution=3; cu.space_character=sp
    o=bpy.data.objects.new('t',cu); sc.collection.objects.link(o); o.location=(x,y,z); o.data.materials.append(m); return o
def area(x,y,z,sx,sy,e,col='#ffffff',tgt=(0,0,0)):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=e; l.color=lin(col)[:3]; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=(x,y,z)
    from mathutils import Vector
    o.rotation_euler=(Vector(tgt)-Vector((x,y,z))).to_track_quat('-Z','Y').to_euler(); return o
def back(col,rough=.6): return rbox(30,30,.2,.1,0,0,-.1,mat('bg',col,rough),edge=.02)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=lin('#ffffff'); w.node_tree.nodes['Background'].inputs[1].default_value=.8
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.lens=85
def look(p,t=(0,0,0)):
    from mathutils import Vector
    co.location=p; co.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
G,Y,R='#17c06d','#ffc21a','#ff4b3e'
# 화면 폭 6 x 8
from mathutils import Vector
cam.sensor_fit='VERTICAL'; cam.sensor_height=36
C=(('BUY','#00b45a'),('HOLD','#ffae00'),('SELL','#ee1c1c'))
def world(v,c='#ffffff'): n=w.node_tree.nodes['Background']; n.inputs[1].default_value=v; n.inputs[0].default_value=lin(c)
def fit(o,W,H=None):
    bpy.context.view_layer.update(); d=o.dimensions; k=W/d.x; o.scale=(k,(H/d.y if H else k),1); bpy.context.view_layer.update()
    b=[o.matrix_world@Vector(v) for v in o.bound_box]; return min(p.x for p in b),max(p.x for p in b),min(p.y for p in b),max(p.y for p in b)
if kind=='type':          # 두툼한 유리 글자 셋이 표지를 꽉 채움
    look((0,-6.5,17.6),(0,.12,0)); cam.lens=77; back('#f7f6f2',.35); y=2.1
    for i,(t,c) in enumerate(C):
        m=mat(t,c,.06,.45,.12,.6 and 1,1.45); H=(2.05,1.75,1.75)[i]
        o=text(t,2,0,0,.42,m,ex=.32,bev=.07,sp=1.04); b=fit(o,5.0,H); o.location.x-=(b[0]+b[1])/2; o.location.y+=y-(b[3]); y-=H+.26
    world(.75); area(-4,8,8,8,1.4,520); area(7,1,6,1.2,7,200); area(0,-9,5,7,1,120)
if kind=='keys':          # 손으로 누르는 세 색 단추
    look((0,-11.2,15.6),(0,.15,.2)); cam.lens=88; back('#f4f3ef',.45)
    rbox(5.0,6.15,.5,.55,0,-.75,.1,mat('base','#e9e8e4',.35,coat=.4),edge=.12)
    for i,(t,c) in enumerate(C):
        y=1.2-i*1.92; m=mat(t,c,.16,.12,.08,.8)
        rbox(4.45,1.66,1.15,.36,0,y,.85,m,edge=.2)
        o=text(t,1.25,0,y,1.44,mat('w'+t,'#ffffff' if i!=1 else '#1a1000',.9,em=.35 if i!=1 else 0),ex=.012,bev=.003,sp=1.03)
    world(.6); area(-5,7,9,6,2,520); area(7,-1,7,1.5,6,220)
if kind=='lamp':          # 진짜 신호등
    look((0,-6.2,18.6),(0,.62,.3)); cam.lens=79; back('#dfe9f2',.7)
    hm=mat('h','#15181c',.42,coat=.25); rbox(2.9,6.75,.9,.6,0,-.72,.7,hm,edge=.14)
    for i,(t,c) in enumerate(C):
        y=1.42-i*2.14
        bpy.ops.mesh.primitive_torus_add(major_radius=.98,minor_radius=.07,location=(0,y,1.17),major_segments=96); bpy.context.object.data.materials.append(hm)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=48,radius=1,location=(0,y,1.12)); s=bpy.context.object; s.scale=(.95,.95,.26); bpy.ops.object.shade_smooth()
        m=mat(t,c,.08,0,.6 if i==0 else .35,1); n=m.node_tree; B=n.nodes['Principled BSDF']
        v=n.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=11; v.inputs['Randomness'].default_value=0; bu=n.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.28; tc=n.nodes.new('ShaderNodeTexCoord'); n.links.new(tc.outputs['Object'],v.inputs['Vector']); n.links.new(v.outputs['Distance'],bu.inputs['Height']); n.links.new(bu.outputs[0],B.inputs['Normal'])
        s.data.materials.append(m)
        o=text(t,.8 if i==0 else .68,0,y,1.42,mat('k'+t,'#0c0e10',.6) if i==1 else mat('k'+t,'#ffffff',.5,em=.6),ex=.01,bev=.002)
        # 챙: 위쪽 반만 덮는 얇은 통
        import bmesh; me=bpy.data.meshes.new('v'); bm=bmesh.new(); N=48; R=1.06; rows=[]
        for q in range(N+1):
            a=math.radians(-8+196*q/N); L=.75*max(.12,math.sin(max(0,math.radians(180*q/N))))**.6; rows.append((bm.verts.new((R*math.cos(a),y+R*math.sin(a),1.1)),bm.verts.new((R*1.02*math.cos(a),y+R*1.02*math.sin(a),1.1+L))))
        for p,q in zip(rows,rows[1:]): bm.faces.new((p[0],q[0],q[1],p[1]))
        bm.to_mesh(me); ob=bpy.data.objects.new('v',me); sc.collection.objects.link(ob); ob.data.materials.append(hm); so=ob.modifiers.new('s','SOLIDIFY'); so.thickness=.06
    world(.55,'#eaf3ff'); area(-5,6,10,6,3,520); area(6,-4,8,2,6,220)
[setattr(m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'],'default_value',0) for m in bpy.data.materials if m.name[0] in 'wk' and m.use_nodes]
sc.render.filepath=out; bpy.ops.render.render(write_still=True)
