# 태엽 궁 배경과 장치. 크기 단위는 미터
import sys,random;from kit import *
import kit
from PIL import Image,ImageDraw,ImageFont
import glob
FT=os.environ.get('FONT','/home/user/w/font.ttf')
def dan(path,H=256,W=1024,style=0):
    # 단청: 붉은 바탕 위에 연꽃 머리초와 색띠
    im=Image.new('RGB',(W,H),'#2f8a72');d=ImageDraw.Draw(im);B=[('#1d3c78',18),('#fff0cf',7),('#d9482f',16),('#fff0cf',7),('#f0a93a',9)]
    y=0
    for c,h in B: d.rectangle((0,y,W,y+h),fill=c);d.rectangle((0,H-y-h,W,H-y),fill=c);y+=h
    n=8;p=W/n
    for i in range(n):
        cx=(i+.5)*p;cy=H/2
        for r,c in((58,'#fff0cf'),(52,'#d9482f'),(40,'#fff0cf'),(34,'#f29a86'),(22,'#fff0cf'),(17,'#1d3c78'),(8,'#f0c04a')):
            for k in range(8): a=k*pi/4;q=r*.42;x=cx+math.cos(a)*r*.62;yy=cy+math.sin(a)*r*.62;d.ellipse((x-q,yy-q,x+q,yy+q),fill=c)
            d.ellipse((cx-r*.7,cy-r*.7,cx+r*.7,cy+r*.7),fill=c)
        for s in(-1,1): x=cx+p/2;d.polygon([(x-14,cy),(x,cy-34),(x+14,cy),(x,cy+34)],fill='#fff0cf');d.polygon([(x-9,cy),(x,cy-24),(x+9,cy),(x,cy+24)],fill='#1d3c78')
    im.save(path);return path
def dial(path,S=1024):
    im=Image.new('RGB',(S,S),'#fbeccb');d=ImageDraw.Draw(im);c=S/2
    def ring(r,col): d.ellipse((c-r*c,c-r*c,c+r*c,c+r*c),fill=col)
    ring(1,'#c98a2c');ring(.955,'#1d3c78');ring(.93,'#fbeccb')
    for i in range(48): a=i*pi/24;r0,r1=(.86,.92) if i%4 else(.82,.92);d.line([(c+math.sin(a)*c*r0,c-math.cos(a)*c*r0),(c+math.sin(a)*c*r1,c-math.cos(a)*c*r1)],fill='#1d3c78',width=9 if i%4==0 else 4)
    f=ImageFont.truetype(FT,int(S*.105))
    for i,t in enumerate('자축인묘진사오미신유술해'): a=i*pi/6;x=c+math.sin(a)*c*.69;y=c-math.cos(a)*c*.69;d.text((x,y),t,font=f,fill='#a8281f' if i%3==0 else '#2a2433',anchor='mm')
    ring(.5,'#e8c069');ring(.485,'#2f8a72');ring(.45,'#fbeccb')
    for k in range(16): a=k*pi/8;P=[(c+math.sin(a+q)*c*r,c-math.cos(a+q)*c*r) for q,r in((0,.12),(-.13,.3),(0,.43),(.13,.3))];d.polygon(P,fill='#d9482f' if k%2 else '#f0a93a')
    ring(.13,'#1d3c78');im.save(path);return path
def pics():
    MAT['dan']=lambda:pic('dan',dan(OUT+'/_dan.png'),.4,.3);MAT['dial']=lambda:pic('dial',dial(OUT+'/_dial.png'),.35,.4)
def grid(w,h,nx,ny): pass
def plate(r,mat,n=48,z=0,w=1):  # 위를 보는 원판, 그림을 똑바로
    v=[(0,0,z)]+[(math.cos(2*pi*i/n)*r,math.sin(2*pi*i/n)*r,z) for i in range(n)];f=[(0,i+1,(i+1)%n+1) for i in range(n)];uv=[[(.5+v[k][0]/r/2,.5+v[k][1]/r/2) for k in q] for q in f];return mk('pl',v,f,mat,uv,30,w)
def up(o): # 열린 판은 겉이 어느 쪽인지 스스로 못 정한다. 위를 보게 맞춘다
    # 휘어진 네모는 파묻힌 면으로 잘못 지워져 지붕에 구멍이 났다. 세모로 나눠 둔다
    if sum(p.normal.z for p in o.data.polygons)<0: o.data.flip_normals()
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free()
    return keep(o,2)
def roof(w,d,h,eave=.35,mat='tile',rows=9):
    # 기와지붕: 처마가 들리는 네 귀 지붕. 골마다 수키와
    L=[];n=10
    def P(u,v,s):  # u -1..1 처마를 따라, v 0 처마 1 마루
        q=1-v*.82;x=u*w/2*(1-v*(1-.38));y=-(d/2)*(1-v);z=h*max(0,v)**1.35+.22*abs(u)**3*(1-v)*eave*3;return x,y,z
    for sd in range(2):
        v=[];f=[]
        for j in range(5):
            for i in range(n+1): v.append(P(i/n*2-1,j/4,1))
        for j in range(4):
            for i in range(n): a=j*(n+1)+i;f.append((a,a+1,a+n+2,a+n+1))
        o=mk('r',v,f,mat,None,60);L.append(up(tf(o,rot=(0,0,pi*sd))))
        for i in range(rows): u=(i+.5)/rows*2-1;L.append(tf(tube([tuple(Vector(P(u,t,1))+Vector((0,0,.03))) for t in(-.02,.3,.65,1)],.055,mat,5),rot=(0,0,pi*sd)))
    def Q(u,v): y=u*d/2*(1-v);x=w/2*(1-v*(1-.38));return x,y,h*max(0,v)**1.35+.22*abs(u)**3*(1-v)*eave*3
    for sd in range(2):
        v=[];f=[];m=6
        for j in range(5):
            for i in range(m+1): v.append(Q(i/m*2-1,j/4))
        for j in range(4):
            for i in range(m): a=j*(m+1)+i;f.append((a,a+1,a+m+2,a+m+1))
        L.append(up(tf(mk('r',v,f,mat,None,60),rot=(0,0,pi*sd))));k=max(3,int(rows*d/w))
        for i in range(k): u=(i+.5)/k*2-1;L.append(tf(tube([tuple(Vector(Q(u,t))+Vector((0,0,.03))) for t in(-.02,.5,1)],.055,mat,5),rot=(0,0,pi*sd)))
        for s in(-1,1): L.append(tf(tube([tuple(Vector(P(s,t,1))+Vector((0,0,.06))) for t in(-.04,.25,.6,1)],.085,mat,6),rot=(0,0,pi*sd)))
    L.append(box(w*.42,.2,.24,mat,(0,0,h+.08),b=.04));L+=[ball(.13,'gold',8,6,(.8,1,1.3),(s*w*.21,0,h+.26)) for s in(-1,1)]
    L.append(box(w*.9,d*.88,.1,'green',(0,0,-.09)));return L
def pillar():
    H=4.6;L=[lathe([(.5,0),(.52,.12),(.44,.24),(.34,.34)],16,'stone',40),lathe([(.27,.3),(.275,1.6),(.265,3.2),(.25,3.55)],16,'red',60),lathe([(.262,3.05),(.275,3.07),(.268,3.8),(.25,3.82)],16,'dan',40,1.6)]
    L+=[torus(.29,.035,'gold',16,5,at=(0,0,z)) for z in(.42,3.05,3.84)]
    for a in(0,pi/2):
        for z,l in((3.95,1.0),(4.2,1.45),(4.45,1.9)): L.append(box(l,.2,.2,'green' if z!=4.2 else 'red',(0,0,z),(0,0,a),b=.03))
        for z,l in((4.2,1.5),(4.45,1.95)): L+=[box(.05,.24,.16,'gold',(math.cos(a)*s*l/2,math.sin(a)*s*l/2,z),(0,0,a),b=.01) for s in(-1,1)]
    L.append(tf(gear(.42,.1,12,'brass','gold',4,b=.01),(0,-.33,2.45),(pi/2,0,0)));return join(L)
def gearA(): return gear(1,.2,22,'brass','copper',6,b=.012,rim=.17,hub=.2)
def gearB():
    o=gear(1,.24,14,'iron','brass',4,b=.014,rim=.26,hub=.26);return o
def wall():
    # 궁 담장 6미터: 돌 받침, 붉은 벽돌 무늬, 기와
    L=[box(6,.62,.5,'stone',(0,0,.25),b=.04)];random.seed(4)
    for i in range(8): L.append(box(.7,.66,.22+.04*(i%2),'stone',(-2.63+i*.75,0,.13),b=.03))
    L.append(box(5.96,.42,1.3,'red',(0,0,1.1)));L+=[box(6,.46,.07,'cream',(0,0,z)) for z in(.56,1.68)]
    for i in range(5):
        x=-2.4+i*1.2
        for s in(-1,1): L.append(tf(gear(.36,.08,12,'gold' if i%2 else 'copper','brass',4,b=.008),(x,s*.23,1.12),(pi/2,0,0)))
    L.append(box(6.05,.5,.14,'dan',(0,0,1.8)))
    for s in(-1,1):
        L.append(box(6.1,.62,.06,'tile',(0,s*.26,2.02),(-s*.62,0,0)))
        for i in range(15): x=-2.86+i*.41;L.append(tube([(x,s*.55,1.86),(x,s*.27,2.07),(x,0,2.26)],.075,'tile',6));L.append(ball(.08,'gold',6,4,(1,.5,1),(x,s*.57,1.86)))
    L.append(tube([(-3.05,0,2.32),(3.05,0,2.32)],.12,'tile',8));return join(L)
def tower():
    # 시계 누각: 이층, 앞에 큰 시계판
    L=[box(5,4.2,.7,'stone',(0,0,.35),b=.08),box(3.6,3,2.2,'red',(0,0,1.8))]
    for x in(-1.95,1.95):
        for y in(-1.65,1.65): L.append(cyl(.2,.19,2.4,'red',10,at=(x,y,.7)))
    L.append(box(4.3,3.7,.4,'dan',(0,0,3.05)));L+=[tf(o,(0,0,3.35)) for o in roof(6.4,5.6,1.1,rows=11)]
    L.append(box(2.9,2.5,2.4,'dwood',(0,0,5.2),b=.05));L+=[cyl(.16,.16,2.4,'red',8,at=(x,y,4.0)) for x in(-1.45,1.45) for y in(-1.25,1.25)]
    for s,r in((-1,0),(1,pi)):
        q=tf(plate(1.28,'dial',36,.0,2.6),rot=(pi/2,0,r),at=(0,s*1.42,5.25));L+=[q,torus(1.32,.11,'gold',32,7,at=(0,s*1.4,5.25),rot=(pi/2,0,0),w=1.3)]
        L+=[tf(box(.1,.06,.78,'iron',b=.01,at=(0,0,.3)),(0,s*1.47,5.25),(0,.9,0)),tf(box(.07,.06,1.1,'iron',b=.01,at=(0,0,.42)),(0,s*1.5,5.25),(0,-.5,0)),ball(.13,'gold',10,7,(1,.6,1),(0,s*1.5,5.25))]
    L.append(box(3.3,2.9,.34,'dan',(0,0,6.45)));L+=[tf(o,(0,0,6.7)) for o in roof(5,4.4,1.3,rows=9)];L.append(tf(gear(.62,.14,14,'gold','red',5,b=.01),(0,0,8.75),(pi/2,0,0)));return join(L)
def lantern():
    L=[lathe([(.42,0),(.44,.1),(.3,.2),(.13,.3),(.11,1.0),(.16,1.1),(.36,1.2),(.36,1.28),(.2,1.285)],16,'stone',30),cyl(.24,.24,.42,'lamp',12,at=(0,0,1.28))]
    for i in range(8): a=(i+.5)*pi/4;L.append(cyl(.03,.03,.44,'red',5,at=(math.sin(a)*.26,-math.cos(a)*.26,1.27)))
    L+=[lathe([(.5,1.68),(.46,1.76),(.24,1.92),(.1,2.02),(0,2.03)],16,'tile',30),torus(.485,.03,'gold',24,5,at=(0,0,1.69)),ball(.09,'gold',10,7,(1,1,1.2),(0,0,2.1))];return join(L)
def tkey():
    # 바닥 한가운데 박힌 큰 태엽 열쇠
    L=[lathe([(.62,0),(.62,.1),(.5,.16),(.44,.3),(.3,.36)],32,'brass',35),prism(gearpts(.78,.66,16),.1,'iron',b=.012),cyl(.13,.13,.9,'gold',18,at=(0,0,.3)),torus(.17,.05,'red',22,7,at=(0,0,.62)),ball(.17,'red',12,8,at=(0,0,1.3),w=1.5)]
    for s in(-1,1): L.append(keep(torus(.3,.095,'gold',30,10,at=(s*.36,0,1.38),rot=(pi/2,0,0),s=(1.1,.95,1))));L.append(ball(.08,'teal',8,6,at=(s*.74,0,1.38)))
    return join(L)
def bob():
    # 시계추: 막대 끝에 둥근 추. 매다는 곳이 0, 아래로 5.4
    L=[cyl(.05,.05,4.7,'dwood',8,at=(0,0,-4.7)),torus(.12,.04,'iron',12,5,rot=(pi/2,0,0))]
    L+=[tf(lathe([(0,-.17),(.4,-.15),(.62,-.08),(.68,0),(.62,.08),(.4,.15),(0,.17)],36,'brass',35),(0,0,-5.2),(pi/2,0,0))]
    for s in(-1,1): L+=[torus(.45,.03,'gold',30,5,at=(0,s*.14,-5.2),rot=(pi/2,0,0)),ball(.16,'red',12,7,(1,.4,1),(0,s*.17,-5.2))]
    L+=[cyl(.09,.14,.2,'gold',10,at=(0,0,-4.62)),cyl(.03,.1,.22,'iron',8,at=(0,0,-6.05))];return join(L)
def cog():
    # 굴러오는 톱니 바퀴(세워서 굴림, 굴대가 x)
    o=gear(1,.42,12,'iron','brass',4,b=.03,rim=.24,hub=.26);tf(o,rot=(0,pi/2,0));L=[o]
    for s in(-1,1): L.append(torus(.62,.045,'red',24,5,at=(s*.215,0,0),rot=(0,pi/2,0)))
    return join(L)
def drop_():
    # 떨어지는 놋추
    L=[lathe([(0,0),(.2,.08),(.5,.42),(.56,.68),(.5,.9),(.24,1.02),(.12,1.06)],26,'brass',40),torus(.55,.05,'red',26,6,at=(0,0,.7)),torus(.13,.045,'gold',18,7,at=(0,0,1.18),rot=(pi/2,0,0))];L+=[ball(.05,'gold',6,4,at=(math.sin(i*pi/4)*.5,math.cos(i*pi/4)*.5,.86)) for i in range(8)];return join(L)
def spout():
    # 불을 뿜는 놋화로: 앞(-y)으로 입을 벌린 짐승 얼굴
    L=[lathe([(.5,0),(.52,.14),(.36,.24),(.33,.38)],20,'stone',30),ball(.44,'brass',22,12,(1,1.02,.86),(0,0,.66)),lathe([(.2,1.0),(.3,1.06),(.32,1.16),(.24,1.2),(.2,1.1),(0,1.08)],24,'gold',40)]
    L+=[tf(lathe([(.12,0),(.2,.1),(.27,.2),(.3,.24),(.25,.26),(.17,.16)],24,'copper',40),(0,-.36,.6),(pi/2,0,0)),tf(cyl(.18,.2,.03,'lamp',18),(0,-.44,.6),(pi/2,0,0))]
    L+=[eye(s*.2,-.36,.86,.09,yaw=s*.35) for s in(-1,1)];L+=[tf(lathe([(.1,0),(.07,.16),(0,.3)],8,'gold',50),(s*.3,-.02,.96),(0,s*.6,0)) for s in(-1,1)];return join(L)
def bridge():
    # 도는 다리 11 x 5 (y 가 길이)
    L=[];random.seed(7)
    for i in range(22): L.append(box(4.6,.46,.16,'wood',(random.uniform(-.03,.03),-5.25+i*.5,-.08),(0,0,random.uniform(-.008,.008)),b=.02))
    for s in(-1,1):
        L+=[box(.28,11,.26,'red',(s*2.36,0,-.02),b=.04),box(.1,11,.06,'gold',(s*2.36,0,.13),b=.01),box(.5,10.4,.34,'dwood',(s*1.3,0,-.32))]
        for i in range(8): L.append(ball(.07,'gold',8,5,at=(s*2.36,-4.9+i*1.4,.17)))
    L.append(cyl(1.3,1.0,.5,'brass',20,at=(0,0,-.75)));L.append(cyl(.9,.9,.05,'brass',24,at=(0,0,.0),b=.01));L.append(tf(gear(.62,.05,12,'gold','red',5),(0,0,.06)));return join(L)
def gate():
    # 보스 앞 궁문: 폭 9.4, 가운데 6미터가 비어 있다
    L=[]
    for s in(-1,1):
        L+=[box(1.3,1.5,.6,'stone',(s*3.95,0,.3),b=.06),box(1.0,1.15,4.3,'red',(s*3.95,0,2.7),b=.04),box(1.14,1.28,.3,'dan',(s*3.95,0,1.0)),box(1.14,1.28,.34,'dan',(s*3.95,0,4.5))]
        L+=[tf(gear(.44,.12,14,'gold','copper',5,b=.01),(s*3.95,-.62,z),(pi/2,0,0)) for z in(2.0,2.95)];L.append(tf(gear(.3,.12,10,'iron','brass',4,b=.01),(s*3.95,-.62,3.68),(pi/2,0,0)))
    L+=[box(9.3,.9,.62,'dan',(0,0,5.0)),box(9.5,1.05,.12,'gold',(0,0,4.66),b=.02),box(9.5,1.05,.12,'gold',(0,0,5.36),b=.02)]
    L+=[tf(o,(0,0,5.45)) for o in roof(9.2,3.2,1.25,eave=.3,rows=15)]
    L+=[tf(plate(.86,'dial',30,0,2.2),rot=(pi/2,0,0),at=(0,-.78,4.88)),torus(.92,.12,'gold',30,7,at=(0,-.74,4.88),rot=(pi/2,0,0),w=1.2),tf(gear(1.07,.16,18,'brass',None,5,b=.012),(0,-.58,4.88),(pi/2,0,0)),tf(box(.07,.05,.5,'iron',at=(0,0,.2),b=.01),(0,-.84,4.88),(0,.8,0)),tf(box(.05,.05,.72,'iron',at=(0,0,.28),b=.01),(0,-.86,4.88),(0,-.5,0)),ball(.09,'red',8,6,(1,.6,1),(0,-.87,4.88))]
    return join(L)
from mobs_eye import eye
P={'k_pillar':(pillar,384,1500,1),'k_gear':(gearA,384,900,.7),'k_gearb':(gearB,256,700,.7),'k_wall':(wall,512,1900,2),'k_tower':(tower,768,3800,3),'k_lamp':(lantern,256,960,1),'k_key':(tkey,384,2500,.8),'k_bob':(bob,256,1150,1.5),'k_cog':(cog,256,900,.8),'k_drop':(drop_,256,1000,.6),'k_fire':(spout,256,1900,.6),'k_bridge':(bridge,640,1300,2.4),'k_gate':(gate,640,3000,2.4)}
if __name__=='__main__':
    for n in(sys.argv[1:] or P):
        reset();pics();f,sz,tg,k=P[n];kit.scaleK(k);world();sun(1.4);o=f();o.name=n;bake(n,[o],sz,target=tg)
