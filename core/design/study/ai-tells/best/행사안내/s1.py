s=Sl()
from shapely.geometry import Point
PALE='#ABBDFF';LEG='#1531B6'
def bigreader():
    f=F();SK=BLUSH
    f.a('#D93308',[(-4,1),(-2,15),(35,17),(41,12),(40,-2),(32,-1)],name='먼 허벅지')
    f.a('#FF9CC2',[(32,1),(40,0),(36.5,-13),(30,-13)],name='먼 종아리')
    f.a(SK,[(40,2),(49,2),(49.6,-13),(41,-13)],name='종아리')
    f.a(INK,[(-27,-7),(-6,-6),(9,-2),(14,10),(13,30),(9,46),(2,54),(-8,54),(-17,46),(-23,28),(-26,10)],name='외투')
    f.a(RED,[(-9,-2),(-9,11),(2,16),(43,15),(50,9),(50,-1),(39,-2)],name='허벅지')
    f.a(SK,[(-3,48),(-2,60),(8,58),(6,48)],name='목')
    f.a(SK,[(-3,60),(-3,72),(4,78),(13,76),(15,69),(19.5,64.5),(15.5,62.5),(15,58),(9,54.5),(3,55)],name='얼굴')
    f.a(INK,[(9.5,66.2),(14.2,65.0),(14.0,64.0),(9.2,65.1)],name='내려다보는 눈')
    f.a(INK,[(-5,57),(-10,64),(-9,74),(-2,81),(8,82),(15,77),(15.5,71),(8,71.5),(3,66),(2,58)],name='머리')
    f.a(INK,[(-9,72),(-16,71),(-20,77),(-17,84),(-9,84),(-5,78)],name='묶은 머리')
    # 책
    f.a(RED,[(38,21),(34,43),(13,47.5),(14.5,25)],name='책 표지').a(RED,[(38,21),(34,43),(57,50),(61,27)],name='책 표지')
    f.a(BLUSH,[(38,23),(34.5,45.5),(50,55),(55,33)],name='넘어가는 책장')
    f.a(WHITE,[(38,23),(34,44.5),(15,49.5),(17,27.5)],name='책장').a(WHITE,[(37.3,23.1),(33.2,44.4),(56,51.5),(59.5,29.5)],name='책장')
    for i in range(4):
        y=30+i*4.1
        f.a(BLUE,[(20.2-i*.4,y+1.9),(33-i*.7,y-.9),(32.8-i*.7,y+.4),(20-i*.4,y+3.2)],name='글줄')
        L=[55,54.4,53.6,0][i]
        if not L:continue
        f.a(BLUE,[(40.4-i*.7,y-.7),(L-i*.3,y+3.2),(L-.2-i*.3,y+4.5),(40.2-i*.7,y+.6)],name='글줄')
    f.a(SK,[(61.5,31),(62.5,39),(58,41),(54.5,38.5),(55,35),(57.5,31)],name='먼 손')
    f.a('#D93308',[(-13,46),(-3,50),(6,28),(23,30),(24,21),(1,16),(-6,22)],name='팔')
    f.a(SK,[(22,29.5),(30,30),(32,26),(29,21.5),(23,21.5)],name='손')
    return f

# 접은 종이 강 한 장이 7이 된다
O=(13.12,.36);I=(9.75,2.72)
seven=snip(Polygon([(-.1,.86),(4.2,.70),(8.8,.48),O,(12.3,2.75),(11.5,5.1),(10.55,7.9),(6.75,7.9),(8.2,5.3),I,(5.6,2.86),(2.6,3.02),(-.1,3.06)]),.004,.03,.8,.006)
s.put(seven.buffer(.013,join_style=2),WHITE,'강 종이 속살',tol=.01,bow=.022,step=.6)
side=Polygon([I,O,(14,.36),(14,8.3),(-1,8.3),(-1,8.1),(5.4,6)])
s.put(seven.difference(side),BLUE,'강 윗줄기',raw=True);s.put(seven.intersection(side),LEG,'접힌 강 아랫줄기',raw=True)
# 화면을 채우는 글자. 강 위에 선 획은 희고, 잠긴 획은 물빛이다
def line(txt,x,y,h,x2):
    gs=[A.scale(glyph(c)[0],1,1,origin=(0,0)) for c in txt];top_=min(g.bounds[1] for g in gs);k=h/max(g.bounds[3]-g.bounds[1] for g in gs)
    gap=.13;W=sum(g.bounds[2]-g.bounds[0] for g in gs)*k;nx=(x2-x-gap*(len(gs)-1))/W;cx=x;out=[]
    for g in gs:
        G=A.scale(g,k*nx,k,origin=(0,0));a=G.bounds;G=A.translate(G,cx-a[0],y-top_*k);cx+=a[2]-a[0]+gap
        out.append(snip(A.rotate(G,R.uniform(-.5,.5)),.03,.016,.8,.012))
    print(txt,'가로 배율',round(nx,2));return out
g1=line('강변',.28,.22,3.52,8.25);g2=line('책축제',.28,3.93,3.5,13.05)
# 강의 ㅇ 구멍을 넓혀 샘으로 만든다
gg=g1[0];hole=[Polygon(r) for p in polys(gg) for r in p.interiors];ho=max(hole,key=lambda q:q.area);hc=ho.centroid
pool=snip(A.scale(Point(hc.x,hc.y).buffer(1),1.02,.36),.03,.01,.5,.01);g1[0]=gg.difference(pool)
s.put(pool.buffer(.05),BLUE,'ㅇ 안의 물')
SUNK=[1,0,0,1,0]   # 강, 변, 책, 축, 제
for c,g,q in zip('강변책축제',g1+g2,SUNK):
    s.put(g.buffer(.012,join_style=2),'#FFD3E3',f'{c} 종이 속살',tol=.02,bow=.014)
    s.put(g,WHITE,f'오린 글자 {c}',raw=True,amp=.8)
    if q:s.put(g.intersection(seven),PALE,f'강에 잠긴 {c}',raw=True)
    print(c,[round(v,2) for v in g.bounds])
print('샘',pool.bounds)
s.word('일곱 번째',8.7,.76,.66,space=.2,edge=.005)
s.text(8.72,1.52,4,1.15,['2027년 5월 14일(금)부터','16일(일)까지','솔내시 강변공원, 무료'],22,WHITE)
exec(open(H+'/s1p.py').read())
