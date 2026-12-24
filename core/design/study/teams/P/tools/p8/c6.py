import subprocess,base64,numpy as np,random
from PIL import Image,ImageFilter
from scipy.ndimage import gaussian_filter as gf,binary_erosion
TT='/home/user/hangseokemail-spec.github.io/core/design/study/teams/P/tools'
big=[('잎','이'),('지는날','은'),('걷','습니다')]
sm=['버스 두 정거장쯤은','은행나무 길로 돌아갑니다.','느린걸음 모임']
f=subprocess.run(['python3',TT+'/gf.py','Noto Serif KR','900',''.join(a+b for a,b in big)],capture_output=True,text=True).stdout
f2=subprocess.run(['python3',TT+'/gf.py','Noto Serif KR','600',''.join(sm)],capture_output=True,text=True).stdout
F=230;K=.56
x0=[1034,716,398];sy=[52,52,52]
h=''
for (a,b),x,y in zip(big,x0,sy):
    for j,c in enumerate(a):
        y+=38 if a=='지는날' and j==2 else 0
        h+=f'<b style="left:{x}px;top:{y}px;font-size:{F}px">{c}</b>';y+=int(F*.985)
    y+=int(F*.04)
    for c in b:h+=f'<b style="left:{x+F*(1-K)/2:.0f}px;top:{y}px;font-size:{F*K:.0f}px">{c}</b>';y+=int(F*K*.98)
css='html,body{margin:0}.p{position:relative;width:1366px;height:1024px;overflow:hidden}b{position:absolute;font-weight:900;line-height:1;font-family:"Noto Serif KR"}'
open('c6m.html','w').write(f'<!doctype html><meta charset=utf-8><style>{f}{css}.p{{zoom:1;background:#fff;color:#000}}</style><div class=p>{h}</div>')
subprocess.run(['node','-e',"const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await (await b.newContext({viewport:{width:1366,height:1024},deviceScaleFactor:2})).newPage();await p.goto('file:///tmp/p8/c6m.html');await p.waitForTimeout(600);await p.screenshot({path:'/tmp/p8/c6m.png'});await b.close()})()"],check=True)
m=1-np.array(Image.open('c6m.png').convert('L')).astype(float)/255
H,W=m.shape;M=m>.5;rg=np.random.default_rng(3)

import math
edge=M&~np.vstack([np.zeros((1,W),bool),M[:-1]])
# 기울기가 완만한 윗변에만 잎이 앉는다
R=random.Random(11);ys,xs=np.nonzero(edge)
ok=[]
for y,x in zip(ys,xs):
    a,b=max(0,x-14),min(W-1,x+14)
    ya=np.nonzero(edge[max(0,y-22):y+22,a])[0];yb=np.nonzero(edge[max(0,y-22):y+22,b])[0]
    if len(ya) and len(yb):
        sl=math.degrees(math.atan2(int(yb[len(yb)//2])-int(ya[len(ya)//2]),28))
        if abs(sl)<34:ok.append((x/2,y/2,sl))
cols=['#ffc60a','#ffb400','#ffd640','#f2a200','#ffcf1f','#e8b21c']
L=[]
def leaf(x,y,s,r,flip=1,op=1,c=None,o=''):L.append(f'<use href="#g{R.randint(0,2)}" transform="translate({x:.1f} {y:.1f}) rotate({r:.0f}) scale({s*flip:.3f} {s:.3f})" fill="{c or R.choice(cols)}"{o}/>')
R.shuffle(ok);used=[]
big_end={0:52+230*.985*1.03,1:52+230*.985*3+38+8,2:52+230*.985*1.03}
for x,y,sl in ok:
    col=0 if x>980 else 1 if x>660 else 2;small=y>big_end[col]
    if any((x-a)**2+(y-b)**2<(34 if small else 18)**2 for a,b in used):continue
    if R.random()<(.42 if small else .16):continue
    used.append((x,y));s=R.uniform(.30,.40) if small else R.uniform(.40,.62);y-=3 if small else 6
    leaf(x+R.uniform(-4,4),y+R.uniform(-3,3),s,sl+R.choice([R.uniform(-60,60),R.uniform(100,260)]),R.choice([1,-1]))
n1=len(L)
B=[]
for i in range(64):  # 떨어지는 잎
    x=R.uniform(10,1356);y=R.uniform(10,900);q=int(min(H-1,y*2)),int(min(W-1,x*2))
    if M[max(0,q[0]-50):q[0]+50,max(0,q[1]-50):q[1]+50].any():continue
    if 90<x<290 and 300<y<800:continue
    leaf(x,y,R.uniform(.34,.8),R.uniform(0,360),R.choice([1,-1]))
gr=[]
k=len(L)
for i in range(560):  # 바닥에 쌓인 잎
    x=R.uniform(-20,1386);t=R.random()**.7;y=1034-t*(40+24*math.sin(x/1366*2.6+.7));gr.append((y,x))
for y,x in sorted(gr):leaf(x,y,R.uniform(.55,.95),R.uniform(0,360),R.choice([1,-1]))
def g(n,sp):
    """은행잎: 부채꼴, 가운데가 갈라지고 가장자리가 물결친다"""
    P=[(0,0)];A=[]
    for i in range(41):
        a=-sp+2*sp*i/40;u=i/40;r=34+2.0*math.sin(u*math.pi*n)+3*math.sin(u*math.pi)
        d=abs(a)/sp;r-=13*math.exp(-(d/.09)**2);r*=1-.10*d**6
        A.append((r*math.sin(a),-r*math.cos(a)))
    pts=''.join(f'L{x:.1f} {y:.1f}' for x,y in A)
    v=''.join(f'M0 -2L{27*math.sin(q):.1f} {-27*math.cos(q):.1f}' for q in(-sp*.75,-sp*.45,-sp*.2,sp*.2,sp*.45,sp*.75))
    return f'<path d="M-1.2 4C{-14*math.sin(sp):.1f} -4 {A[0][0]*.7:.1f} {A[0][1]*.8:.1f} {A[0][0]:.1f} {A[0][1]:.1f}{pts}C{A[-1][0]*.7:.1f} {A[-1][1]*.8:.1f} {14*math.sin(sp):.1f} -4 1.2 4L3 27L.6 27Z"/><path d="{v}" stroke="#a86400" stroke-opacity=".38" stroke-width=".9" fill="none"/>'
defs=''.join(f'<g id="g{i}">{g(n,sp)}</g>' for i,(n,sp) in enumerate([(9,1.05),(11,1.22),(7,.92)]))
sh=''.join(L[:n1]).replace('fill="#','data-c="#')
open('c6.html','w').write(f'''<!doctype html><html lang="ko"><meta charset="utf-8"><title>잎이 지는 날은 걷습니다</title><style>{f}{f2}{css}body{{background:#ccd8dc}}.p{{background:linear-gradient(#c3d2d9,#dfe6e4)}}b{{color:#2b1d17}}svg{{position:absolute;inset:0}}
.s{{position:absolute;left:96px;top:300px;writing-mode:vertical-rl;font:600 29px/1.95 "Noto Serif KR",serif;letter-spacing:.09em;color:#2b1d17;white-space:nowrap}}.s i{{font-style:normal;display:block;margin-top:9em}}</style><div class="p" role="img" aria-label="잎이 지는 날은 걷습니다">{h}<svg width="1366" height="1024" viewBox="0 0 1366 1024"><defs>{defs}</defs><g transform="translate(2.5 6)" fill="#1a0f0a" opacity=".38">{sh}</g>{''.join(L)}</svg><div class="s">{sm[0]}<br>{sm[1]}<i>{sm[2]}</i></div></div></html>''')
