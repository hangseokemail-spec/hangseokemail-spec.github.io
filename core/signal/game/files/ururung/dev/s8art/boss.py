# 태엽 거북 「째깍」. 단위 미터, 앞 -y. 등딱지, 머리, 다리 넷, 꼬리, 등 태엽을 따로 내보내 코드로 움직인다
import sys;from props import *
import kit
def dome(a,e,k=1): return Vector((math.sin(a)*math.sin(e)*2.0*k,-math.cos(a)*math.sin(e)*2.2*k,1.35+math.cos(e)*1.5*k))
def nrm(a,e): p=dome(a,e);return Vector((p.x/4,p.y/4.84,(p.z-1.35)/2.25)).normalized()
def on(o,a,e,k=1.0,spin=0):
    n=nrm(a,e);q=n.to_track_quat('Z','Y').to_matrix().to_4x4();o.data.transform(Matrix.Translation(dome(a,e,k))@q@Matrix.Rotation(spin,4,'Z'));return o
def shell():
    L=[tf(lathe([(math.sin(t),math.cos(t)*1.0) for t in np.linspace(0,pi/2,10)],32,'brass',60),(0,0,1.35),s=(2.0,2.2,1.5))]
    L.append(tf(lathe([(0,-.62),(.5,-.6),(.85,-.42),(.98,-.12),(1.0,0)],32,'cream',60),(0,0,1.35),s=(2,2.2,1)));L.append(tf(prism(gearpts(1.13,1.03,30),.26,'gold',b=.03),(0,0,1.18),s=(2.02,2.2,1)));L.append(tf(torus(1.05,.075,'red',40,7),(0,0,1.48),s=(2.0,2.2,1.4)))
    def scute(r,m,gearm=None):
        q=[prism([(math.cos(i*pi/3)*r*1.0,math.sin(i*pi/3)*r) for i in range(6)],.13,'gold',b=.03,at=(0,0,-.05)),prism([(math.cos(i*pi/3)*r*.84,math.sin(i*pi/3)*r*.84) for i in range(6)],.2,m,b=.05,at=(0,0,-.05),seg=2)]
        if gearm: q.append(gear(r*.55,.09,12,gearm,'gold',4,b=.01,at=(0,0,.18)))
        return join(q)
    L.append(on(scute(.62,'green'),0,.001))
    for i in range(6): L.append(on(scute(.6,'blue' if i%2 else 'teal','brass' if i%2 else None),i*pi/3+pi/6,.62))
    for i in range(12): L.append(on(scute(.46,['green','teal','green','blue'][i%4],'copper' if i%3==0 else None),i*pi/6,1.12))
    # 뒤쪽 배출 구멍 둘과 목 둘레, 앞 시계판
    L.append(torus(.72,.13,'gold',22,8,at=(0,-1.98,1.42),rot=(pi/2,0,0),s=(1,1,.95)));L.append(tf(cyl(.66,.66,.1,'black',20),(0,-1.95,1.42),(pi/2,0,0)))
    for s in(-1,1): L.append(tf(lathe([(.16,0),(.16,.5),(.23,.56),(.23,.7),(.14,.72),(.12,.5)],12,'copper',40),(s*.85,1.55,1.95),(-.9,0,s*.3)))
    for s in(-1,1):
        for y in(-1.3,1.35): L.append(torus(.46,.1,'gold',16,6,at=(s*1.28,y,.95),rot=(.0,s*.5,0)))
    return join(L)
def head():   # 목 밑동이 0. 앞으로 나와 살짝 위를 본다
    MAT['skin']=lambda:lacq('skin','#6cc3a0','#3f8f7c','#a8e6c4','#e8d890',.45,(1,1,1),.25,.15,.2)
    L=[tf(lathe([(.0,0)]+[(.47+.07*(i%2),.13*i) for i in range(8)]+[(.4,1.0)],18,'copper',30),(0,.25,-.12),(pi/2-.35,0,0))]
    c=Vector((0,-1.15,.42));F=[ball(.8,'skin',26,17,(1.06,1.0,.94),w=1.6),ball(.62,'cream',24,13,(1.14,.86,.58),(0,-.40,-.30),w=2.2)]
    F+=[tube([(-.44,-.77,-.30),(-.25,-.90,-.40),(0,-.935,-.42),(.25,-.90,-.40),(.44,-.77,-.30)],.03,'black',5,w=1.5)]
    F+=[ball(.035,'black',6,5,at=(s*.11,-.9,-.13),w=1.5) for s in(-1,1)]
    F+=[eye(s*.31,-.70,.17,.25,yaw=s*.36,w=3,mad=0,sc=1.2) for s in(-1,1)]
    # 외알 안경, 시계바늘 콧수염, 숱 많은 흰 눈썹, 놋쇠 투구
    F.append(torus(.33,.045,'gold',24,6,at=(.345,-.80,.17),rot=(pi/2,0,.36),s=(1,1,1.1)));F.append(tube([(.66,-.62,.1),(.78,-.38,-.1),(.74,.0,-.3)],.02,'gold',5))
    for s in(-1,1):
        F.append(tf(prism([(0,-.05),(.36,-.13),(.78,-.02),(.36,.11),(0,.05)],.07,'gold',b=.015,at=(0,0,-.03)),(s*.09,-.93,-.24),(pi/2,0,0),(s,1,1)));F[-1].data.transform(Matrix.Rotation(0,4,'Z'))
        F.append(tf(join([ball(.13,'ivory',9,7,(1.2,.7,.75),(k*.17,0,abs(k-1)*-.03+k*.05)) for k in(0,1,2)]),(s*.14,-.80,.47),(0,0,s*.3),(s,1,1)))
    F+=[tf(lathe([(math.sin(t)*.86,math.cos(t)*.80) for t in np.linspace(0,1.02,7)],24,'brass',50),(0,.06,.08),(-.22,0,0)),tf(torus(.735,.06,'red',28,6),(0,-.03,.48),(-.22,0,0)),tf(gear(.34,.14,12,'gold','red',4,b=.015),(0,-.12,.93),(-.22,0,0))]
    F+=[tf(join([ball(.3,'ivory',12,9,(1.1,.7,.9),w=1.2),ball(.24,'ivory',10,7,(.95,.7,1),(0,-.02,-.26)),ball(.14,'ivory',8,6,(.8,.7,1.4),(0,-.02,-.52))]),(0,-.72,-.74),(.12,0,0))]
    F+=[ball(.13,'blush',10,6,(1.1,.4,.7),(s*.63,-.62,-.16),(0,0,s*.75)) for s in(-1,1)]
    L.append(tf(join(F),c,(-.16,0,0)));return join(L)
def leg(s,f):  # 엉덩이가 0
    L=[tf(ball(.46,'green',16,10,(1,1,.95)),(0,0,-.05)),lathe([(.36,-.95),(.4,-.88),(.36,-.6),(.36,-.2),(.4,0)],16,'green',50),torus(.39,.07,'gold',18,6,at=(0,0,-.42)),lathe([(.5,-1.0),(.52,-.86),(.42,-.7)],16,'brass',40),cyl(.5,.5,.02,'iron',16,at=(0,0,-1.0))]
    for a in(-.55,0,.55): L.append(ball(.13,'ivory',9,6,(.9,1,1.1),(math.sin(a)*.47,-math.cos(a)*.47,-.88)))
    L.append(tf(gear(.24,.08,10,'copper','gold',4,b=.01),(s*.42,0,-.1),(0,pi/2,0)));return join(L)
def tail():
    L=[tf(lathe([(.24,0),(.2,.3),(.1,.7),(0,.95)],10,'green',50),rot=(-pi/2-.25,0,0))]+[torus(.23-.07*i,.035,'gold',12,5,at=(0,.15+.24*i,-.03-.06*i),rot=(pi/2-.25,0,0)) for i in range(3)];return join(L)
def bkey():
    L=[cyl(.13,.13,.9,'gold',12),cyl(.26,.22,.14,'red',14,b=.03),ball(.2,'red',12,8,at=(0,0,1.1))]+[torus(.36,.12,'gold',20,8,at=(s*.42,0,1.15),rot=(pi/2,0,0),s=(1.1,.95,1)) for s in(-1,1)];return join(L)
if __name__=='__main__' and sys.argv[-1]=='head':
    reset();pics();kit.scaleK(3.2);world();sun(1.4);o=head();o.name='head';bake('jhead',[o],512,target=4500)
elif __name__=='__main__':
    reset();pics();kit.scaleK(3.2);world();sun(1.4);O=[]
    def add(n,o,at,rot=(0,0,0)): o.name=n;o.location=at;o.rotation_euler=rot;O.append(o)
    add('shell',shell(),(0,0,0));add('head',head(),(0,-1.72,1.55));add('bkey',bkey(),(0,1.05,2.62),(-.42,0,0));add('tail',tail(),(0,2.0,1.2))
    for n,s,y in(('l0',-1,-1.3),('l1',1,-1.3),('l2',-1,1.35),('l3',1,1.35)): add(n,leg(s,y),(s*1.42,y,1.0))
    bake('jjk',O,1024,target=14500)
