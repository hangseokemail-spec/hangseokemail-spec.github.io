# 오린 그림들. 한 사람 키가 100, 발이 y=0, 위가 +
from cut import *
class F:
    def __init__(s): s.p=[]
    def a(s,col,pts,sm=False,name='조각'):
        g=pts if hasattr(pts,'geom_type') else Polygon(curve(pts) if sm else [p[-2:] for p in pts]).buffer(0)
        s.p.append([col,g,name]);return s
    def add(s,o,dx=0,dy=0,k=1,flip=False,rot=0):
        for c,g,n in o.p:
            g=A.scale(g,-k if flip else k,k,origin=(0,0))
            if rot:g=A.rotate(g,rot,origin=(0,0))
            s.p.append([c,A.translate(g,dx,dy),n])
        return s
def book(k=1,c1=WHITE,c2=BLUSH):
    f=F();f.a(c1,[(0,0),(-3,17),(-19,22),(-17,4)],name='책');f.a(c2,[(0,0),(-3,17),(13,23),(16,5)],name='책');return f
def head(f,x,y,skin,hair,k=1,st=0):
    q=lambda P:[(x+a*k,y+b*k) for a,b in P]
    f.a(skin,q([(-4,-6),(-5,4),(-2,9),(5,9),(7,4),(10,1),(7,-1),(6,-6),(2,-8),(2,-12),(-4,-12)]),name='얼굴')
    H=[[(-6,-3),(-9,6),(-3,13),(6,12),(9,6),(1,5),(-1,-3)],
       [(-7,-14),(-11,2),(-6,12),(3,13),(9,7),(2,5),(0,-4),(-1,-13)],
       [(-6,0),(-13,2),(-14,8),(-8,9),(-3,13),(6,12),(8,6),(1,5),(-2,-1)],
       [(-8,4),(-6,12),(5,14),(8,8),(17,6),(16,4),(4,4)]][st]
    f.a(hair,q(H),name='머리')
def stand(coat=INK,arm=ROSE,leg=WHITE,skin=BLUSH,hair=INK,st=0,b=(WHITE,BLUSH)):
    f=F()
    f.a(leg,[(-9,0),(5,0),(5,4),(-2,5),(-1,40),(-11,40)],name='다리').a(leg,[(6,0),(20,0),(20,4),(13,5),(11,40),(1,40)],name='다리')
    f.a(coat,[(-19,26),(-2,22),(20,27),(14,58),(12,76),(4,82),(-6,80),(-13,66)],name='외투')
    head(f,4,92,skin,hair,1,st)
    f.add(book(1,*b),31,62)
    f.a(arm,[(-6,75),(3,77),(9,60),(29,68),(31,62),(7,50),(-2,55)],name='팔')
    return f
def sit(coat=INK,arm=ROSE,leg=WHITE,skin=BLUSH,hair=INK,st=0,b=(WHITE,BLUSH)):
    f=F()
    f.a(coat,[(-17,0),(8,0),(8,20),(5,42),(-3,48),(-13,42),(-21,18)],name='몸')
    f.a(leg,[(-12,0),(-9,13),(21,35),(29,33),(38,5),(49,4),(49,0),(29,0),(22,20),(4,3)],name='다리')
    head(f,2,58,skin,hair,1,st)
    f.add(book(.95,*b),31,34,rot=12)
    f.a(arm,[(-7,42),(1,43),(6,28),(26,38),(29,33),(6,18),(-3,24)],name='팔')
    return f
def lie(coat=INK,arm=ROSE,leg=WHITE,skin=BLUSH,hair=INK,st=0,b=(WHITE,BLUSH)):
    f=F()
    f.a(leg,[(-20,0),(-18,13),(-48,11),(-58,35),(-66,33),(-54,0)],name='다리')
    f.a(leg,[(-22,0),(-22,10),(-40,9),(-41,38),(-34,39),(-50,41),(-49,37),(-50,0)],name='다리')
    f.a(coat,[(-26,0),(-25,14),(0,17),(18,33),(27,30),(26,18),(14,3),(4,0)],name='몸')
    head(f,29,44,skin,hair,1,st)
    f.a(arm,[(18,30),(26,30),(30,8),(44,14),(46,9),(26,0),(20,2)],name='팔')
    f.add(book(.95,*b),52,1)
    return f
def walk(coat=INK,arm=ROSE,leg=WHITE,skin=BLUSH,hair=INK,st=0,item='book'):
    f=F()
    f.a(leg,[(-26,4),(-20,0),(-12,20),(6,42),(-8,46),(-20,22)],name='다리').a(leg,[(18,0),(31,0),(31,5),(24,5),(8,45),(-4,42),(12,20)],name='다리')
    f.a(coat,[(-18,30),(0,26),(18,31),(12,60),(11,77),(4,82),(-6,80),(-12,64)],name='외투')
    head(f,4,92,skin,hair,1,st)
    if item=='book': f.a(WHITE,[(2,36),(18,42),(12,62),(-3,56)],name='책')
    f.a(arm,[(-6,76),(3,76),(5,58),(14,46),(9,41),(-4,54)],name='팔')
    return f
def runner(coat=INK,arm=ROSE,leg=WHITE,skin=BLUSH,hair=INK,st=0):
    f=F()
    f.a(leg,[(-38,22),(-32,15),(-14,26),(6,40),(-4,48),(-20,36)],name='다리').a(leg,[(12,2),(24,0),(26,5),(20,8),(26,34),(6,48),(-4,42),(14,28)],name='다리')
    f.a(coat,[(-10,38),(12,38),(20,66),(18,78),(8,82),(-2,74)],name='몸')
    head(f,17,92,skin,hair,1,st)
    f.a(arm,[(6,78),(14,76),(4,58),(-14,60),(-15,66),(0,66)],name='팔')
    f.add(book(.95),46,66,rot=-14)
    f.a(arm,[(10,76),(18,77),(26,64),(44,72),(46,66),(26,55)],name='팔')
    return f
def cheer(coat=INK,arm=ROSE,leg=WHITE,skin=BLUSH,hair=INK,st=0,item=None):
    f=F()
    f.a(leg,[(-14,0),(0,0),(0,4),(-6,5),(0,40),(-11,40)],name='다리').a(leg,[(8,0),(22,0),(22,4),(16,5),(11,40),(0,40)],name='다리')
    if item: f.add(item,34,104)
    f.a(arm,[(-12,72),(-5,79),(-26,106),(-32,102)],name='팔').a(arm,[(6,78),(12,70),(36,104),(30,109)],name='팔')
    f.a(coat,[(-17,28),(18,28),(13,58),(12,76),(4,82),(-5,82),(-13,74),(-13,60)],name='외투')
    head(f,1,93,skin,hair,1,st)
    return f
def seat(coat=INK,arm=ROSE,leg=WHITE,skin=BLUSH,hair=INK,st=0,stool=WHITE,gest=True):
    f=F()
    f.a(stool,[(-16,0),(-12,0),(-9,24),(3,24),(6,0),(10,0),(8,29),(-15,29)],name='걸상')
    f.a(leg,[(-12,28),(-12,40),(20,40),(26,36),(25,5),(34,4),(34,0),(17,0),(16,28)],name='다리')
    f.a(coat,[(-15,30),(8,31),(8,58),(5,70),(-3,75),(-12,69),(-17,48)],name='몸')
    head(f,0,85,skin,hair,1,st)
    f.a(arm,[(-8,67),(0,69),(6,52),(26,62),(28,56),(6,43),(-3,49)],name='팔')
    return f
def hull(col,L=110,h=26):
    f=F();f.a(col,[(-L/2,h),(L/2+4,h+2),(L/2-16,0),(-L/2+14,0)],name='배')
    f.a(BLUSH if col==WHITE else '#9CCB1E',[(-L/2,h),(L/2+4,h+2),(L/2-3,h-6),(-L/2+4,h-7)],name='배 접은 턱');return f
def scissors(c=RED):
    f=F()
    f.a(INK,[(-3,0),(3,2),(14,46),(9,44)]).a(INK,[(3,0),(-3,2),(-14,46),(-9,44)])
    for s in(-1,1):
        o=Polygon([(s*2,2),(s*4,-14),(s*12,-20),(s*20,-13),(s*18,-3),(s*9,1)]);i=Polygon([(s*7,-4),(s*8,-12),(s*13,-14),(s*15,-9),(s*13,-5)])
        f.a(c,o.difference(i),name='가위')
    return f
def bird(kind,col=WHITE,bill=RED,leg=INK):
    f=F();n={'heron':'ca77f63b','egret':'afaed2dc','duck':'1c044a03','stand':'acd492be','fly':'d20848dc','grebe':'deba1d91','gull':'404d3b71','dog':'52ee5145','husky':'92321113','corm':'21a3420c'}[kind]
    g=A.scale(trace(n),100,-100,origin=(0,0));a,b,c,d=g.bounds;W=c-a
    cut=lambda bx:g.intersection(box(*bx))
    B=None
    if kind=='heron':
        L=box(a+W*.24,-1,99,30.5)  # 다리
        legs=g.intersection(L);tail=[]
        B=box(a+W*.70,88,99,99);f.a(leg,legs.buffer(.5),name='다리')
        lo=[q_ for q_ in polys(legs.buffer(.5).intersection(box(-99,1.5,99,3)))]
        for q_ in lo:
            x0=q_.centroid.x;f.a(leg,[(x0-2,-1),(x0-1,3),(x0+1.2,3.2),(x0+8,-1.2)],name='발')
        body=unary_union([g.difference(L)]+tail).difference(B)
        body=body.buffer(-.55).buffer(.55)
        pl=g.difference(L).difference(B).difference(body.buffer(.4))
        f.a(leg,[(a+W*.42,95),(a+W*.47,96),(a+W*.44,70)],name='댕기');f.a(bill,g.intersection(B).buffer(.3),name='부리')
        f.a(col,body.buffer(.4),name='왜가리')
    elif kind=='egret':
        L=box(-99,-1,99,51);f.a(leg,g.intersection(L).buffer(.35),name='다리');B=box(a,86,a+W*.21,99)
        f.a(bill,g.intersection(B).buffer(.2),name='부리');f.a(col,g.difference(L).difference(B).buffer(-.5).buffer(.7),name='백로')
    elif kind in('duck','grebe','corm'):
        k={'duck':.10,'grebe':.23,'corm':.27}[kind];B=box(a-1,d*(.5 if kind=='duck' else .84),a+W*k,d*(.75 if kind=='duck' else .975))
        f.a(bill,g.intersection(B),name='부리')
        r=g.difference(B)
        if kind=='grebe': r=r.difference(box(-99,-1,99,33))
        f.a(col,r.buffer(-.8).buffer(.9),name='물새')
        if kind=='duck': f.a(leg,[(a+W*.36,30),(a+W*.5,44),(a+W*.8,38),(a+W*.93,32),(a+W*.7,18),(a+W*.46,16)],name='날개')
        if kind=='grebe':f.a(leg,[(a+W*.34,56),(a+W*.55,62),(a+W*.82,54),(a+W*.6,44),(a+W*.42,45)],name='날개')
    elif kind=='fly':
        B=box(a-1,0,a+W*.10,60);f.a(bill,g.intersection(B),name='부리');f.a(col,g.difference(B).buffer(-.9).buffer(.9),name='나는 새')
    else: f.a(col,g.buffer(-.4).buffer(.4),name='동물')
    return f
def paperboat(c=WHITE,c2=BLUSH):
    f=F();f.a(c2,[(-22,20),(3,62),(26,21)],name='종이배').a(c,[(-58,26),(0,18),(60,28),(34,0),(-34,0)],name='종이배').a(c,[(-22,21),(3,62),(4,18)],name='종이배');return f
def tent(c=WHITE,s=RED):
    f=F()
    f.a(INK,[(-46,0),(-42,0),(-42,52),(-46,52)]).a(INK,[(42,0),(46,0),(46,52),(42,52)])
    f.a(c,[(-52,48),(-36,82),(36,84),(54,48)],name='천막')
    for i in(0,2,4):
        x0,x1=-52+106*i/5,-52+106*(i+1)/5;t0,t1=-36+72*i/5,-36+72*(i+1)/5
        f.a(s,[(x0,48),(t0,82.5),(t1,83),(x1,48),((x0+x1)/2,40)],name='천막 줄')
        if i<4:
            x2=-52+106*(i+2)/5;f.a(c,[(x1,48.5),(x2,48.5),((x1+x2)/2,40)],name='천막 끝')
    return f
def reeds(n=5,c=ROSE,seed=1,h=100):
    r=random.Random(seed);f=F()
    for i in range(n):
        x=(i-n/2)*11+r.uniform(-3,3);k=h*r.uniform(.6,1.05);b=r.uniform(-26,26)
        f.a(c,[('c',x-3,0),(x-6+b*.3,k*.45),('c',x+b,k),(x+6+b*.45,k*.5),('c',x+4,0)],True,'풀')
    return f
def tree(c=ROSE,trunk=INK,seed=1):
    r=random.Random(seed);f=F()
    f.a(trunk,[(-5,0),(6,0),(3,40),(4,90),(0,120),(-3,88),(-2,40)],name='줄기')
    for i in range(6):
        y=44+i*15
        for s in(-1,1):
            L=(46-i*4)*r.uniform(.85,1.1);yy=y+r.uniform(-4,4);u=22+i*2
            f.a(c,[('c',s*1,yy),(s*L*.45,yy+3),('c',s*L,yy+u),(s*L*.5,yy+17),('c',s*1,yy+9)],True,'잎')
    f.a(c,[('c',-2,128),(-9,146),('c',1,168),(9,146),('c',3,128)],True,'잎')
    return f
def E_(): pass
def leafy(c=ROSE,seed=1):
    "한 장으로 오린 잎나무. 마디마다 크기와 각도가 다르다"
    r=random.Random(seed);from shapely.geometry import Point
    g=[Polygon([(-5,0),(6,0),(3,60),(5,118),(-1,120),(-3,60)])];y=38;sd=1
    while y<118:
        L=r.uniform(30,44)*(1-.0035*(y-38));w=r.uniform(8,12);an=r.uniform(18,48)
        e=A.scale(Point(0,0).buffer(1),L/2,w/2+2);e=A.translate(e,L/2,0);e=A.rotate(e,an,origin=(0,0))
        if sd<0:e=A.scale(e,-1,1,origin=(0,0))
        g.append(A.translate(e,0,y));y+=r.uniform(7,11);sd=-sd
    g.append(A.translate(A.scale(Point(0,0).buffer(1),8,19),2,130))
    return F().a(c,unary_union(g),name='잎나무')
