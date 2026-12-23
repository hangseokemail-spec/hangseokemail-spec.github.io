import sys,os,random;H=os.path.dirname(os.path.abspath(__file__));T=H+'/../../teams/P/tools';sys.path.insert(0,T)
from letter import *
R,Y,GR,B,W_,K,PK='#d81e2c','#ffc61a','#0b7a4b','#1746a8','#fff8e6','#16110f','#ff7fa8'
sv=['<rect width="1366" height="1024" fill="#0a5f58"/>'];ad=sv.append
rect=lambda x,y,w,h,f,r=0,s='':ad(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" {s}/>')
cir=lambda x,y,r,f:ad(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{f}"/>')
# 1. 바깥띠: 붉은 바탕에 연꽃잎이 줄지어 선다. 네 변이 모서리에서 만나게 개수를 맞춘다
rect(0,0,1366,1024,R);rect(58,58,1250,908,Y);rect(66,66,1234,892,K)
def petal(x,y,a,s=1):
    g=f'<g transform="translate({x:.1f} {y:.1f}) rotate({a}) scale({s})">'
    g+=f'<path d="M-25 24C-27 0 -12 -14 0 -24C12 -14 27 0 25 24Z" fill="{W_}"/><path d="M-17 24C-19 4 -8 -6 0 -14C8 -6 19 4 17 24Z" fill="{PK}"/><path d="M-9 24C-10 11 -4 5 0 0C4 5 10 11 9 24Z" fill="{R}"/></g>';ad(g)
n=22;st=(1366-116)/n
for i in range(n):petal(58+st*(i+.5),32,0);petal(58+st*(i+.5),992,180)
m=16;sy=(1024-116)/m
for i in range(m):petal(32,58+sy*(i+.5),270);petal(1334,58+sy*(i+.5),90)
for x in(29,1337):
    for y in(29,995):cir(x,y,25,Y);cir(x,y,17,B);cir(x,y,7,W_)
# 2. 가운뎃띠: 색 네 가지 빗금
def bar(x0,y0,x1,y1,w,cols,u):
    L=math.hypot(x1-x0,y1-y0);n=round(L/u/len(cols))*len(cols);u=L/n;a=math.degrees(math.atan2(y1-y0,x1-x0));h=w/2
    ad(f'<g transform="translate({x0} {y0}) rotate({a:.0f})">'+''.join(f'<path d="M{i*u:.1f} {-h}l{h} {h}l{-h} {h}h{u:.1f}l{h} {-h}l{-h} {-h}Z" fill="{cols[i%len(cols)]}"/>' for i in range(n))+'</g>')
rect(76,76,1214,872,W_);cs=[B,W_,R,Y]
for q in((90,90,1276,90),(1276,90,1276,934),(1276,934,90,934),(90,934,90,90)):bar(*q,26,cs,22)
rect(106,106,1154,812,K);rect(112,112,1142,800,GR);rect(124,124,1118,776,'none',0,f'stroke="{Y}" stroke-width="4"')
# 3. 잎 덩굴: 어두운 획, 밝은 획, 흰 빛줄 세 번 긋기
def ln(p,w,n=9):return silk([(x,y,w*k) for x,y,k in p],n)
def leaf(p,w,cs,mx=683,my=None):
    g=ln(p,w);hl=ln([(x-w*.12,y-w*.16,k*.34) for x,y,k in p[:-1]],w)
    for f in([lambda q:q,lambda q:A.scale(q,-1,1,origin=(mx,0))]):
        q=f(g);ad(path(q.buffer(3.4),K,.2)+path(q,cs[0],.15)+path(f(ln([(x-w*.05,y-w*.08,k*.62) for x,y,k in p],w)),cs[1],.15)+path(f(hl),W_,.15))
for flip in(0,1):
    v=lambda y:1024-y if flip else y
    P=lambda q:[(x,v(y),k) for x,y,k in q]
    leaf(P([(560,176,.3),(470,160,.9),(380,186,1.3),(300,226,1.1),(238,210,.8),(236,164,.9),(280,156,.7),(296,182,.3)]),24,(R,'#ff5a3c'))
    leaf(P([(300,226,.3),(232,262,1.1),(180,250,1.2),(158,204,1),(180,162,.7),(208,176,.3)]),24,(B,'#3f86e8'))
    if not flip:leaf(P([(420,172,.3),(436,206,1),(486,218,1.2),(536,204,.7),(544,184,.3)]),20,(Y,'#ffe27a'))
# 4. 꽃
def rose(x,y,r,c1,c2,c3):
    for v in(16,-16,164,196):
        a=math.radians(v);ad(f'<ellipse cx="{x+r*1.5*math.cos(a):.1f}" cy="{y-r*1.5*math.sin(a):.1f}" rx="{r*.72:.0f}" ry="{r*.27:.0f}" transform="rotate({-math.degrees(a):.0f} {x+r*1.5*math.cos(a):.1f} {y-r*1.5*math.sin(a):.1f})" fill="#7ed36b" stroke="{K}" stroke-width="3"/>')
    for q,n,c in((1,7,c1),(.72,6,c2),(.44,5,c3)):
        for k in range(n):
            a=2*math.pi*k/n+q*2;ad(f'<circle cx="{x+r*q*.62*math.cos(a):.1f}" cy="{y+r*q*.62*math.sin(a):.1f}" r="{r*q*.46:.1f}" fill="{c}"'+(f' stroke="{K}" stroke-width="3" paint-order="stroke"' if q==1 else '')+'/>')
        cir(x,y,r*q*.6,c)
    cir(x,y,r*.16,Y)
for y,r in((168,50),(866,38)):rose(683,y,r,'#c4162c','#ff4f6d','#ffb3c4')
# 5. 글자: 두 줄. 붉은 얼굴, 흰 테, 검은 테, 노란 옆면, 파란 그늘
# 기둥(ㅣ ㅏ)이 닿소리와 붙지 않게 벌리고, 눌린 속공간은 세로로 키운다
def loose(c,q):
    ps=polys(q);o=[]
    x0,_,x1,_=q.bounds
    for p in ps:
        a,b,e,d=p.bounds
        if c in '사히' and a>x0+(x1-x0)*.45 and d-b>(q.bounds[3]-q.bounds[1])*.8:p=A.translate(p,{'사':22,'히':18}[c],0)
        if p.interiors:p=Polygon(p.exterior,[A.scale(Polygon(h),1,{'무':1.9,'오':1.5}.get(c,1)).exterior for h in p.interiors])
        o.append(p)
    return U(o)
def word(t,size,y,top,bot,tr=0):
    f=font('Black Han Sans','400',t,size,tr);wd=f[-1][2]+f[-1][3];g=U([A.translate(loose(c,q),683-wd/2+({'무':-24,'사':-22,'히':8}.get(c,0)),y) for c,q,x,a in f])
    s=sweep(g.buffer(9),0,30)
    o=path(sweep(g.buffer(9),0,52).buffer(5),K,.15)+path(sweep(g.buffer(9),0,48),B,.15)+path(s.buffer(3.5),K,.15)+path(s,Y,.15)+path(g.buffer(12.5),K,.15)+path(g.buffer(9),W_,.15)+path(g.buffer(1.5),K,.12)
    x0,y0,x1,y1=g.bounds;mid=(y0+y1)/2
    up=g.intersection(Polygon([(0,0),(1366,0),(1366,mid),(0,mid)]))
    o+=path(g,bot,.12)+path(up,top,.12)
    e=g.buffer(-5);e=e.difference(A.translate(e,5,5)).buffer(-.7).buffer(.7);o+=path(U([p for p in polys(e) if p.area>60]),W_,.1)
    return o
ad(word('오늘도',256,462,'#ff4a3a','#c9122a',22));ad(word('무사히',256,746,'#ff4a3a','#c9122a',14))
# 양옆 새: 붓 세 번으로 꺾은 제비
def bird(s):
    X=lambda x:683+s*(218+(x-215)*1.22-683);f=lambda p,w:ln([(X(x),512+(y-512)*1.22,k) for x,y,k in p],w*1.22)
    body=f([(262,470,.3),(238,492,1.2),(200,520,1.5),(168,560,.5)],30);w1=f([(226,492,.9),(196,440,1.1),(150,404,.15)],26);w2=f([(222,508,.9),(270,556,1),(282,620,.15)],26);t=U([f([(176,548,.6),(148,590,.15)],16),f([(182,552,.6),(172,606,.15)],16)])
    a=U([body,w1,w2,t]);ad(path(a.buffer(4.5),W_,.15)+path(a,'#14306e',.12)+path(f([(246,492,.5),(216,518,1),(190,540,.4)],15),W_,.12)+path(f([(262,470,.6),(252,478,.9)],14),R,.12)+path(f([(214,486,.4),(192,450,.6),(164,420,.2)],10),'#6fb4ff',.12))
bird(1);bird(-1)
open(H+'/demo.html','w').write(page(''.join(sv),title='오늘도 무사히',bg=R))
