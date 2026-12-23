import math,random
random.seed(7)
# 오른쪽 그림: 위에서 내려다본 언 호수. 큰 어둠이 먼저, 스케이트 타는 사람이 나중.
W,H=820,1024
def blob(cx,cy,rx,ry,n=44,j=.09,seed=1):
    r=random.Random(seed);P=[]
    ph=[r.uniform(0,6.28) for _ in range(5)]
    for i in range(n):
        t=i/n*2*math.pi
        k=1+sum(j/(q+1)*math.sin((q+2)*t+ph[q]) for q in range(5))*1.7
        P.append((cx+rx*k*math.cos(t),cy+ry*k*math.sin(t)))
    return P
def smooth(P,close=True):
    n=len(P);s=f'M{P[0][0]:.0f} {P[0][1]:.0f}'
    for i in range(n if close else n-1):
        g=lambda k:P[k%n] if close else P[max(0,min(n-1,k))]
        a,b,c,d=g(i-1),g(i),g(i+1),g(i+2)
        s+=f'C{b[0]+(c[0]-a[0])/6:.1f} {b[1]+(c[1]-a[1])/6:.1f} {c[0]-(d[0]-b[0])/6:.1f} {c[1]-(d[1]-b[1])/6:.1f} {c[0]:.1f} {c[1]:.1f}'
    return s+('Z' if close else '')
lake=blob(415,640,335,290,seed=11)
def inside(x,y,P):
    c=False;j=len(P)-1
    for i in range(len(P)):
        xi,yi=P[i];xj,yj=P[j]
        if (yi>y)!=(yj>y) and x<(xj-xi)*(y-yi)/(yj-yi)+xi:c=not c
        j=i
    return c
def scale(P,k,cx=415,cy=640): return [(cx+(x-cx)*k,cy+(y-cy)*k) for x,y in P]
big=scale(lake,1.09)
# 나무
T=[]
R=random.Random(5);tries=0;pts=[]
while len(pts)<330 and tries<30000:
    tries+=1;x=R.uniform(-10,W+10);y=R.uniform(-10,H+20)
    if inside(x,y,big):continue
    if y<300 and x<640: continue
    den=.5+.5*math.sin(x/90+2)*math.cos(y/70)
    if R.random()>den**1.5+.08:continue
    r=R.uniform(6,15)
    if any((x-a)**2+(y-b)**2<((r+c)*.72)**2 for a,b,c in pts):continue
    pts.append((x,y,r))
for x,y,r in sorted(pts,key=lambda p:p[1]):
    n=9;o=''
    rot=R.uniform(0,1)
    for i in range(n*2):
        t=rot+i/(n*2)*2*math.pi;q=r if i%2==0 else r*.55
        o+=f'{x+q*math.cos(t):.1f},{y+q*math.sin(t):.1f} '
    sh=f'<path d="M{x-r*.5:.1f} {y-r*.4:.1f}L{x+r*2.7:.1f} {y+r*1.75:.1f}L{x+r*.5:.1f} {y+r*.6:.1f}Z" fill="#6d86a3" opacity=".34"/>'
    c=R.choice(['#24393a','#2b4442','#1f3134','#35504b'])
    T.append(sh+f'<polygon points="{o}" fill="{c}"/><circle cx="{x-r*.2:.1f}" cy="{y-r*.25:.1f}" r="{r*.42:.1f}" fill="#dfe9ee" opacity=".72"/>')
# 금
cr=''
C=random.Random(21)
for _ in range(13):
    x=C.uniform(150,680);y=C.uniform(420,860);a=C.uniform(0,6.28);p=[(x,y)]
    for _ in range(C.randint(4,9)):
        a+=C.uniform(-.55,.55);x+=math.cos(a)*C.uniform(18,46);y+=math.sin(a)*C.uniform(18,46);p.append((x,y))
    cr+='<path d="M'+'L'.join(f'{q[0]:.0f} {q[1]:.0f}' for q in p)+f'" fill="none" stroke="#9fc3cf" stroke-width="{C.uniform(.6,1.7):.1f}" opacity="{C.uniform(.18,.42):.2f}"/>'
# 값: 11월 넷째 주부터 열두 주 얼음 두께(cm), 지어낸 예
V=[2,3,5,4,7,9,12,11,15,18,20,23]
X=lambda i:165+i*43.5
Y=lambda v:800-v*12.6
tr=[(X(i),Y(v)) for i,v in enumerate(V)]
ex,ey=tr[-1]
sk=f'''<g transform="translate({ex+17:.0f} {ey-15:.0f}) scale(1.25)"><path d="M3 4L46 33L38 41Z" fill="#010609" opacity=".6"/><path d="M-4 6Q-9 10 -13 13M4 8Q8 12 14 13" stroke="#f3e3d3" stroke-width="3" stroke-linecap="round" fill="none"/><path d="M-8 1Q-15 -1 -20 -8M8 -1Q15 -2 19 6" stroke="#e8492d" stroke-width="4" stroke-linecap="round" fill="none"/><ellipse rx="9.5" ry="6.6" transform="rotate(-24)" fill="#e8492d"/><circle cx="1.5" cy="-3" r="4.8" fill="#fff4e6"/><circle cx="2.6" cy="-4" r="3" fill="#23333c"/></g>'''
tick=''.join(f'<text x="{X(i):.0f}" y="838" text-anchor="middle">{t}</text>' for i,t in [])
art=f'''<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}"><defs>
<radialGradient id="lk" cx=".42" cy=".4" r=".75"><stop offset="0" stop-color="#16384a"/><stop offset=".6" stop-color="#0c2433"/><stop offset="1" stop-color="#071722"/></radialGradient>
<filter id="sn" x="0" y="0" width="1" height="1"><feTurbulence type="fractalNoise" baseFrequency=".009 .013" numOctaves="4" seed="3"/><feDiffuseLighting surfaceScale="9" lighting-color="#fff"><feDistantLight azimuth="225" elevation="56"/></feDiffuseLighting></filter>
<filter id="ic" x="0" y="0" width="1" height="1"><feTurbulence type="fractalNoise" baseFrequency=".006 .012" numOctaves="5" seed="8"/><feColorMatrix values="0 0 0 0 .62  0 0 0 0 .78  0 0 0 0 .84  1.7 0 0 0 -.78"/></filter>
<filter id="b"><feGaussianBlur stdDeviation="9"/></filter><clipPath id="lc"><path d="{smooth(lake)}"/></clipPath></defs>
<rect width="{W}" height="{H}" fill="#e6edf2"/><rect width="{W}" height="{H}" filter="url(#sn)" opacity=".5" style="mix-blend-mode:multiply"/>
<path d="{smooth(scale(lake,1.035))}" fill="#8fa9bf" opacity=".55" filter="url(#b)"/>
<path d="{smooth(scale(lake,1.012))}" fill="#f7fafb"/><path d="{smooth(lake)}" fill="url(#lk)"/>
<g clip-path="url(#lc)"><rect width="{W}" height="{H}" filter="url(#ic)" opacity=".5"/>{cr}<path d="{smooth(lake)}" fill="none" stroke="#cfe2ea" stroke-width="10" opacity=".28"/></g>
{''.join(T)}
<path d="{smooth(tr,False)}" fill="none" stroke="#fff" stroke-width="7" opacity=".14" stroke-linecap="round"/><path d="{smooth(tr,False)}" fill="none" stroke="#f4fafc" stroke-width="2.6" stroke-linecap="round"/>
{sk}
<g fill="#a9c4d0" font-size="14" font-weight="500">{tick}</g>
<text x="{X(0)+2:.0f}" y="{Y(2)+30:.0f}" fill="#dcebf1" font-size="17" font-weight="600">2cm</text><text x="{X(0)+2:.0f}" y="{Y(2)+50:.0f}" fill="#a9c4d0" font-size="14">11월 마지막 주</text>
<text x="{ex-22:.0f}" y="{ey-30:.0f}" fill="#fff" font-size="34" font-weight="750" text-anchor="end">23cm</text><text x="{ex-23:.0f}" y="{ey-6:.0f}" fill="#a9c4d0" font-size="14" text-anchor="end">2월 둘째 주</text></svg>'''
# 왼쪽 도해: 원작 넷의 큰 덩어리와 작은 답
def fr(name,note,big,small,ar,extra=''):
    w=218;h=round(w/ar)
    return f'''<figure><svg viewBox="0 0 {w} {h}" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="#dcd8cf"/>{big(w,h)}<rect x="{small[0]*w/100:.1f}" y="{small[1]*h/100:.1f}" width="{small[2]*w/100:.1f}" height="{small[3]*h/100:.1f}" fill="#d8432a"/></svg><figcaption><b>{name}</b>{note}</figcaption></figure>'''
def dots(w,h,n=170,seed=2,c='#77736b'):
    r=random.Random(seed);return ''.join(f'<path d="M{r.uniform(0,w):.0f} {r.uniform(0,h):.0f}l{r.uniform(5,11):.0f} -{r.uniform(1,3):.0f}" stroke="{c}" stroke-width="2"/>' for _ in range(n))
A=[fr('고래와 북극곰','폭 53 안의 폭 4',lambda w,h:f'<ellipse cx="{.51*w}" cy="{.45*h}" rx="{.265*w}" ry="{.115*h}" fill="#4a4842"/>',(43,34,4,10),1.5),
 fr('물고기 떼와 바닷새','화면 가득 속의 폭 19',lambda w,h:dots(w,h),(42,62,19,19),1.5),
 fr('다시마와 문어 눈','어두운 넓이 82 속의 폭 10',lambda w,h:f'<rect width="{w}" height="{h}" fill="#4a4842"/><path d="M{.12*w} {h}Q{.3*w} {.3*h} {.6*w} {.12*h}T{w} {.3*h}V{h}Z" fill="#6b685f"/>',(33,36,10,8),1.5),
 fr('앞방과 할머니','문틀 너머 폭 7',lambda w,h:f'<rect width="{.36*w}" height="{h*.86}" fill="#4a4842"/><rect x="{.39*w}" y="{.17*h}" width="{.2*w}" height="{.65*h}" fill="#f3f0e9" stroke="#4a4842" stroke-width="4"/><path d="M{.66*w} {.55*h}H{.86*w}V{h}H{.6*w}Z" fill="#6b685f"/><rect x="{.87*w}" width="{.13*w}" height="{h}" fill="#4a4842"/>',(45,38,7,33),1.5)]
html=f'''<!doctype html><html lang="ko"><meta charset="utf-8"><title>큰 덩어리 먼저, 작은 답은 나중</title><style>
*{{margin:0;box-sizing:border-box}}body{{width:1366px;height:1024px;overflow:hidden;font-family:Pretendard,"Noto Sans KR","Noto Sans CJK KR",sans-serif;background:#f3f0e9;color:#22211e;display:grid;grid-template-columns:546px 820px;word-break:keep-all}}
.l{{padding:54px 40px 0 48px}}h1{{font-size:33px;line-height:1.26;font-weight:750;letter-spacing:-.6px}}.l>p{{font-size:17px;line-height:1.62;margin-top:14px;color:#4b4841}}
.g{{display:grid;grid-template-columns:218px 218px;gap:32px 22px;margin-top:34px}}figure svg{{display:block}}figcaption{{font-size:14px;color:#5b574f;margin-top:8px}}figcaption b{{display:block;color:#22211e;font-size:16px}}
.r{{margin-top:42px;border-top:2px solid #22211e}}.r div{{display:grid;grid-template-columns:92px 1fr;padding:14px 0;border-bottom:1px solid #cdc8bc;font-size:15.5px;line-height:1.5}}.r b{{font-weight:700}}
.p{{position:relative}}.p h2{{position:absolute;left:48px;top:52px;font-size:46px;line-height:1.2;font-weight:800;letter-spacing:-1.3px;color:#12262f}}.p .s{{position:absolute;left:50px;top:176px;font-size:18px;line-height:1.55;color:#2f4753;font-weight:500}}.p .f{{position:absolute;right:26px;bottom:18px;font-size:13px;color:#24414d;background:#eaf0f4;padding:3px 9px}}svg{{display:block}}svg text{{font-family:inherit}}</style>
<section class="l"><h1>큰 덩어리가 먼저,<br>작은 답은 나중에 보인다</h1><p>처음 1초는 덩어리 하나로 붙들고, 폭 4~25%의 작은 답을 그 안에 숨긴다. 찾은 사람은 그림을 한 번 더 본다.</p>
<div class="g">{''.join(A)}</div>
<div class="r"><div><b>큰 덩어리</b><span>폭 50% 넘게. 색은 한 계열, 이름을 바로 댈 수 있는 것</span></div><div><b>작은 답</b><span>폭 4~25%. 바탕에 없는 색은 여기 한 번만</span></div><div><b>자리</b><span>큰 덩어리 안이나 가장자리. 제목에서 가장 먼 쪽</span></div><div><b>덧붙임</b><span>작은 답이 자료의 끝점을 맡으면 그림이 곧 차트다</span></div></div></section>
<section class="p">{art}<h2>호수는 이 사람을<br>태울 만큼 얼었다</h2><p class="s">스케이트 자국이 열두 주 동안의 얼음 두께다</p><p class="f">지어낸 예</p></section></html>'''
open('demo.html','w').write(html)
