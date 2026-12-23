"""P10 옛 글자 카드 다섯을 만든 코드. python3 p10_old.py [day nun train letter dance]. 획은 모두 여기서 직접 그린 길이다."""
import sys,os,math;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from title_lib import face,path,write
from letter import spline
from shapely.geometry import LineString,Point,box,Polygon
from shapely.ops import unary_union as U
from shapely import affinity as A
def L(w,*p,cap=2,join=2):return LineString(p).buffer(w/2,cap_style=cap,join_style=join)
def ring(x,y,r,t):return Point(x,y).buffer(r,64).difference(Point(x,y).buffer(r-t,64))
def P(g,fill,x=''):return f'<path d="{path(g)}" fill="{fill}" fill-rule="evenodd" {x}/>'
def svg(b,d=''):return f'<svg class="art" viewBox="0 0 1366 1024"><defs>{d}</defs>{b}</svg>'

def day():
    """해례본의 점 홀자: ㅏ의 점은 사람 옆의 해, ㅜ의 점은 땅 밑의 해"""
    t=50;H=668;ink='#10233f'
    ha=U([L(t,(262,168),(372,168)),L(t,(150,268),(484,268)),ring(317,462,140,t)]);st=L(t,(590,120),(590,H))
    x0,x1=880,1200;ru=U([L(t,(x0,150),(x1-25,150),(x1-25,300),(x0+25,300),(x0+25,455),(x1,455))]);bar=L(t,(800,H-t/2),(1280,H-t/2))
    d='''<linearGradient id="s" x1="0" x2="1" y1="0" y2=".25"><stop offset="0" stop-color="#bfe6f2"/><stop offset=".42" stop-color="#f6e3b8"/><stop offset=".72" stop-color="#f59a77"/><stop offset="1" stop-color="#b9557f"/></linearGradient>
    <linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#2f7772"/><stop offset=".55" stop-color="#2c5a6d"/><stop offset="1" stop-color="#23294f"/></linearGradient>
    <radialGradient id="a"><stop offset="0" stop-color="#fffbe0"/><stop offset=".3" stop-color="#fff3b0" stop-opacity=".75"/><stop offset="1" stop-color="#fff3b0" stop-opacity="0"/></radialGradient>
    <radialGradient id="b"><stop offset="0" stop-color="#ff5a3c" stop-opacity=".95"/><stop offset=".35" stop-color="#ff4a3f" stop-opacity=".42"/><stop offset="1" stop-color="#ff4a3f" stop-opacity="0"/></radialGradient>'''
    b=f'<rect width="1366" height="1024" fill="url(#s)"/><rect y="{H}" width="1366" height="400" fill="url(#g)"/><circle cx="722" cy="394" r="260" fill="url(#a)"/><circle cx="722" cy="394" r="66" fill="#fffdf0"/><circle cx="1040" cy="800" r="270" fill="url(#b)" clip-path="url(#c)"/><circle cx="1040" cy="800" r="66" fill="#ff7a4d"/>'
    b+=P(U([ha,st]),ink)+P(U([ru,bar]),ink)
    T='언덕 천문대겨울 관측해가 사람 옆에 뜨고, 땅 밑으로 진다.12월 22일부터 2월 3일까지매일 해 지기 한 시간 전에 문을 엽니다'
    write('p-sun-dot-day','.a{position:absolute;color:#eaf6f2;font-family:"IBM Plex Sans KR"}.a b{font-weight:600}',svg(b,d+f'<clipPath id="c"><rect y="{H}" width="1366" height="400"/></clipPath>')+
     '<div class="a" style="left:150px;top:742px;font-size:44px;font-weight:600;line-height:1.36;letter-spacing:-.02em">해가 사람 옆에 뜨고,<br>땅 밑으로 진다.</div><div class="a" style="left:152px;top:900px;font-size:21px;line-height:1.6"><b>언덕 천문대 겨울 관측</b>, 12월 22일부터 2월 3일까지<br>매일 해 지기 한 시간 전에 문을 엽니다</div>',[face('IBM Plex Sans KR',600,T),face('IBM Plex Sans KR',400,T)])

def nun():
    """방점: 왼쪽 점의 수가 뜻을 가른다"""
    t=92;y0=70;r=50
    def n(x,w=462):
        h=t/2;return U([L(t,(x+h+18,y0),(x+h+18,y0+206),(x+w-10,y0+206)),L(t,(x,y0+338),(x+w,y0+338)),L(t,(x+w/2,y0+338),(x+w/2,y0+500)),L(t,(x+h+18,y0+500),(x+h+18,y0+700),(x+w-10,y0+700))])
    a,b=182,844;bg='#86c5f7';pk='#141b4d'
    s=f'<rect width="1366" height="1024" fill="{bg}"/>'+P(n(a),pk)+P(n(b),pk)
    for x,y,c in((98,y0+246,'#fff'),(98,y0+430,'#fff'),(746,y0+338,'#ff3b1f')):s+=f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
    T='내리는 눈보는 눈점 둘은 낮다가 높아지는 소리, 점 하나는 높은 소리.옛말 듣는 밤1월 8일 금요일 저녁 일곱 시언덕 도서관 다락방'
    write('p-two-dots-snow-eye','div{position:absolute;color:#141b4d;font-family:"Gothic A1";font-weight:700;letter-spacing:-.02em}',svg(s)+
     '<div style="left:182px;top:852px;font-size:34px;line-height:1.35">내리는 눈<br><span>점 둘, 낮다가 높아지는 소리</span></div><div style="left:844px;top:852px;font-size:34px;line-height:1.35">보는 눈<br><span>점 하나, 높은 소리</span></div><div style="left:182px;top:964px;font-size:19px;letter-spacing:0">옛말 듣는 밤, 1월 8일 금요일 저녁 일곱 시</div><div style="left:844px;top:964px;font-size:19px;letter-spacing:0">언덕 도서관 다락방</div>',[face('Gothic A1',700,T)])

def train():
    """풀어쓰기: 닿자와 홀자를 한 칸씩 풀면 낱말이 기차가 된다"""
    t=46;B=600;h=262;T0=B-h;red='#e0261c';x=66;s='';k=[];gap=30
    def put(w,g):
        nonlocal x;k.append((x,w,A.translate(U(g),x,0)));x+=w+gap
    e=t/2;Y=T0+e;Z=B-e
    put(150,[L(t,(e,T0),(e,Z),(150,Z))])
    put(150,[L(t,(0,Z),(150,Z))])
    put(140,[L(t,(0,Y),(140-e,Y),(140-e,(Y+Z)/2),(e,(Y+Z)/2),(e,Z),(140,Z))])
    put(t,[L(t,(e,T0),(e,B))]);put(150,[L(t,(e,T0),(e,Z),(150,Z))]);x+=26
    put(140,[L(t,(0,Y),(140-e,Y),(140-e,B))]);put(t,[L(t,(e,T0),(e,B))])
    put(172,[L(t,(50,T0-8),(122,T0-8)),L(t,(4,T0+74),(168,T0+74)),L(t,(86,T0+74),(86,T0+120),(10,B),join=2),L(t,(86,T0+120),(162,B))])
    put(104,[L(t,(e,T0),(e,B)),L(t,(e,(T0+B)/2),(104,(T0+B)/2))])
    q=1234/(k[-1][0]+k[-1][1]-66);k=[(66+(a-66)*q,w*q,A.translate(A.scale(g,q,q,origin=(0,B)),66*(1-q),0)) for a,w,g in k]
    cr='#ffe6c2';dk='#062f38';bg='#0d5f68'
    s=f'<rect width="1366" height="1024" fill="{bg}"/><path d="M0 500C200 330 360 330 560 440S900 330 1040 300S1290 330 1366 400V1024H0Z" fill="#0a4d57"/>'
    for i,(px,py,pr) in enumerate(((92,322,20),(110,284,28),(150,244,36),(212,214,46),(296,204,56),(396,210,62),(518,212,54),(640,196,44),(748,186,32),(836,192,22),(902,186,13))):s+=f'<circle cx="{px}" cy="{py}" r="{pr}" fill="{cr}"/>'
    base=B+62;v=box(0,base,1366,1024)
    for i in range(-1,7):
        c=-1+i*228;v=v.difference(U([Point(c,base+140).buffer(88,48),box(c-88,base+140,c+88,1024)]))
    s+=P(v,cr)+f'<path d="M0 930H1366V1024H0Z" fill="#ff5a36"/><rect y="{base-12}" width="1366" height="14" fill="{dk}"/>'
    for i,(a,w,g) in enumerate(k):
        s+=f'<rect x="{a-2:.0f}" y="{B+8}" width="{w+4:.0f}" height="16" fill="{dk}"/>'
        if i<len(k)-1:s+=f'<rect x="{a+w:.0f}" y="{B+13}" width="{k[i+1][0]-a-w:.0f}" height="6" fill="{dk}"/>'
        for c in ([a+w/2] if w<60 else [a+26,a+w-26]):s+=f'<circle cx="{c:.0f}" cy="{B+31}" r="19" fill="{dk}"/><circle cx="{c:.0f}" cy="{B+31}" r="8" fill="{cr}"/>'
        s+=P(g,'#ff5a36')
    T='역마다 서고, 역마다 한 칸씩 길어진다.산골에서 바다까지 네 시간하루 한 번, 아침 여덟 시 십 분느린 기차'
    write('p-unrolled-jamo-train','div{position:absolute;color:#ffe6c2;font-family:"Noto Sans KR"}',svg(s)+
     '<div style="left:66px;top:56px;font-size:46px;font-weight:800;letter-spacing:-.03em">역마다 서고, 역마다 한 칸씩 길어진다.</div><div style="left:66px;right:66px;bottom:30px;font-size:22px;font-weight:800;display:flex;justify-content:space-between;color:#062f38"><span>산골에서 바다까지 네 시간</span><span>하루 한 번, 아침 여덟 시 십 분</span></div>',[face('Noto Sans KR',800,T),face('Noto Sans KR',500,T)])

def dance():
    """사진식자의 렌즈: 원판 하나를 좁히고 넓히고 눕혀 세 번 찍는다"""
    t=62;g=U([Point(0,-640).buffer(56,48),L(t,(-210,-520),(210,-520)),L(t,(0,-520),(0,-470),(-190,-318)),L(t,(0,-470),(190,-318)),L(t,(-262,-246),(262,-246)),L(t,(0,-246),(0,-150)),
        box(-190,-170,190,37).difference(box(-190+t,-170+t,190-t,37-t))])
    s='<rect width="1366" height="1024" fill="#eef0f4"/><g style="isolation:isolate">'
    for kx,ky,sh,cx,c in((1.0,1.08,-24,560,'#ffcf00'),(1.0,1.08,24,806,'#18b4ea'),(.8,1.2,0,683,'#ff4f8b')):
        q=A.scale(g,kx,ky,origin=(0,0));q=A.affine_transform(q,[1,math.tan(math.radians(-sh)),0,1,0,0]);q=A.translate(q,cx,900)
        s+=P(q,c,'style="mix-blend-mode:multiply"')
    s+='</g>';T='몸 하나로 셋이 춘다현대무용 신작봄까지 매주 토요일 다섯 시강변 소극장춤'
    write('p-one-plate-three-dancers','div{position:absolute;color:#1b1e6b;font-family:"Gowun Dodum"}',svg(s)+
     '<div style="left:64px;top:56px;font-size:38px">몸 하나로</div><div style="right:64px;top:56px;font-size:38px">셋이 춘다</div><div style="left:64px;bottom:52px;font-size:22px">현대무용 신작, 강변 소극장</div><div style="right:64px;bottom:52px;font-size:22px">봄까지 매주 토요일 다섯 시</div>',[face('Gowun Dodum',400,T)])
def nib(p,k=1,ang=-48,f=.56,n=26):
    """납작한 붓 자리를 따라 그은 면. 점은 (x,y,굵기)"""
    o=[]
    for x,y,w in spline(p,n):
        w=max(w,1.2);o.append(A.rotate(A.scale(Point(x,y).buffer(w/2,20),1,f),ang))
    return U([o[i].union(o[i+1]).convex_hull for i in range(len(o)-1)])
# 흘림 뼈대: 기둥(ㅣ)은 모두 x=62에 걸린다
SY={'눈':[[(-62,2,10),(-52,8,27),(-52,34,18),(-46,56,15),(-28,60,17),(10,46,19),(40,28,8)],[(-92,108,8),(-82,110,24),(-40,103,15),(20,92,15),(66,84,22),(86,88,26),(94,98,7)],[(4,98,14),(8,112,24),(6,136,20),(-6,160,11),(-26,180,5),(-44,190,6),(-48,200,20),(-46,222,17),(-34,234,15),(-12,234,18),(26,220,22),(66,198,5)]],
 '오':[[(8,0,6),(-14,6,18),(-32,26,21),(-26,50,17),(-4,56,15),(16,40,19),(18,18,17),(4,4,9),(-8,4,5)],[(2,54,10),(6,70,22),(4,88,17),(0,106,10)],[(-94,120,8),(-84,122,25),(-40,114,15),(20,103,15),(66,95,22),(86,99,27),(94,109,7)]],
 '면':[[(-76,26,10),(-66,34,25),(-64,58,18),(-66,86,9)],[(-66,38,9),(-36,28,16),(-14,26,22),(-10,38,19),(-15,60,14),(-20,74,9)],[(-66,86,8),(-44,84,17),(-18,76,11)],[(-6,46,6),(18,41,18),(58,30,9)],[(-10,72,6),(16,68,18),(58,56,9)],[(36,-36,6),(53,-30,25),(63,-10,26),(61,50,21),(61,96,22),(54,124,13),(30,142,6),(0,150,4),(-20,154,6),(-26,164,19),(-24,184,16),(-10,196,17),(20,192,21),(52,176,17),(82,158,4)]],
 '너':[[(-88,22,8),(-77,31,27),(-79,64,18),(-73,92,15),(-54,99,17),(-22,86,20),(10,64,6)],[(-30,30,7),(-12,34,21),(20,24,15),(60,8,8)],[(34,-36,6),(52,-31,26),(63,-12,27),(61,70,21),(62,130,23),(59,172,18),(53,196,9)]],
 '라':[[(-80,32,8),(-66,30,19),(-34,20,18),(-14,22,23),(-22,40,15),(-46,60,10),(-60,68,10),(-40,68,16),(-18,68,21),(-26,86,14),(-52,108,13),(-64,124,18),(-50,136,17),(-20,128,19),(14,108,14),(34,92,4)],[(34,-42,6),(52,-37,28),(63,-16,28),(61,80,22),(61,160,24),(59,220,24),(52,272,16),(38,312,7),(22,336,2)],[(62,84,6),(82,80,17),(104,90,25),(114,102,6)]]}
def letter():
    """궁체 흘림의 이치: 기둥이 한 축에 서고, 글자 높이는 저마다 다르다"""
    s='<rect width="1366" height="1024" fill="#ff7f6b"/>'
    def col(x,y,k,L):
        g=[]
        for c,dy in L:
            g+=[A.affine_transform(nib(p),[k,0,0,k,x-62*k,y]) for p in SY[c]];y+=dy*k
        return U(g)
    s+=P(U([col(1120,70,1.24,(('눈',258),('오',166),('면',0))),col(700,70,1.24,(('오',168),('너',250),('라',0)))]),'#3a0a2e')
    T='손으로 쓴 편지 쉰 통을 읽는 밤일월 이십이일 금요일 저녁 여덟 시골목 끝 우체국 이층'
    write('p-letter-one-axis','div{position:absolute;color:#3a0a2e;font-family:"Hahmlet";font-weight:500;writing-mode:vertical-rl}',svg(s)+
     '<div style="left:150px;top:110px;font-size:27px;line-height:1.9">손으로 쓴 편지 쉰 통을 읽는 밤<br>일월 이십이일 금요일 저녁 여덟 시<br>골목 끝 우체국 이층</div>',[face('Hahmlet',500,T)])
if __name__=='__main__':
    for f in sys.argv[1:] or ['day','nun','train','letter','dance']:globals()[f]()
