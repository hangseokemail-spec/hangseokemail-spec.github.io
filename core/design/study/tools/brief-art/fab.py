# 노란 조명의 반도체 공장 통로. 정비 문이 열린 장비 하나. 실행: python fab.py <나갈 jpg> [가로] [세로] [표본 수]
import bpy,os,sys,math,random,time
T0=time.time()
from mathutils import Vector
out=sys.argv[1];W=int(sys.argv[2]) if len(sys.argv)>2 else 846;H=int(sys.argv[3]) if len(sys.argv)>3 else 470;S=int(sys.argv[4]) if len(sys.argv)>4 else 32
random.seed(6088)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def mat(n,c,r=.4,m=0,e=0,alpha=1):
    x=bpy.data.materials.new(n);x.use_nodes=True;b=x.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=m
    if e:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=e
    return x
WHITE=mat('w',(.78,.77,.73),.35);GREY=mat('g',(.32,.33,.34),.45);DARK=mat('d',(.035,.04,.045),.3);STEEL=mat('s',(.62,.63,.64),.22,1)
FLOOR=mat('f',(.55,.54,.5),.16);HOLE=mat('h',(.05,.05,.05),.8);AMB=mat('a',(1,.5,.045),.5,0,7);COOL=mat('c',(.72,.88,1),.5,0,16)
GREEN=mat('gr',(.1,1,.35),.4,0,7);RED=mat('r',(1,.05,.03),.4,0,14);SCR=mat('sc',(.9,.5,.12),.3,0,.55);COPPER=mat('cu',(.8,.36,.16),.25,1)
BLUE=mat('b',(.05,.16,.42),.4);YEL=mat('y',(.9,.62,.04),.4);RSEAL=mat('rs',(.75,.03,.03),.5)
CV=[(x,y,z) for x in(-.5,.5) for y in(-.5,.5) for z in(-.5,.5)];CF=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
def put(vs,fs,loc,rot,m,smooth=False):
    me=bpy.data.meshes.new('m');me.from_pydata(vs,[],fs);me.materials.append(m)
    if smooth:
        for p in me.polygons:p.use_smooth=len(p.vertices)<5
    o=bpy.data.objects.new('o',me);o.location=loc
    if rot:o.rotation_euler=rot
    sc.collection.objects.link(o);return o
def box(c,s,m,bev=0,rot=None):
    o=put([(x*s[0],y*s[1],z*s[2]) for x,y,z in CV],CF,c,rot,m)
    if bev:
        b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=2
    return o
def tube(pts,r,m):
    cu=bpy.data.curves.new('t','CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=4
    sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,q in zip(sp.points,pts):p.co=(*q,1)
    o=bpy.data.objects.new('t',cu);sc.collection.objects.link(o);cu.materials.append(m);return o
def cyl(c,r,h,m,rot=(0,0,0),n=40):
    v=[(r*math.cos(2*math.pi*k/n),r*math.sin(2*math.pi*k/n),z) for z in(-h/2,h/2) for k in range(n)]
    fs=[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)]+[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    return put(v,fs,c,rot,m,True)
L=34
# 바닥: 구멍 뚫린 판 (무늬는 재질로)
fl=box((0,L/2,-.05),(9,L+8,.1),FLOOR);nt=FLOOR.node_tree;n=nt.nodes;tc=n.new('ShaderNodeTexCoord');br=n.new('ShaderNodeTexBrick')
br.offset=0;br.inputs['Scale'].default_value=1;br.inputs['Brick Width'].default_value=.6;br.inputs['Row Height'].default_value=.6;br.inputs['Mortar Size'].default_value=.007
br.inputs['Color1'].default_value=(.58,.57,.53,1);br.inputs['Color2'].default_value=(.52,.51,.48,1);br.inputs['Mortar'].default_value=(.06,.06,.06,1)
nt.links.new(tc.outputs['Object'],br.inputs['Vector']);nt.links.new(br.outputs['Color'],n['Principled BSDF'].inputs['Base Color'])
# 천장과 조명 띠
box((0,L/2,4.25),(9,L+8,.1),WHITE)
for i in range(15):
    y=1+i*2.4
    for x in(-1.15,1.15):box((x,y,4.17),(.42,1.9,.05),AMB)
    box((0,y+1.2,4.15),(9,.06,.12),GREY)
# 천장 레일과 매달린 운반차
for x in(-.42,.42):box((x,L/2,3.62),(.07,L+6,.13),STEEL,.01)
for i in range(17):
    for x in(-.42,.42):box((x,i*2.1,3.9),(.03,.03,.5),STEEL)
for y in(6.2,13.5,21,29):
    box((0,y,3.42),(1.0,.62,.26),WHITE,.04);box((0,y,3.24),(.5,.5,.1),GREY,.02);box((0,y,2.98),(.46,.44,.4),DARK,.05)
    for k in range(6):box((0,y-.225,2.84+k*.05),(.36,.01,.012),AMB)
    box((.38,y-.32,3.42),(.06,.02,.05),GREEN)
def panel(x,y,z,w,h,side,m=WHITE):  # 통로 쪽 얼굴에 붙는 판
    return box((x,y,z),(.03,w,h),m,.012)
def machine(side,y0,d,h,i,opened=False):
    fx=side*2.05;depth=2.2;cx=fx+side*depth/2
    if not opened: box((cx,y0+d/2,h/2+.08),(depth,d-.06,h),WHITE,.03)
    else:
        # 속이 빈 틀
        for yy in(y0+.06,y0+d-.06):box((cx,yy,h/2+.08),(depth,.08,h),WHITE,.02)
        box((cx,y0+d/2,h+.05),(depth,d-.06,.1),WHITE,.02);box((cx,y0+d/2,.13),(depth,d-.06,.1),GREY,.02);box((fx+side*1.55,y0+d/2,h/2),(.05,d,h),GREY)
    box((cx,y0+d/2,.05),(depth-.1,d-.12,.1),DARK)
    f=fx-side*.012
    if opened:return
    kind=i%3;n=3 if d>2.4 else 2;pw=(d-.2)/n
    for k in range(n):
        yc=y0+.1+pw*(k+.5)
        panel(f,yc,.62,pw-.05,.92,side,WHITE if kind else GREY)
        if kind==1 and k==1:   # 웨이퍼 통을 놓는 자리
            box((f-side*.2,yc,.98),(.42,pw-.1,.07),STEEL,.015);box((f-side*.2,yc,1.21),(.36,.4,.36),DARK,.05);box((f-side*.02,yc,1.55),(.04,pw-.08,1.0),GREY,.02)
        else:panel(f,yc,1.6,pw-.05,.94,side)
        panel(f,yc,2.0+(h-2.0)/2+.09,pw-.05,h-2.08,side,WHITE if k%2 else GREY)
        box((f-side*.03,yc+pw*.36,.75),(.025,.03,.2),STEEL,.008);box((f-side*.03,yc+pw*.36,1.5),(.025,.03,.2),STEEL,.008)
        for q in range(5):box((f-side*.018,yc,.24+q*.035),(.01,pw*.6,.012),DARK)
    # 창과 화면
    yc=y0+.1+pw*.5;box((f-side*.02,yc,1.68),(.02,pw*.62,.5),DARK,.02)
    ys=y0+d-pw*.5-.1;box((f-side*.09,ys,1.62),(.05,.46,.34),DARK,.015,(0,0,side*.18));box((f-side*.12,ys-.004,1.62),(.012,.4,.28),SCR,0,(0,0,side*.18))
    for q in range(6):box((f-side*.13,ys-.03-.02*(q%3),1.72-q*.036),(.004,.3-.05*(q%3),.012),DARK,0,(0,0,side*.18))
    # 신호등 기둥
    cyl((fx+side*.12,y0+.22,h+.2),.022,.28,STEEL);cyl((fx+side*.12,y0+.22,h+.38),.04,.09,GREEN);cyl((fx+side*.12,y0+.22,h+.475),.04,.09,YEL);cyl((fx+side*.12,y0+.22,h+.57),.04,.09,GREY)
    for q in range(3):
        yy=y0+.5+q*.42;tube([(fx+side*.5,yy,h),(fx+side*.5,yy,h+.45+q*.12),(fx+side*.5,yy+.5,h+.45+q*.12),(fx+side*.5,yy+.5,4.2)],.035,STEEL if q%2 else COPPER)
OY=4.6;OD=2.7;OH=2.55
y=-3.0;i=0
while y<L:
    d=random.choice([2.2,2.7,3.1]);h=random.choice([2.3,2.5,2.75]);machine(-1,y,d,h,i);y+=d;i+=1
y=OY-3.0*2;i=1
for k in range(2):machine(1,y,3.0,[2.5,2.75][k],i);y+=3.0;i+=1
machine(1,OY,OD,OH,9,True);y=OY+OD
while y<L:
    d=random.choice([2.2,2.7,3.1]);h=random.choice([2.3,2.5,2.75]);machine(1,y,d,h,i);y+=d;i+=1
# 열린 장비의 속: 진공통, 배관, 전선
fx=2.05;cy=OY+OD/2
box((fx+.75,cy,.62),(1.3,OD-.3,.08),STEEL,.02);box((fx+.75,cy,1.95),(1.3,OD-.3,.05),STEEL,.02)
cyl((fx+.7,cy,1.12),.52,.62,STEEL);cyl((fx+.7,cy,1.46),.6,.07,STEEL);cyl((fx+.7,cy,.82),.6,.07,STEEL)
for k in range(16):
    a=k*math.pi/8;cyl((fx+.7+.555*math.cos(a),cy+.555*math.sin(a),1.51),.022,.05,DARK)
cyl((fx+.18,cy,1.14),.15,.12,STEEL,(0,math.pi/2,0));cyl((fx+.11,cy,1.14),.105,.03,COOL,(0,math.pi/2,0))
cyl((fx+.7,cy,1.7),.2,.4,COPPER)
for k in range(7):cyl((fx+.7,cy,1.54+k*.05),.225,.016,DARK)
for s_ in(-1,1):
    yy=cy+s_*.95
    cyl((fx+.42,yy,1.0),.15,.66,GREY);cyl((fx+.42,yy,1.36),.1,.1,STEEL)
    tube([(fx+.42,yy,1.4),(fx+.42,yy,1.68),(fx+.42,cy+s_*.35,1.68),(fx+.6,cy+s_*.2,1.68)],.032,COPPER)
    for q in range(5):
        a=random.uniform(-.25,.25);tube([(fx+.12+q*.05,yy+a,.66),(fx+.1+q*.05,yy+a*.6,.4),(fx+.2+q*.05,yy-s_*.25,.24),(fx+.3,cy+s_*.2*q/3,.2)],.016,[BLUE,RSEAL,DARK,YEL,BLUE][q])
for q in range(9):tube([(fx+.1,OY+.25+q*.27,2.0),(fx+.1,OY+.25+q*.27,2.14+.03*(q%3)),(fx+.1,OY+OD-.2,2.14+.03*(q%3))],.014,[BLUE,DARK,RSEAL][q%3])
box((fx+.6,cy,2.46),(.5,OD-.5,.03),COOL);box((fx+1.45,cy,1.2),(.02,OD-.5,.03),COOL)
# 활짝 열린 문 두 짝
def door(yh,ang,w):
    dx=-math.cos(ang)*w/2;dy=math.sin(ang)*w/2
    o=box((fx-.02+dx,yh+dy,1.32),(w,.05,2.3),WHITE,.02,(0,0,-ang))
    for z in(.5,2.1):box((fx-.02+dx,yh+dy,z),(w*.8,.075,.05),GREY,.01,(0,0,-ang))
door(OY+OD-.05,math.radians(12),1.25)
door(OY+.05,math.radians(-20),1.0) if False else None
# 빨간 신호등
cyl((fx+.12,OY+.22,OH+.24),.022,.28,STEEL);cyl((fx+.12,OY+.22,OH+.42),.042,.09,GREY);cyl((fx+.12,OY+.22,OH+.515),.042,.09,GREY);cyl((fx+.12,OY+.22,OH+.61),.046,.1,RED)
# 주인 없는 공구 수레와 낮은 발판
tx,ty=1.0,OY+.55
for z in(.22,.55,.86):box((tx,ty,z),(.52,.8,.035),STEEL,.012)
for a in(-1,1):
    for b in(-1,1):box((tx+a*.24,ty+b*.38,.5),(.03,.03,.84),STEEL);cyl((tx+a*.24,ty+b*.38,.05),.05,.03,DARK,(0,math.pi/2,0))
tube([(tx-.24,ty-.4,.86),(tx-.24,ty-.52,.98),(tx+.24,ty-.52,.98),(tx+.24,ty-.4,.86)],.015,STEEL)
box((tx-.05,ty+.15,.95),(.34,.42,.13),RSEAL,.02);box((tx-.05,ty+.15,1.05),(.05,.2,.03),DARK,.01)
for q in range(5):cyl((tx+.12,ty-.32+q*.07,.89),.012,.26-.02*q,STEEL,(0,math.pi/2,.1*q))
box((tx,ty,.62),(.4,.55,.1),BLUE,.02)
box((1.45,cy+.35,.2),(.4,.6,.03),STEEL,.01)
for a in(-1,1):
    for b in(-1,1):box((1.45+a*.17,cy+.35+b*.26,.1),(.025,.025,.2),STEEL)
box((0,L+1.5,2),(9,.1,4.4),WHITE);box((0,L+1.4,1.2),(1.8,.05,2.3),AMB)
# 빛과 카메라
def area(loc,rot,sx,sy,c,p):
    l=bpy.data.lights.new('l','AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.color=c;l.energy=p;o=bpy.data.objects.new('l',l);o.location=loc;o.rotation_euler=rot;sc.collection.objects.link(o);o.visible_camera=False
area((fx+.3,cy,2.38),(0,math.radians(20),0),1.0,2.2,(.72,.87,1),95)
area((-.6,0,3.4),(math.radians(35),0,0),2.5,2,(1,.6,.16),45)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(1,.5,.1,1);w.node_tree.nodes['Background'].inputs[1].default_value=.12
c=bpy.data.cameras.new('c');c.lens=25;c.sensor_width=36;co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co
CAM=os.environ.get('CAM','-1.35,1.1,1.6,1.25,6.4,1.36,24');q=[float(v) for v in CAM.split(',')];c.lens=q[6];co.location=q[:3];t=Vector(q[3:6]);co.rotation_euler=(t-co.location).to_track_quat('-Z','Y').to_euler()
c.dof.use_dof=True;c.dof.focus_distance=(Vector((fx,cy,1.2))-co.location).length;c.dof.aperture_fstop=2.8
r=sc.render;r.engine='CYCLES';r.resolution_x=W;r.resolution_y=H;sc.cycles.samples=S;sc.cycles.use_denoising=True;sc.cycles.max_bounces=7;sc.cycles.sample_clamp_indirect=6;r.threads_mode='FIXED';r.threads=3
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=float(sys.argv[5]) if len(sys.argv)>5 else 0
r.image_settings.file_format='JPEG';r.image_settings.quality=88;r.filepath=out
print('장면',round(time.time()-T0,1),'초, 물체',len(sc.objects),flush=True)
bpy.ops.render.render(write_still=True)
print('끝',round(time.time()-T0,1),'초')
