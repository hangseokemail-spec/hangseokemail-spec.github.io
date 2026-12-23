# 판지와 종이테이프, 물방울, 딱지를 Blender로 직접 만들어 뜬다. 1단위=1인치, 위에서 똑바로 내려다본 판 13.333x7.5
# python3 render.py 1|2|3|4        글 없는 바탕 bg-N.jpg
# python3 render.py over1          1쪽 글(ink1.png) 위에 얹는 뜯긴 자리 over1.png
# 3은 앞에 놓인 물건만 도려낸 over3.png도 함께 만든다
# python3 render.py over           2쪽 글(ink.png) 위에 얹는 물방울과 테이프 over.png
import sys,math,random,os
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
import bpy
W,H=13.333,7.5; HERE=os.path.dirname(os.path.abspath(__file__)); P=lambda n:os.path.join(HERE,n)
TMP=os.environ.get('TMPDIR','/tmp')+'/hk'+sys.argv[1]+'-'; Q=int(os.environ.get('Q','128'))
def paper(name,base,seed,flute=1.0,fib=1.0):
    """잔 섬유와 골 자국이 있는 종이. 색 그림과 높이 그림"""
    w,h=2880,1620; r=random.Random(seed); g=np.random.default_rng(seed)
    def fibers(n,l,wd,b):
        im=Image.new('L',(w,h),128); d=ImageDraw.Draw(im)
        for _ in range(n):
            x,y=r.random()*w,r.random()*h; a=r.gauss(0,.55); L=r.uniform(.3,1)*l; k=r.gauss(0,.02); pts=[(x,y)]
            for i in range(6): x+=math.cos(a)*L/6; y+=math.sin(a)*L/6; a+=k*L/6; pts.append((x,y))
            d.line(pts,fill=int(max(0,min(255,r.gauss(128,58)))),width=wd)
        return np.asarray(im.filter(ImageFilter.GaussianBlur(b)),float)/255-.5
    f=fibers(int(52000*fib),46,1,.6)+.8*fibers(int(9000*fib),95,2,1.0)
    cl=np.asarray(Image.fromarray((g.random((h//60,w//60))*255).astype('uint8')).resize((w,h),3),float)/255-.5
    n=g.normal(0,1,(h,w))
    X=np.linspace(0,W,w)[None,:]; fl=np.sin(X*2*math.pi/.29+.5*np.sin(X*.9))*flute
    c=np.array(base)[None,None,:]*(1+.17*f+.025*cl+.012*n+.008*fl)[:,:,None]
    im=Image.fromarray((np.clip(c,0,1)*255).astype('uint8')); d=ImageDraw.Draw(im)
    for _ in range(int(900*fib)):
        x,y=r.random()*w,r.random()*h; a=r.random()*6.3; L=r.uniform(1,7); q=r.uniform(.55,.8)
        d.line((x,y,x+L*math.cos(a),y+L*math.sin(a)),fill=tuple(int(v*255*q) for v in base),width=1)
    im.save(TMP+name+'c.png')
    z=.5+.30*f+.02*n+.10*fl+.05*cl
    Image.fromarray((np.clip(z,0,1)*65535).astype('uint16')).save(TMP+name+'h.png')
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
def mat(name,rough=.85,bump=.012,ink=None,spec=.25,dark=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; b=t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=spec
    def tex(f,nc):
        n=t.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(f); n.interpolation='Cubic'; n.extension='MIRROR'
        if nc:n.image.colorspace_settings.name='Non-Color'
        return n
    c=tex(TMP+name+'c.png',0); h=tex(TMP+name+'h.png',1); out=c.outputs[0]
    if ink:
        k=tex(ink,1); mx=t.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; t.links.new(k.outputs[0],mx.inputs[0]); t.links.new(out,mx.inputs[6]); mx.inputs[7].default_value=(*(dark or (.0231,.008,.0037)),1); out=mx.outputs[2]
    t.links.new(out,b.inputs['Base Color'])
    u=t.nodes.new('ShaderNodeBump'); u.inputs['Distance'].default_value=bump; t.links.new(h.outputs[0],u.inputs['Height']); t.links.new(u.outputs[0],b.inputs['Normal'])
    return m
def grid(name,x0,x1,y0,y1,nx,ny,fz,m,rot=0,thick=0,fx=None):
    """평면을 잘게 나눠 fz(x,y)만큼 올린다. y는 위가 0인 화면 좌표"""
    cx,cy=(x0+x1)/2,(y0+y1)/2; v=[];f=[]
    for j in range(ny+1):
        for i in range(nx+1):
            x=x0+(x1-x0)*i/nx; y=y0+(y1-y0)*j/ny
            z=fz(x,y); X=fx(x,y) if fx else x
            dx,dy=X-cx,y-cy; c,s=math.cos(rot),math.sin(rot); v.append((cx+dx*c-dy*s-W/2,H/2-(cy+dx*s+dy*c),z))
    for j in range(ny):
        for i in range(nx): a=j*(nx+1)+i; f.append((a,a+nx+1,a+nx+2,a+1))
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); uv=me.uv_layers.new()
    for l in me.loops:
        i=l.vertex_index%(nx+1); j=l.vertex_index//(nx+1)
        uv.data[l.index].uv=((x0+(x1-x0)*i/nx)/W,1-(y0+(y1-y0)*j/ny)/H)
    for p in me.polygons:p.use_smooth=True
    o=bpy.data.objects.new(name,me); S.collection.objects.link(o); me.materials.append(m)
    if thick:
        k=o.modifiers.new('s','SOLIDIFY'); k.thickness=thick; k.offset=1
    return o
def light(loc,size,e,tgt=(0,0,0),col=(1,.965,.92)):
    from mathutils import Vector
    l=bpy.data.lights.new('l','AREA'); l.size=size; l.energy=e; l.color=col; o=bpy.data.objects.new('l',l); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(o); return l
def setup(out,world=.35,jpg=True):
    w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; n=w.node_tree.nodes['Background']; e=w.node_tree.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(P('../../bl/studio_small_09.hdr')); w.node_tree.links.new(e.outputs[0],n.inputs[0]); n.inputs[1].default_value=world
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=W; o=bpy.data.objects.new('c',c); o.location=(0,0,20); S.collection.objects.link(o); S.camera=o
    S.render.engine='CYCLES'; S.cycles.samples=Q; S.cycles.use_denoising=True; S.cycles.use_adaptive_sampling=True; S.cycles.adaptive_threshold=.03; S.cycles.max_bounces=8 if out=='over' else 2; S.cycles.seed=3; S.render.resolution_percentage=int(os.environ.get('R','100')); S.render.threads_mode='FIXED'; S.render.threads=int(os.environ.get('TH','4')); S.render.resolution_x=1920; S.render.resolution_y=1080
    S.view_settings.view_transform='Standard'; S.render.image_settings.file_format='PNG'; S.render.filepath=TMP+out+'.png'; bpy.ops.render.render(write_still=True)
    if jpg: Image.open(TMP+out+'.png').convert('RGB').save(P(out+'.jpg'),quality=92)
def heal(n):  # 1쪽 겉종이 두 장이 맞닿은 실금을 바로 왼쪽 종이결로 메운다
    im=Image.open(n); w,h=im.size; k=w/W; m=Image.new('L',(w,h),0); y0=3.95
    ImageDraw.Draw(m).line(((4.35-.24*y0+.06)*k,y0*k,(4.35-.24*7.6+.06)*k,7.6*k),fill=255,width=round(.075*k)); m=m.filter(ImageFilter.GaussianBlur(.012*k))
    o=im.copy(); o.paste(im,(-round(.14*k),0)); im.paste(o,(0,0),m); im.save(n,quality=92)
KR=(.80,.635,.435); WH=(.955,.935,.89)
def wob(seed,a):
    r=random.Random(seed); k=[(r.uniform(.4,2.2),r.uniform(-2.5,2.5),r.random()*6.3,r.uniform(.3,1)) for _ in range(9)]
    return lambda x,y:a*sum(q*math.sin(u*x+v*y+p) for u,v,p,q in k)/3
what=sys.argv[1]
paper('k',KR,7)
if what in('1','over1'):   # 겉종이가 뜯겨 물결 심이 드러난 판지. over1은 1쪽 글(ink1.png)이 찍힌 채로 떠서 뜯긴 자리만 도려낸다
    nz=lambda seed,fs:(lambda r:(lambda k:lambda t:sum(q*math.sin(f*t+p) for f,q,p in k))([(f*r.uniform(.8,1.25),q,r.random()*6.3) for f,q in fs]))(random.Random(seed))
    big=nz(3,[(1.1,.10),(2.3,.07),(5,.05),(11,.03),(23,.017),(51,.011),(97,.008)]); fr=nz(9,[(3,.05),(9,.045),(21,.03),(47,.02),(90,.014)])
    XF=lambda y:4.35-.24*y                       # 겉종이가 말려 올라가는 줄
    YB=lambda x:3.10-.004*(x-4)+.8*big(x)            # 아래 뜯긴 가장자리
    paper('b',(.84,.68,.48),17,flute=0,fib=1.3); paper('f',(.74,.56,.37),19,flute=0,fib=1.6)
    k=mat('k',ink=P('ink1.png') if what=='over1' else None,spec=0,dark=(0.0244,0.0089,0.0041)); back=mat('b',bump=.006); core=mat('f',bump=.02)
    yb=lambda x:max(YB(x),-1)
    FL=.46; w1=wob(12,.03)
    grid('core',2,W+1,-1,5,1500,40,lambda x,y:-.27+.15*math.sin(2*math.pi*(x+.02*math.sin(y*1.3))/FL)+w1(x,y),core)
    def sheet(name,m,n1,n2,fn,th,flat=False):   # fn(u,v)->x,y,z,(글자 그림 좌표)
        v=[];uv=[];f=[]
        for j in range(n2+1):
            for i in range(n1+1): x,y,z=fn(i/n1,j/n2); v.append((x-W/2,H/2-y,z)); uv.append((x/W,1-y/H))
        for j in range(n2):
            for i in range(n1): a=j*(n1+1)+i; f.append((a,a+n1+1,a+n1+2,a+1))
        me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); q=me.uv_layers.new()
        for l in me.loops:q.data[l.index].uv=uv[l.vertex_index]
        for p in me.polygons:p.use_smooth=not flat
        o=bpy.data.objects.new(name,me); S.collection.objects.link(o); me.materials.append(m); d=o.modifiers.new('s','SOLIDIFY'); d.thickness=th; d.offset=0
    sheet('left',k,60,200,lambda u,v:(-1+(XF(-1+9.5*v)+1.06)*u,-1+9.5*v,.0015),.02,flat=True)
    def right(u,v):
        x=XF(3.15)+(W+1-XF(3.15))*u; t=(1-v)**3; y=yb(x)+(H+1-yb(x))*v**1.6
        return x-(XF(3.15)-XF(y))*(1-u),y,.05*max(0,1-(y-yb(x))/.28)**2*(1+1.2*fr(x*.5+2)*6)
    sheet('right',k,1800,60,right,.02)
    # 겉종이가 얇게 갈라지며 남은 밝은 결
    sheet('fringe',back,1800,5,lambda u,v:((x:=XF(3.15)-.1+(W+1-XF(3.15))*u),yb(x)+.05-(1-v)*(.17+1.3*abs(fr(x))+.02*math.sin(x*140)),-.035-.05*(1-v)),.006)
    # 말려 올라간 겉종이. 뒤쪽 면이 보인다
    def roll(u,v):
        R=.50+.05*math.sin(1.1); L=4.0+1.6*fr(v*7)*u**12; s=u*L; 
        end=3.16+big(XF(3.15)+s)*1.0; y=-1+(end+1)*v; R=.40+.07*y/3
        A=math.radians(205); th=s/R
        if th<A: X=R*math.sin(th); z=R*(1-math.cos(th))
        else: d=s-R*A; X=R*math.sin(A)+d*math.cos(A); z=R*(1-math.cos(A))+d*math.sin(A)*.55+.10*d*d
        return XF(y)+X,y-.05*z,z+.02*math.sin(3*y+s)+.01
    sheet('roll',back,420,240,roll,.02)
    light((-20,9,10),2.0,11600,(1,1,0)); setup('bg-1' if what=='1' else 'over1',world=.16,jpg=what=='1')
    if what=='1': heal(P('bg-1.jpg'))
    if what=='over1':
        im=Image.open(TMP+'over1.png').convert('RGB').resize((1920,1080),3); m=Image.new('L',im.size,0); ImageDraw.Draw(m).rectangle((0,0,1920,round(3.72*144)),fill=255); im.putalpha(m.filter(ImageFilter.GaussianBlur(12)))
        im.crop((0,0,1920,576)).save(P('over1.png'))
if what in('2','over'):  # 옆면: 물방울이 맺힌다
    ink=P('ink.png') if what=='over' else None
    grid('k',-1,W+1,-1,H+1,2,2,lambda x,y:0,mat('k',ink=ink))
    L=light((-18,16,13),3.4,12200,(1,-.5,0))
    if what=='over':
        paper('w',WH,33,flute=0,fib=.6); q=wob(8,.007); cx,cy,ln,wd,an=9.15,3.72,8.3,.62,math.radians(-33)
        r=random.Random(4); jag=[r.uniform(-.07,.07) for _ in range(41)]
        def fx(x,y):
            j=min(39,int((y-(cy-wd/2))/wd*40)); e=jag[j]
            return x+(e if x<cx-ln/2+.02 or x>cx+ln/2-.02 else 0)
        grid('tape',cx-ln/2,cx+ln/2,cy-wd/2,cy+wd/2,400,40,lambda x,y:.02+q(x*2,y*4)+.05*max(0,(abs(x-cx)-ln/2+.3)/.3)**2,mat('w',rough=.6,bump=.004,spec=.4),rot=an,thick=.006,fx=fx)
        m=bpy.data.materials.new('물'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); o=t.nodes.new('ShaderNodeOutputMaterial'); g=t.nodes.new('ShaderNodeBsdfGlass'); g.inputs['IOR'].default_value=1.33; g.inputs['Roughness'].default_value=0
        tr=t.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.74,.72,.70,1); lp=t.nodes.new('ShaderNodeLightPath'); mx=t.nodes.new('ShaderNodeMixShader'); t.links.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]); t.links.new(g.outputs[0],mx.inputs[1]); t.links.new(tr.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],o.inputs[0])
        r=random.Random(11); D=[]; mask=Image.new('L',(1920,1080),0); md=ImageDraw.Draw(mask); K=1920/W
        def clear(x,y,R): return all(math.hypot(x-a,y-b)>R*1.18+c*1.18 for a,b,c in D)
        def quiet(x,y,R): # 읽는 글 자리는 비운다
            return not any(a-R<x<b+R and c-R<y<d+R for a,b,c,d in QUIET)
        QUIET=[(.4,5.35,.35,2.95),(.4,5.35,4.3,7.2)]
        for R0,R1,n in((.36,.5,7),(.2,.34,16),(.09,.19,48),(.04,.085,90),(.018,.04,190)):
            k=0
            for _ in range(20000):
                if k>=n:break
                R=r.uniform(R0,R1); x=r.uniform(-.2,W+.2); y=r.uniform(-.2,H+.2)
                if x<5.6 and r.random()<.55:continue
                if clear(x,y,R) and quiet(x,y,R): D.append((x,y,R)); k+=1
        s,c=math.sin(an),math.cos(an)
        for x,y,R in D:
            ph=[(n,r.uniform(0,.075 if R>.12 else .04)/n**.6,r.random()*6.3) for n in(2,3,4,5)]
            N,M=(72,26) if R>.1 else(32,12); v=[];f=[]; asp=.62 if R>.3 else .72 if R>.15 else .85
            on=abs(-(x-cx)*s+(y-cy)*c)<wd/2+R*.6 and abs((x-cx)*c+(y-cy)*s)<ln/2+R; z0=.012 if on else 0
            for j in range(M+1):
                th=math.radians(100)*j/M; pr=math.sin(th); hz=(math.cos(th)-math.cos(math.radians(100)))*asp
                for i in range(N):
                    a=2*math.pi*i/N; q2=1+sum(A*math.cos(n*a+p) for n,A,p in ph)*(j/M)
                    v.append((x-W/2+R*pr*q2*math.cos(a),H/2-y+R*pr*q2*math.sin(a),z0+R*hz*.95-.002))
            for j in range(M):
                for i in range(N): a=j*N+i;b2=j*N+(i+1)%N; f.append((a,a+N,b2+N,b2))
            me=bpy.data.meshes.new('d'); me.from_pydata(v,[],f)
            for p in me.polygons:p.use_smooth=True
            o=bpy.data.objects.new('d',me); S.collection.objects.link(o); me.materials.append(m); o.cycles.is_caustics_caster=True
            # 물방울과 그림자(오른쪽 아래로)를 함께 도려낸다
            for q3 in range(0,11): xx,yy=x+R*.1*q3,y+R*.1*q3; rr=R*(1.13-.02*q3); md.ellipse(((xx-rr)*K,(yy-rr)*K,(xx+rr)*K,(yy+rr)*K),fill=255)
        pts=[]
        for a,b2 in((-1,-1),(1,-1),(1,1),(-1,1)):
            u,w2=a*(ln/2+.13),b2*(wd/2+.07); pts.append(((cx+u*c-w2*s)*K,(cy+u*s+w2*c)*K))
        md.polygon(pts,fill=255)
        bpy.data.objects['k'].cycles.is_caustics_receiver=True; bpy.data.objects['tape'].cycles.is_caustics_receiver=True; L.cycles.is_caustics_light=True; S.cycles.caustics_refractive=True
        setup('over',jpg=False)
        im=Image.open(TMP+'over.png').convert('RGB').resize((1920,1080),3); im.putalpha(mask.filter(ImageFilter.GaussianBlur(2))); im.save(P('over.png'))
    else: setup('bg-2')
def cam(phi,sy0):   # 정사영. 바닥 앞줄(Y=0,Z=0)이 화면 가운데에서 sy0 위에 온다
    u=(0,math.sin(phi),math.cos(phi)); c=[-sy0*k for k in u]; d=(0,-math.cos(phi),math.sin(phi)); o=S.camera; o.location=[c[i]+30*d[i] for i in range(3)]; o.rotation_euler=(math.pi/2-phi,0,0)
def pmat(name,tex,rough=.8,bump=.006,tint=1,scale=.075,sp=.2):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; b=t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=sp
    g=t.nodes.new('ShaderNodeTexCoord'); oi=t.nodes.new('ShaderNodeObjectInfo'); mp=t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,scale*1.78,scale*1.78); t.links.new(g.outputs['Object'],mp.inputs[0])
    va=t.nodes.new('ShaderNodeVectorMath'); va.operation='SCALE'; va.inputs[0].default_value=(7.3,3.1,5.7); t.links.new(oi.outputs['Random'],va.inputs['Scale']); t.links.new(va.outputs[0],mp.inputs['Location'])
    def tx(f,nc):
        n=t.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(f); n.projection='BOX'; n.projection_blend=.1; t.links.new(mp.outputs[0],n.inputs[0])
        if nc:n.image.colorspace_settings.name='Non-Color'
        return n
    c=tx(TMP+tex+'c.png',0); h=tx(TMP+tex+'h.png',1); hs=t.nodes.new('ShaderNodeHueSaturation'); mr=t.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value=.86*tint; mr.inputs[4].default_value=1.08*tint
    t.links.new(oi.outputs['Random'],mr.inputs[0]); t.links.new(mr.outputs[0],hs.inputs['Value']); t.links.new(c.outputs[0],hs.inputs['Color']); t.links.new(hs.outputs[0],b.inputs['Base Color'])
    u=t.nodes.new('ShaderNodeBump'); u.inputs['Distance'].default_value=bump; t.links.new(h.outputs[0],u.inputs['Height']); t.links.new(u.outputs[0],b.inputs['Normal']); return m
def obj(name,v,f,m,bev=0,mw=None,th=0):
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.validate(); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); me.materials.append(m)
    if mw is not None:o.matrix_world=mw
    if th: k=o.modifiers.new('s','SOLIDIFY'); k.thickness=th; k.offset=0
    if bev: k=o.modifiers.new('b','BEVEL'); k.width=bev; k.segments=2
    return o
def cube(name,x0,x1,y0,y1,z0,z1,m,bev=0,mw=None):
    return obj(name,[(x,y,z) for z in(z0,z1) for y in(y0,y1) for x in(x0,x1)],[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],m,bev,mw)
def shoot(bg,over,front,world,phi,sy0):   # 본그림과, 앞에 놓인 물건만 도려낸 그림
    S.cycles.max_bounces=4
    cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cd.ortho_scale=W; o=bpy.data.objects.new('c',cd); S.collection.objects.link(o); S.camera=o; cam(phi,sy0)
    w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; n=w.node_tree.nodes['Background']; e=w.node_tree.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(P('../../bl/studio_small_09.hdr')); w.node_tree.links.new(e.outputs[0],n.inputs[0]); n.inputs[1].default_value=world
    S.render.engine='CYCLES'; S.cycles.samples=Q; S.cycles.use_denoising=True; S.cycles.use_adaptive_sampling=True; S.cycles.adaptive_threshold=.03; S.render.resolution_x=1920; S.render.resolution_y=1080; S.render.resolution_percentage=int(os.environ.get('R','100')); S.render.threads_mode='FIXED'; S.render.threads=int(os.environ.get('TH','4'))
    S.view_settings.view_transform='Standard'; S.render.image_settings.file_format='PNG'; S.render.filepath=TMP+bg+'.png'; bpy.ops.render.render(write_still=True)
    im=Image.open(TMP+bg+'.png').convert('RGB').resize((1920,1080),3); im.save(P(bg+'.jpg'),quality=92)
    def em(c):
        m=bpy.data.materials.new('e'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); a=t.nodes.new('ShaderNodeEmission'); a.inputs[0].default_value=(c,c,c,1); q=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(a.outputs[0],q.inputs[0]); return m
    A,B=em(1),em(0); n.inputs[1].default_value=0
    for x in S.objects:
        if x.type=='MESH': x.data.materials.clear(); x.data.materials.append(A if x.name.startswith(front) else B)
        if x.type=='LIGHT': x.hide_render=True
    S.cycles.samples=16; S.cycles.use_denoising=False; S.cycles.max_bounces=0; S.render.resolution_percentage=100; S.render.filepath=TMP+over+'m.png'; bpy.ops.render.render(write_still=True)
    im.putalpha(Image.open(TMP+over+'m.png').convert('L')); im.save(P(over+'.png'))
from mathutils import Matrix
if what=='3':   # 매출 탑 넷. 상자 하나가 10억 원, 맨 위 상자는 남은 만큼만 높다
    paper('w',WH,33,flute=0,fib=.6); paper('d',(.27,.165,.10),41,flute=0,fib=.8); phi=math.radians(8); U=.189/math.cos(phi); yaw=math.radians(-17); r=random.Random(5)
    box=pmat('box','k'); lid=pmat('lid','k',tint=1.04); band=pmat('band','w',bump=.003); dark=pmat('dark','d',bump=.02); FW,D=1.52,1.5
    obj('floor',[(-20,-9,0),(20,-9,0),(20,1.9,0),(-20,1.9,0)],[(0,1,2,3)],dark); obj('wall',[(-20,1.9,-1),(20,1.9,-1),(20,1.9,14),(-20,1.9,14)],[(0,1,2,3)],dark)
    for cx,v in zip((5.95,7.87,9.79,11.71),(21.2,24.8,29.1,33.7)):
        B=Matrix.Translation((cx-W/2,0,0))@Matrix.Rotation(yaw,4,'Z'); n=math.ceil(v)
        for i in range(n):
            z0=i*U; h=(min(i+1,v)-i)*U; j=i>7
            M=B@Matrix.Translation((r.gauss(0,.016)*j,r.gauss(0,.016)*j+D/2,0))@Matrix.Rotation(math.radians(r.gauss(0,.9))*j,4,'Z')
            a,b=FW/2,D/2; s=h*.42
            cube('T',-a+.012,a-.012,-b+.012,b-.012,z0+.001,z0+h-s-.004 if h>.08 else z0+h*.5,box,.006,M)
            cube('T',-a,a,-b,b,z0+h-s if h>.08 else z0+h*.5,z0+h-.004,lid,.008,M)
        cube('Tb',-FW/2-.02,FW/2+.02,-.02,D+.02,0.1*U,3.05*U,band,.012,B)
    light((-15,-9,9.5),1.5,6200,(1,0,2.6),(1,.90,.76)); shoot('bg-3','over3','T',.10,phi,-(6.72-3.75))
if what=='4':   # 모서리에서 본 거대한 상자 하나. 맞닿은 두 면에 3과 일이 찍혀 있다
    from PIL import ImageFont
    NIGHT=not os.environ.get('DAY')   # 먹갈색 벽에 오른쪽 면만 흰 종이색. DAY=1이면 견줘 본 흰 벽 판
    from mathutils import Vector
    WL,WR,HB=3.3,3.4,3.1; aL,aR=math.radians(47),math.radians(43)   # 왼쪽 면과 오른쪽 면의 폭, 높이, 화면과 이루는 각
    dL=Vector((-math.cos(aL),math.sin(aL),0)); dR=Vector((math.cos(aR),math.sin(aR),0)); nL=Vector((-math.sin(aL),-math.cos(aL),0)); nR=Vector((math.sin(aR),-math.cos(aR),0)); Z=Vector((0,0,1))
    paper('k',KR,7,fib=.8); paper('w',WH,33,flute=0,fib=.6); paper('d',(.27,.165,.10),41,flute=0,fib=.8)
    im=Image.open(TMP+'kc.png').convert('RGB'); iw,ih=im.size; px=iw/(WL+WR); pz=ih/HB; ss=2; mk=Image.new('L',(iw*ss,ih*ss),0)
    F=ImageFont.truetype('/root/.fonts/BlackHanSans.ttf',1600)
    for ch,x0,x1 in(('3',.30,WL-.13),('일',WL+.16,WL+WR-.22)):
        b=F.getbbox(ch); g=Image.new('L',(b[2]-b[0],b[3]-b[1]),0); ImageDraw.Draw(g).text((-b[0],-b[1]),ch,font=F,fill=255)
        z0,z1=HB-2.5,HB-.17; g=g.resize((round((x1-x0)*px*ss),round((z1-z0)*pz*ss)),3); mk.paste(g,(round(x0*px*ss),round(z0*pz*ss)))
    # 오른쪽 면은 온통 칠하고 글자만 판지색으로 남긴다
    e=round((WL+.03)*px*ss); half=mk.crop((e,0,iw*ss,ih*ss))
    if NIGHT: im.paste(Image.open(TMP+'wc.png').convert('RGB').crop((e//ss,0,iw,ih)),(e//ss,0))
    else: mk.paste(half.point(lambda v:255-v),(e,0))
    mk=mk.resize((iw,ih),1); rg=np.random.default_rng(4)
    no=lambda k:np.asarray(Image.fromarray((rg.random((ih//k,iw//k))*255).astype('uint8')).resize((iw,ih),3),float)/255
    wear=1-.02*no(3)*no(40); A=(np.asarray(mk,float)/255*np.clip(wear,0,1))[:,:,None]   # 찍은 잉크가 군데군데 옅다
    tone=np.ones((1,iw,3)); tone[:,:e//ss]=(1,.93,.81)   # 왼쪽 면은 더 진한 판지색 색면으로
    Image.fromarray(((np.asarray(im,float)*tone*(1-A)+np.array([33,17,9.])*A)*.87).astype('uint8')).save(TMP+'printc.png'); os.replace(TMP+'kh.png',TMP+'printh.png'); Image.open(TMP+'printh.png').save(TMP+'kh.png')
    pr=mat('print',rough=.85,bump=.005,spec=.15); k=pmat('kr','k',bump=.008,scale=.16,tint=.74); wh=pmat('wt','w',bump=.003,scale=.2); dark=pmat('dark','d',bump=.02,tint=.74)
    dn=wob(4,.012); RC=.055
    def skin(s,z):   # 모서리를 둥글게 돌아가는 겉면. 살짝 배가 부르다
        t=s-WL; q=abs(t); d,n,w=(dL,nL,WL) if t<0 else (dR,nR,WR); a=q/RC
        m=(nL+nR).normalized(); base=d*q; e=min(1,max(0,q/w)); bulge=.045*math.sin(math.pi*e)*math.sin(math.pi*min(1,z/HB))+dn(s*2,z*2)*math.sin(math.pi*e)
        r=max(0,1-q/RC); return base+n*bulge-m*(RC*.55*r*r)+Z*z
    nx,nz=900,160; v=[tuple(skin((WL+WR)*i/nx,HB*j/nz)) for j in range(nz+1) for i in range(nx+1)]
    o=obj('box',v,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)],pr); uv=o.data.uv_layers.new()
    for l in o.data.loops: i=l.vertex_index; uv.data[l.index].uv=((i%(nx+1))/nx,(i//(nx+1))/nz)
    for p in o.data.polygons:p.use_smooth=True
    # 윗날개 두 장: 겉종이 두 겹 사이에 물결 심. 가운데 이음선은 왼쪽 면과 나란하다
    TH=.115; O=lambda r,l,z:tuple(dR*r+dL*l+Z*(HB+z))
    def slab(r0,r1,l0,l1,z0,z1,m,bev=.004): return obj('flap',[O(r,l,z) for z in(z0,z1) for l in(l0,l1) for r in(r0,r1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,bev)
    for r0,r1 in((0.018,WR/2-.02),(WR/2+.02,WR)):
        slab(r0,r1,-.012,WL,0,.018,k); slab(r0,r1,-.012,WL,TH-.018,TH,k)
        N=int((r1-r0)*150); vv=[]
        for i in range(N+1):
            r=r0+(r1-r0)*i/N; z=TH/2+(TH/2-.022)*math.sin(2*math.pi*r/.135)
            vv+=[O(r,-.004,z),O(r,WL,z)]
        obj('flute',vv,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(N)],k,0,None,.012)
    slab(-.016,.02,-.012,WL,-.012,TH,k,.03)   # 왼쪽 면에서 접혀 올라온 자리
    slab(.02,WR-.02,.10,WL,.0,TH-.02,dark)   # 심 안쪽은 어둡다
    # 이음선을 덮고 오른쪽 면으로 넘어 내려오는 종이테이프
    tw=.27; c=WR/2
    path=[(WL,TH+.006),(.03,TH+.006),(-.012,TH-.006),(-.028,TH-.03),(-.034,.0),(-.030,-.06),(-.03,-.22)]
    vv=[];nn=28; rj=random.Random(3); jag=[rj.uniform(-.02,.02) for _ in range(nn+1)]
    for j,(l,z) in enumerate(path):
        for i in range(nn+1):
            r=c-tw+2*tw*i/nn; q=skin(WL+r,HB-.1)-dR*r-Z*(HB-.1); off=q.dot(nR) if j>=5 else 0
            vv.append(tuple(dR*r+dL*l+nR*(off+.004)+Z*(HB+z+(jag[i] if j==len(path)-1 else 0))))
    obj('tape',vv,[(j*(nn+1)+i,j*(nn+1)+i+1,(j+1)*(nn+1)+i+1,(j+1)*(nn+1)+i) for j in range(len(path)-1) for i in range(nn)],k if NIGHT else wh,0,None,.008)
    # 바닥에서 벽으로 이어지는 흰 종이 한 장
    pf=[(-9,0),(7,0)]+[(7+3*math.sin(a),3-3*math.cos(a)) for a in [math.pi/2*q/24 for q in range(1,25)]]+[(10,16)]; paper('c',(.965,.945,.905),51,flute=0,fib=.4); cy=dark if NIGHT else pmat('cyc','c',bump=.004,scale=.1)
    o=obj('wall',[(x,y,z) for y,z in pf for x in(-30,30)],[(2*q,2*q+1,2*q+3,2*q+2) for q in range(len(pf)-1)],cy)
    for q in o.data.polygons:q.use_smooth=True
    cd=bpy.data.cameras.new('c'); cd.sensor_width=36; cd.lens=41; cd.shift_x,cd.shift_y=.177,.105; co=bpy.data.objects.new('c',cd); S.collection.objects.link(co); S.camera=co; co.location=(.08,-5.5,.5); co.rotation_euler=(math.radians(90),0,0)
    S.render.resolution_x=1920; S.render.resolution_y=1080; bpy.context.view_layer.update()
    from bpy_extras.object_utils import world_to_camera_view as wc
    for n,q in(('모서리 위',Z*HB),('모서리 아래',Z*0),('왼끝 위',dL*WL+Z*HB),('왼끝 아래',dL*WL),('오른끝 위',dR*WR+Z*HB),('오른끝 아래',dR*WR),('글자 위',Z*(HB-.2)),('글자 아래',Z*(HB-2.52)),('뒤',dL*WL+dR*WR+Z*(HB+TH))):
        a=wc(S,co,q); print('자리',n,round(a.x*W,2),round((1-a.y)*H,2))
    if os.environ.get('DRY'): sys.exit()
    light((-15,-10.5,12.5),1.1,6700,(0,0,1.5),(1,.95,.87)); light((10,-15,5),6,4600 if NIGHT else 2050,(1,0,1.5),(1,.86,.70))   # 해와, 칠한 면에 도는 반사광
    w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; n=w.node_tree.nodes['Background']; e=w.node_tree.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(P('../../bl/studio_small_09.hdr')); w.node_tree.links.new(e.outputs[0],n.inputs[0]); n.inputs[1].default_value=.19
    S.render.engine='CYCLES'; S.cycles.samples=Q; S.cycles.use_denoising=True; S.cycles.use_adaptive_sampling=True; S.cycles.adaptive_threshold=.03; S.cycles.max_bounces=4; S.render.resolution_percentage=int(os.environ.get('R','100')); S.render.threads_mode='FIXED'; S.render.threads=int(os.environ.get('TH','4'))
    S.view_settings.view_transform='Standard'; S.render.image_settings.file_format='PNG'; S.render.filepath=TMP+'bg-4.png'; bpy.ops.render.render(write_still=True)
    Image.open(TMP+'bg-4.png').convert('RGB').resize((1920,1080),3).save(P('bg-4.jpg') if NIGHT else TMP+'day.jpg',quality=93)
