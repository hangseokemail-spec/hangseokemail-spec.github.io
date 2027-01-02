# 태엽 궁 졸개 넷. 앞은 -y, 키는 1 안팎
import sys;from kit import *
import kit
from PIL import Image,ImageDraw
from mobs_eye import eye
def wkey(s,mat='gold',m2='red'):   # 태엽 열쇠: 굴대 위로 두 고리
    L=[cyl(.05,.05,.3,mat,8),cyl(.085,.085,.05,m2,10,at=(0,0,.0),b=.01)]
    for q in(-1,1): L.append(keep(torus(.13,.045,mat,20,8,at=(q*.14,0,.39),rot=(pi/2,0,0),s=(1.08,.92,1))))
    L.append(ball(.07,m2,10,7,at=(0,0,.36)));return tf(join(L),s=s)
def rivets(P,r,mat='gold',w=.7): return [ball(r,mat,6,4,(1,1,.7),p,w=w) for p in P]
def mouse():
    # 놋쇠 몸통에 옻칠한 등판. 큰 귀는 톱니, 꼬리는 용수철, 발은 바퀴
    B=keep(ball(.36,'brass',26,15,(1,1.12,.92),(0,.06,.42),(.12,0,0)))
    shell=lathe([(math.sin(t)*.385,math.cos(t)*.385) for t in np.linspace(0,1.35,8)],26,'red',50);keep(shell);tf(shell,(0,.1,.44),(-.62,0,0),(1,1.1,.93))
    trim=torus(.374,.024,'gold',28,5,at=(0,.1,.44),rot=(-.62,0,0),s=(1,1.1,1));tf(trim,(0,-.045,.062))
    H=[keep(ball(.21,'cream',20,12,(1.12,.85,.86),(0,-.29,.40),w=1.6)),ball(.07,'pink',10,7,(1.15,.8,.85),(0,-.475,.47),w=1.6),box(.105,.03,.1,'white',(0,-.44,.275),b=.012,w=1.6),box(.006,.034,.09,'black',(0,-.445,.275))]
    H+=[tube([(-.1,-.435,.345),(-.05,-.462,.32),(0,-.468,.345),(.05,-.462,.32),(.1,-.435,.345)],.011,'black',4)]
    H+=[ball(.055,'blush',8,6,(1,.4,.75),(s*.185,-.42,.37),(0,0,s*.45),w=1.3) for s in(-1,1)]
    H+=[eye(s*.125,-.36,.56,.082,brow=1,yaw=s*.28) for s in(-1,1)]
    for s in(-1,1):
        g=prism(gearpts(.215,.182,12),.05,'brass');p=cyl(.145,.13,.03,'pink',20,at=(0,0,.045));q=torus(.146,.018,'gold',20,5,at=(0,0,.052));H.append(tf(keep(join([g,p,q])),(s*.255,-.1,.74),(pi/2-.12,0,s*.42)))
        for k in(0,1): H.append(tube([(s*.14,-.44,.42-k*.05),(s*.26,-.46,.44-k*.09),(s*.36,-.43,.47-k*.13)],lambda t:.008*(1-t*.6),'iron',4))
    W=[]
    for s in(-1,1):
        for y,r in((-.16,.125),(.26,.15)): W.append(tf(keep(join([prism(gearpts(r,r*.84,12),.085,'iron'),cyl(r*.5,r*.42,.11,'gold',16)])),(s*.25,y,r),(0,s*pi/2,0)))
    tail=tube([(math.cos(a)*(.075-.004*a/6)+math.sin(a*.12)*.12,.42+a*.0165,.36+math.sin(a)*(.075-.004*a/6)+a*.007) for a in np.linspace(0,6*pi,42)],.017,'copper',5)
    riv=rivets([(math.sin(a)*.38*math.cos(e)*.99,.1-math.cos(a)*.0+.41*math.sin(e)*.2+.18,.44+.35*math.cos(a)) for a in(-1.0,-.55,.55,1.0) for e in(0,)],.022)
    seam=tube([(0,.1+math.sin(t)*.425*1.0,.44+math.cos(t)*.36) for t in np.linspace(-.75,1.5,12)],.017,'gold',5)
    body=join([B,shell,trim,seam,tail]+H+W+riv)
    k=tf(wkey(.95),(0,0,0));k.location=(0,.2,.78);k.rotation_euler=(-.32,0,0)
    return [('body',body),('key',k)]
def top():
    # 나무 팽이: 색띠, 놋쇠 테, 쇠구슬 끝, 앞에 얼굴
    im=Image.new('RGB',(1024,256),'#b8743c');d=ImageDraw.Draw(im)
    for y0,y1,c in((0,34,'#d8b070'),(34,44,'#6a2c1a'),(44,150,'#d23c30'),(150,162,'#ffe2a0'),(162,196,'#2f62b0'),(196,206,'#ffe2a0'),(206,256,'#2a8a74')): d.rectangle((0,256-y1,1024,256-y0),fill=c)
    for i in range(16): x=i*64+32;y=256-179;d.polygon([(x-20,y+15),(x,y-15),(x+20,y+15)],fill='#ffe2a0')
    im.save(OUT+'/_top.png');MAT['tpic']=lambda:pic('tpic',OUT+'/_top.png',.28,.6)
    L=[lathe([(.05,.1),(.13,.2),(.26,.36),(.385,.55),(.43,.68),(.42,.76)],32,'tpic',60,1.3),lathe([(.42,.755),(.445,.765),(.45,.8),(.43,.825),(.36,.835),(.30,.87),(0,.885)],32,'brass',45)]
    L+=[cyl(.075,.055,.09,'iron',16,at=(0,0,.045)),ball(.06,'iron',12,8,at=(0,0,.055)),torus(.13,.022,'gold',24,6,at=(0,0,.2))]
    L+=[cyl(.12,.10,.05,'red',24,at=(0,0,.875),b=.012),cyl(.035,.035,.12,'gold',10,at=(0,0,.91)),ball(.066,'gold',14,9,at=(0,0,1.045))]
    for i in range(10): a=i*2*pi/10+.3;L.append(ball(.024,'gold',8,5,at=(math.sin(a)*.385,-math.cos(a)*.385,.838),w=.6))
    # 옆에 박힌 놋쇠 날개 넷: 돌 때 바람개비처럼 보인다
    for i in range(4):
        a=i*pi/2+pi/4;L.append(tf(prism([(0,-.02),(.17,-.05),(.2,.0),(.16,.035),(0,.05)],.10,'brass',b=.012,at=(0,0,-.05)),(math.sin(a)*.4,-math.cos(a)*.4,.63),(.0,.25,a-pi/2+.25)))
    L+=[eye(s*.135,-.40,.63,.095,yaw=s*.32,w=2.6) for s in(-1,1)];L+=[tf(join([ball(.07,'mouth',12,7,(1.25,.35,.75),w=2),box(.1,.02,.026,'white',(0,-.022,.036),b=.006,w=2)]),(0,-.355,.475),(.5,0,0))]
    L+=[ball(.045,'blush',8,5,(1.1,.4,.7),(s*.235,-.31,.525),(.4,0,s*.6),w=1.2) for s in(-1,1)]
    return [('body',join(L))]
def bell():
    # 범종: 배가 볼록하고 끝이 살짝 오므라든다. 위에 용머리 고리, 손에 나무 망치
    wob=None;P=[(0,.95),(.13,.945),(.22,.915),(.285,.85),(.325,.74),(.355,.6),(.378,.42),(.382,.3),(.37,.205),(.385,.19),(.385,.12),(.36,.1),(.32,.1),(.3,.2)]
    L=[keep(lathe(P[::-1],32,'brass',50,1.5)),cyl(.31,.31,.02,'black',20,at=(0,0,.17)),torus(.332,.018,'gold',32,5,at=(0,0,.745)),torus(.375,.014,'gold',32,4,at=(0,0,.245)),lathe([(.383,.2),(.4,.19),(.4,.125),(.383,.112)],32,'copper',40)]
    for o in L[2:]: keep(o)
    # 젖꼭지 무늬 아홉씩 네 칸(옆과 뒤)
    for a0 in(1.25,-1.25,pi-.55,pi+.55):
        for i in(-1,0,1):
            for z,r in((.7,.338),(.63,.351),(.56,.361)): a=a0+i*.17;L.append(ball(.021,'gold',5,3,at=(math.sin(a)*r,-math.cos(a)*r,z),w=.7))
        L.append(torus(.1,.013,'gold',4,4,at=(math.sin(a0)*.35,-math.cos(a0)*.35,.63),rot=(pi/2-.12,pi/4*0,a0),s=(1.25,1.0,1)))
    for i in range(14): a=(i+.5)*2*pi/14;L.append(ball(.03,'gold',6,5,(1,.4,1.2),(math.sin(a)*.4,-math.cos(a)*.4,.158),(0,0,a),w=.7))
    # 용뉴
    L+=[keep(tube([*[(-math.cos(t)*.135,0,.96+math.sin(t)*.17) for t in np.linspace(-.25,pi+.25,16)]],lambda t:.045-.012*math.sin(t*pi),'gold',9)),keep(ball(.06,'red',12,8,at=(0,0,1.19))),ball(.05,'gold',8,6,(1.3,1,.8),(-.13,-.03,.97)),ball(.05,'gold',8,6,(1.3,1,.8),(.13,-.03,.97))]
    L+=[keep(torus(.053,.018,'rope',18,6,at=(0,0,1.29),rot=(pi/2,0,0)))]
    L+=[eye(s*.13,-.335,.6,.085,yaw=s*.35,sc=1.1,w=2.6) for s in(-1,1)]
    L+=[tf(join([ball(.1,'mouth',14,8,(1.35,.3,.8),w=2),ball(.045,'gold',8,6,(1,.8,1.1),(0,-.03,-.03),w=1.5),torus(.1,.016,'gold',18,5,rot=(pi/2,0,0),s=(1.37,1,.8))]),(0,-.366,.405),(.05,0,0))]
    L+=[ball(.05,'blush',8,5,(1.1,.35,.7),(s*.245,-.28,.47),(0,0,s*.7),w=1.2) for s in(-1,1)]
    for s in(-1,1): L+=[ball(.12,'iron',16,8,(1,1.3,.62),(s*.16,-.06,.05)),keep(tube([(s*.33,-.02,.52),(s*.4,-.05,.51),(s*.45,-.1,.485),(s*.47,-.17,.472),(s*.47,-.24,.47)],.04,'copper',10)),keep(ball(.068,'gold',12,8,at=(s*.465,-.27,.48)))]
    ham=join([cyl(.024,.024,.44,'dwood',7,at=(0,0,-.12)),tf(cyl(.09,.09,.24,'wood',18,b=.018),(0,.12,.32),(pi/2,0,0)),torus(.092,.014,'gold',18,4,at=(0,.07,.32),rot=(pi/2,0,0)),torus(.092,.014,'gold',18,4,at=(0,-.07,.32),rot=(pi/2,0,0))]);L.append(tf(ham,(.465,-.29,.5),(.35,.15,0)))
    return [('body',join(L))]
def moth():
    # 태엽나비: 놋쇠 테에 색유리를 끼운 날개. 날개는 따로 움직인다
    B=[ball(.1,'red',12,9,(1,1,1.25),(0,-.02,.62)),lathe([(0,.0),(.045,.03),(.075,.14),(.08,.3),(.055,.46),(0,.48)],12,'brass',60),ball(.125,'cream',18,11,(1.1,1,1),(0,-.07,.82),w=1.8)]
    tf(B[1],(0,.06,.12),(-.35,0,0));B+=[torus(.078-.006*abs(i-1.5),.017,'gold',14,5,at=(0,.03-(i*.03),.24+i*.075),rot=(-.35,0,0)) for i in range(4)]
    B+=[lathe([(math.sin(t)*.137,math.cos(t)*.137) for t in np.linspace(0,1.25,5)],20,'teal',60)];tf(B[-1],(0,-.055,.835),(-.35,0,0),(1.1,1,1));B+=[torus(.13,.016,'gold',20,4,at=(0,-.045,.868),rot=(-.35,0,0),s=(1.1,1,1))]
    B+=[eye(s*.062,-.172,.825,.05,yaw=s*.35,w=2.6) for s in(-1,1)]+[tube([(-.03,-.196,.755),(0,-.2,.742),(.03,-.196,.755)],.008,'black',4)]
    for s in(-1,1):
        B.append(tube([(s*(.05+.012*t+.028*math.cos(t*2.2)),-.1-.012*t+.028*math.sin(t*2.2),.93+t*.022) for t in np.linspace(0,10,30)],.009,'copper',4));B.append(ball(.03,'amber',8,6,at=(s*.2,-.22,1.17)))
    B+=[tf(wkey(.55),(0,.06,.66),(-1.35,0,0))]
    def wing(s):
        up=[(0,0),(.1,.2),(.3,.42),(.55,.52),(.72,.44),(.74,.25),(.62,.05),(.4,-.05),(.15,-.06)];lo=[(.05,-.08),(.3,-.09),(.5,-.16),(.56,-.32),(.46,-.46),(.3,-.45),(.16,-.32)];L=[]
        def sm(P,n=3):
            for _ in range(n-1): P=[q for a,b in zip(P,P[1:]+P[:1]) for q in((a[0]*.75+b[0]*.25,a[1]*.75+b[1]*.25),(a[0]*.25+b[0]*.75,a[1]*.25+b[1]*.75))]
            return P
        for P,mat,c in((up,'teal',(.45,.25)),(lo,'amber',(.34,-.29))):
            P=sm(P,3);L.append(keep(prism(P,.022,mat,at=(0,0,-.011),w=1.1)));L.append(keep(tube([(x,y,0) for x,y in P],.022,'gold',5,closed=True,w=1.4)))
            for k in(.55,): L.append(keep(tube([((x-c[0])*k+c[0],(y-c[1])*k+c[1],0) for x,y in P[::2]],.017,'gold',4,closed=True,s=(1,1,1.7),w=1.6)))
            L.append(tf(prism(gearpts(.11,.085,9),.05,'brass',at=(0,0,-.025)),(*c,0)));L.append(ball(.04,'red' if mat=='teal' else 'teal',8,6,(1,1,.9),(*c,0)))
        for a,b in(((.02,0),(.34,.2)),((.06,-.08),(.24,-.24))): L.append(tube([(*a,0),((a[0]+b[0])/2,(a[1]+b[1])/2+.03,0),(*b,0)],.018,'gold',4,s=(1,1,1.6),w=1.6))
        o=join(L);tf(o,rot=(pi/2,0,0),s=(s,1,1)) if 0 else tf(o,s=(s,1,1));tf(o,rot=(pi/2-.45,0,0));o.location=(s*.07,.03,.62);return o
    return [('body',join(B)),('wL',wing(-1)),('wR',wing(1))]
S={'cmouse':(mouse,512,4300),'ctop':(top,512,3600),'cbell':(bell,512,4500),'cmoth':(moth,512,4500)}
for n in(sys.argv[1:] or S):
    reset();world();sun(1.0);f,sz,tg=S[n];P=f();obs=[]
    for k,o in P: o.name=k;obs.append(o)
    bake(n,obs,sz,target=tg)
