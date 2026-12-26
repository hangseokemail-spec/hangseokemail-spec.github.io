# 바닥 그림과 도는 판: 돌과 놋쇠를 정말로 깔아 놓고 위에서 찍는다
import sys,random;from props import *
import kit
def cam(w,res,name,q=84,sunrot=(.75,.5,0),e=2.2,alpha=False):
    s=bpy.context.scene;c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=w;o=bpy.data.objects.new('c',c);o.location=(0,0,10);bpy.context.collection.objects.link(o);s.camera=o;s.render.resolution_x=s.render.resolution_y=res;s.render.film_transparent=alpha;s.render.image_settings.file_format='PNG';s.cycles.use_denoising=True;sun(e,sunrot,.15);s.render.filepath=f'{OUT}/{name}.png';bpy.ops.render.render(write_still=True)
    from PIL import Image;Image.open(f'{OUT}/{name}.png').convert('RGBA' if alpha else 'RGB').save(f'{OUT}/{name}.webp',quality=q,method=6);print(name,os.path.getsize(f'{OUT}/{name}.webp')//1024,'KB')
def slabs(W,rows,mats,seed,b=.035,gap=.03,h=.12,lo=.7,hi=1.6):
    random.seed(seed);y=-W/2;L=[]
    for hh in rows:
        x=-W/2-random.random()*.6
        while x<W/2:
            w=random.uniform(lo,hi);L.append(box(w-gap,hh-gap,h,random.choice(mats),(x+w/2,y+hh/2,random.uniform(-.018,.018)),(random.uniform(-.012,.012),random.uniform(-.012,.012),0),b=b,seg=2));x+=w
        y+=hh
def yard():   # 궁 마당: 푸른 회색 박석, 놋쇠 띠와 박아 넣은 톱니
    kit.scaleK(2.2);MAT['s1']=lambda:stone('s1','#8f9bb4','#66718c','#c3cde0','#4f7a68',.7);MAT['s2']=lambda:stone('s2','#a29fb2','#75738c','#d6d2e2','#4f7a68',.7);MAT['s3']=lambda:stone('s3','#7f8fae','#566684','#b4c4dc','#4f7a68',.7)
    slabs(5.6,[1.05,.95,1.2,.36,1.1,.94],['s1','s1','s2','s3'],3)
    box(6,6,.05,'dwood',(0,0,-.09));L=[box(6,.09,.04,'brass',(0,y,.055),b=.015) for y in(.42,.74)]
    for i in range(7): prism([(-.13,0),(0,-.13),(.13,0),(0,.13)],.05,'gold' if i%2 else 'copper',at=(-2.6+i*.87,.58,.045),b=.012)
    for x,y,r in((-1.5,-1.6,.62),(1.7,2.0,.5)): cyl(r*1.12,r*1.12,.05,'iron',36,at=(x,y,.03));gear(r,.1,16,'brass','copper',5,b=.012,at=(x,y,.07))
def deck():   # 태엽실: 놋판과 나무판, 못, 사이로 보이는 톱니
    kit.scaleK(2.2);random.seed(5);box(6,6,.05,'iron',(0,0,-.5))
    for x,y,r in((0,0,1.0),(1.35,.95,.72),(-1.2,-1.1,.7)): gear(r,.2,18,'copper','brass',5,b=.02,at=(x,y,-.3))
    C=[(-2.75,-2.75,2,1.5,'w'),(-.75,-2.75,2,2,'b'),(1.25,-2.75,1.5,2.7,'w'),(-2.75,-1.25,2,1.55,'b'),(-2.75,.3,1.3,2.45,'w'),(-1.45,.3,.7,2.45,'c'),(1.25,-.05,1.5,1.2,'c'),(1.25,1.15,1.5,1.6,'b'),(-.75,1.05,2,1.7,'w'),(-.75,-.75,2,1.8,'g')]
    for x,y,w,h,k in C:
        cx,cy=x+w/2,y+h/2
        if k=='w':
            n=round(w/.33)
            for i in range(n): box(w/n-.018,h-.05,.1,'dwood',(x+(i+.5)*w/n,cy,random.uniform(-.01,.01)),b=.014,seg=2)
        elif k=='g':
            for i in range(5): box(.1,h-.08,.1,'iron',(x+.2+i*(w-.4)/4,cy,0),b=.02)
            for s in(-1,1): box(w-.05,.14,.13,'brass',(cx,cy+s*(h/2-.09),0),b=.02);box(.14,h-.05,.13,'brass',(cx+s*(w/2-.09),cy,0),b=.02)
        else:
            m={'b':'iron','c':'green'}[k];box(w-.05,h-.05,.08,'brass',(cx,cy,0),b=.02);box(w-.26,h-.26,.12,m,(cx,cy,.02),b=.03,seg=2)
            for a in(-1,1):
                for c in(-1,1): ball(.05,'gold',10,6,at=(cx+a*(w/2-.13),cy+c*(h/2-.13),.05))
def side():   # 벼랑 옆면: 놋판과 톱니
    kit.scaleK(2);random.seed(9);box(6,6,.05,'iron',(0,0,-.3))
    for i in range(4):
        for j in range(3): box(1.4,1.86,.1,random.choice(['iron','brass','dwood','iron']),(-2.1+i*1.42,-1.9+j*1.9,-.1),b=.03)
    for x,y,r,m in((-1.6,-1.4,1.0,'brass'),(.1,-.4,.8,'copper'),(1.7,.9,1.1,'brass'),(-1.4,1.6,.85,'iron')): gear(r,.2,18,m,'copper',5,b=.02,at=(x,y,.1))
    for x in(-.6,2.5): tube([(x,-3,.2),(x,3,.2)],.12,'copper',10)
def disc():   # 도는 판: 열두 칸 시계 바닥. 반지름 1
    kit.scaleK(.5);cyl(1,.985,.05,'iron',96,at=(0,0,-.05));torus(.955,.036,'brass',96,8,at=(0,0,0),s=(1,1,.7));prism(gearpts(.905,.865,48),.03,'gold',b=.004);cyl(.85,.85,.034,'dwood',72);torus(.845,.011,'gold',72,6,at=(0,0,.034))
    MAT['dl']=lambda:pic('dl',dial(OUT+'/_dial.png',1400),.5,.1);random.seed(3)
    for i in range(12):
        a=i*pi/6;P=[(math.sin(a+d)*r,math.cos(a+d)*r) for d,r in[(-.235,.52),(-.12,.525),(0,.527),(.12,.525),(.235,.52),(.248,.82),(.12,.826),(0,.828),(-.12,.826),(-.248,.82)]];prism(P[::-1],.045,'green' if i%3==0 else('dwood' if i%2 else 'blue'),b=.008)
    f=ImageFont.truetype(FT,200)
    for i,t in enumerate('자축인묘진사오미신유술해'):
        a=i*pi/6;c=bpy.data.curves.new('t','FONT');c.body=t;c.font=bpy.data.fonts.load(FT,check_existing=True);c.size=.2;c.extrude=.006;c.bevel_depth=.002;c.align_x='CENTER';c.align_y='CENTER';o=bpy.data.objects.new('t',c);bpy.context.collection.objects.link(o);o.location=(math.sin(a)*.675,math.cos(a)*.675,.05);o.rotation_euler=(0,0,-a);c.materials.append(M_('gold'))
    cyl(.5,.5,.03,'iron',64);torus(.5,.018,'brass',64,6,at=(0,0,.03));gear(.46,.06,28,'brass','copper',6,b=.006,at=(0,0,.045),rim=.15);cyl(.2,.2,.08,'red',40,b=.01);torus(.2,.014,'gold',40,6,at=(0,0,.075))
    for i in range(24): a=(i+.5)*pi/12;ball(.014,'gold',8,5,at=(math.sin(a)*.955,math.cos(a)*.955,.025))
F={'t_k8a':(yard,5.5,512,0),'t_k8b':(deck,5.5,512,0),'t_k8c':(side,5.5,512,0),'k8disc':(disc,2,768,1)}
if __name__=='__main__':
    for n in(sys.argv[1:] or F): reset();pics();f,w,r,al=F[n];world(1.0,.8,.6,1.6);f();cam(w,r,n,82,alpha=bool(al))
