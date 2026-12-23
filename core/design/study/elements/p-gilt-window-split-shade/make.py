import sys,os,subprocess,random;H=os.path.dirname(os.path.abspath(__file__));T=H+'/../../teams/P/tools';sys.path.insert(0,T)
from letter import *
random.seed(4)
def put(name,w,t,size,cx,y,track=0,fat=0,r=None):
    f=font(name,w,t,size,track);W=f[-1][2]+f[-1][3];o=[]
    for c,g,x,a in f:
        if g.is_empty:continue
        g=A.translate(g.buffer(fat,join_style=2,mitre_limit=2),cx-W/2,y)
        o.append(arc(g,cx,r,y) if r else g)
    return o
top=put('Song Myung','400','밤섬시계',292,694,420,20,.6,2300)
band=put('Song Myung','400','태엽시계고칩니다',66,683,0,20)
sh=lambda t:'#%02x%02x%02x'%tuple(round(a+(b-a)*t) for a,b in zip((120,22,20),(236,96,66)))
svg='''<defs>
<linearGradient id="gold" gradientUnits="userSpaceOnUse" x1="0" y1="150" x2="120" y2="520"><stop offset="0" stop-color="#fff3bf"/><stop offset=".22" stop-color="#f0c358"/><stop offset=".45" stop-color="#c18a2a"/><stop offset=".6" stop-color="#ffe9a0"/><stop offset=".8" stop-color="#d39b35"/><stop offset="1" stop-color="#f7d880"/></linearGradient>
<linearGradient id="matte" gradientUnits="userSpaceOnUse" x1="0" y1="190" x2="0" y2="500"><stop offset="0" stop-color="#e9b84e"/><stop offset="1" stop-color="#b87a22"/></linearGradient>
<linearGradient id="sheen" gradientUnits="userSpaceOnUse" x1="0" y1="120" x2="1366" y2="560"><stop offset=".06" stop-color="#fffbe0" stop-opacity="0"/><stop offset=".17" stop-color="#fffbe0" stop-opacity=".75"/><stop offset=".2" stop-color="#fffbe0" stop-opacity=".1"/><stop offset=".42" stop-color="#7a430c" stop-opacity=".35"/><stop offset=".55" stop-color="#fffbe0" stop-opacity="0"/><stop offset=".66" stop-color="#fffbe0" stop-opacity=".8"/><stop offset=".7" stop-color="#fffbe0" stop-opacity=".05"/><stop offset="1" stop-color="#7a430c" stop-opacity=".3"/></linearGradient><linearGradient id="g2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe9a0"/><stop offset=".5" stop-color="#d9a441"/><stop offset="1" stop-color="#f3cf72"/></linearGradient>
<radialGradient id="lamp" cx="1090" cy="650" r="620" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#d88a3c"/><stop offset=".3" stop-color="#7c4420"/><stop offset=".7" stop-color="#2c1a14"/><stop offset="1" stop-color="#101318"/></radialGradient>
<linearGradient id="dusk" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7fa6bd" stop-opacity=".34"/><stop offset=".4" stop-color="#55748a" stop-opacity=".12"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>
<filter id="leaf" x="0" y="0" width="1" height="1"><feTurbulence type="fractalNoise" baseFrequency=".009 .016" numOctaves="4" seed="8"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 .95  0 0 0 0 .72  2 0 0 0 -.86"/><feComposite in2="SourceGraphic" operator="in"/></filter>
<filter id="b9"><feGaussianBlur stdDeviation="6"/></filter><filter id="b20" x="-.5" width="2" y="-.5" height="2"><feGaussianBlur stdDeviation="22"/></filter></defs>
<rect width="1366" height="1024" fill="url(#lamp)"/>'''
# 유리 안쪽: 벽에 걸린 시계들(흐리게)
def clock(x,y,r,h,m,rim,face):
    o=f'<circle cx="{x}" cy="{y}" r="{r}" fill="{rim}"/><circle cx="{x}" cy="{y}" r="{r*.84:.0f}" fill="{face}"/>'
    for k in range(12):
        a=k*math.pi/6;o+=f'<line x1="{x+r*.7*math.sin(a):.0f}" y1="{y-r*.7*math.cos(a):.0f}" x2="{x+r*.78*math.sin(a):.0f}" y2="{y-r*.78*math.cos(a):.0f}" stroke="#2a1b12" stroke-width="{r*.05:.0f}"/>'
    for a,l,w in((math.radians(h*30+m/2),.45,.075),(math.radians(m*6),.66,.05)):o+=f'<line x1="{x}" y1="{y}" x2="{x+r*l*math.sin(a):.0f}" y2="{y-r*l*math.cos(a):.0f}" stroke="#20140d" stroke-width="{r*w:.0f}" stroke-linecap="round"/>'
    return o
svg+='<g filter="url(#b9)" opacity=".62"><rect x="0" y="905" width="1366" height="120" fill="#2b170d"/><rect x="0" y="898" width="1366" height="12" fill="#8a532a"/>'
svg+=clock(1130,690,128,10,9,'#5e3216','#f3d9a6')+clock(905,612,62,4,40,'#31495a','#e2c794')+clock(745,722,86,7,24,'#7d4a20','#cfa870')+clock(268,650,104,1,50,'#3c2415','#a8845a')+clock(478,628,56,8,5,'#5a3a22','#94714b')+clock(98,770,64,11,30,'#27333c','#7f6447')
for x,h in((560,150),(690,70),(960,96)):svg+=f'<rect x="{x}" y="{898-h}" width="{h*.62:.0f}" height="{h}" rx="{h*.3:.0f}" fill="#4a2912"/><circle cx="{x+h*.31:.0f}" cy="{898-h*.62:.0f}" r="{h*.23:.0f}" fill="#d9b27a"/>'
svg+='</g><rect width="1366" height="1024" fill="url(#dusk)"/>'
g=U(top)
svg+=path(A.translate(g,30,66),'#000',.4,filter='url(#b9)',opacity='.4')
# 떨어진 옆면: 글자와 5만큼 유리를 비워 두고 옆면만 띄운다(틈으로 가게 안이 보인다)
gap=g.buffer(4.6);side=sweep(gap,-15,15).difference(gap)
lo=side.intersection(sweep(gap,-.01,15).union(A.translate(gap,-15,15)))
svg+=path(side,'#e8573a',.12)+path(side.difference(sweep(gap,-15,0)).buffer(-.2),'#a92f22',.12)
for x in top:svg+=path(x,'url(#gold)',.1)+path(x.buffer(-3),'#5a3410',.1)+path(x.buffer(-3.9),'url(#matte)',.1)
svg+=path(g.buffer(-3.9),'url(#sheen)',.12)
# 활 모양 겹줄 테와 모서리 장식
def ln(p,w):return silk([(x,y,w*k) for x,y,k in p],10)
o=[]
for s in(1,-1):
    X=lambda x:683+s*x;Y=26
    o+=[ln([(X(x),y+Y,k) for x,y,k in q],7) for q in(
      [(92,560,.4),(200,566,1),(330,540,1.6),(430,560,1.1),(470,606,.9),(436,640,1.2),(396,622,1.2),(410,594,.5)],
      [(330,540,.4),(400,512,1.2),(480,520,1.7),(540,560,1.2),(556,612,.7),(530,640,.5)],
      [(200,566,.4),(250,590,1.2),(300,588,1.2),(322,566,.4)])]
    o+=[Point(X(74),585).buffer(6),Point(X(536),678).buffer(6)]
o.append(Polygon([(683-46,585),(683,570),(683+46,585),(683,600)]))
orn=U(o);svg+=path(A.translate(orn,-4,5),'#12090a',.15)+path(orn,'#e9bd57',.12)
# 아랫줄: 흰 붓글씨 한 줄, 양옆 작은 말
b=put('Song Myung','400','태엽 시계 고칩니다',84,683,808,10,.7);b=U(b)
svg+=path(A.translate(b,-5,6),'#0b1116',.15)+path(b,'#eef3ee',.1)
b2=U(put('Song Myung','400','괘종 손목 탁상',40,683,880,12,.2));svg+=path(A.translate(b2,-2,3),'#0b1116',.1)+path(b2,'url(#g2)',.08)
# 유리에 비친 저녁 하늘
svg+='<g fill="#cfe6f2"><path d="M0 0H330L0 610Z" opacity=".05"/><path d="M420 0H560L120 1024H-20Z" opacity=".045"/><path d="M1366 380V700L1190 1024H1010Z" opacity=".04"/></g>'
open(H+'/demo.html','w').write(page(svg,title='밤섬시계 유리창',bg='#101318'))
