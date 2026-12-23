import os,sys;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../teams/P/tools'))
from title_lib import *
from shapely.affinity import translate,scale,skew
from shapely.ops import unary_union
f=ttf('Black Han Sans',400,'알리바이')
floor=905;X=96;out='';sh='';H=[(610,'알'),(470,'리'),(560,'바'),(675,'이')];W=[280,250,278,222]
x=64
G=[]
for (h,c),w in zip(H,W):
    P,a=polys(f,c);g=unary_union(P);b=g.bounds
    g=scale(translate(g,-b[0],-b[3]),w/(b[2]-b[0]),h/(b[3]-b[1]),origin=(0,0));G.append((translate(g,x,floor),x,w,h));x+=w+32
svg='<svg class="art" viewBox="0 0 1366 1024"><defs><radialGradient id="g" cx=".30" cy=".30" r="1.05"><stop offset="0" stop-color="#f3f1e6"/><stop offset=".45" stop-color="#d9d8ca"/><stop offset="1" stop-color="#8b8f86"/></radialGradient><linearGradient id="fl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5f635c"/><stop offset="1" stop-color="#3a3d39"/></linearGradient><filter id="b" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="7"/></filter><filter id="b2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3"/></filter><filter id="b3" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="4.5"/></filter><clipPath id="wl"><rect width="1366" height="905"/></clipPath><clipPath id="fc"><rect y="905" width="1366" height="119"/></clipPath></defs><rect width="1366" height="1024" fill="url(#g)"/>'
# 키 재는 눈금: 5cm마다
y0=floor;ppc=5.0
for i,cm in enumerate(range(0,185,5)):
    y=y0-cm*ppc
    if y<20:break
    m=cm%10==0
    if not m: svg+=f'<rect x="1322" y="{y-1:.1f}" width="44" height="2" fill="#23261f" opacity=".6"/>';continue
    svg+=f'<rect x="0" y="{y-(1.6 if m else .6):.1f}" width="1366" height="{3.2 if m else 1.2}" fill="#23261f" opacity="{.62 if m else .28}"/>'
    if m and cm>=20: svg+=f'<text x="1306" y="{y-7:.1f}" text-anchor="end" class="n">{cm}</text>'
svg+=f'<rect y="{floor}" width="1366" height="{1024-floor}" fill="url(#fl)"/>'
for k,(g,x,w,h) in enumerate(G):
    s=translate(scale(g,1.05,1.05,origin=(x,floor)),58,0)
    last=k==3
    if k==2:s=s.difference(translate(G[3][0],22,0).buffer(16))
    svg+=f'<g clip-path="url(#wl)"><path d="{path(s if not last else translate(g,22,0))}" fill="#14160f" opacity="{.40 if not last else .38}" filter="url(#{"b" if not last else "b3"})"/></g>'
    fs=skew(scale(g,1,-.28,origin=(x,floor)),-52,0,origin=(x,floor))
    if not last: svg+=f'<g clip-path="url(#fc)"><path d="{path(translate(fs,0,0))}" fill="#0c0d0a" opacity=".5" filter="url(#b2)"/></g>'
for k,(g,x,w,h) in enumerate(G[:3]): svg+=f'<path d="{path(g)}" fill="#11120e"/>'
svg+='</svg>'
t='그날 밤 열한 시, 한 사람만 자리에 없었다';t2='2월 개봉'
css='.n{font:700 21px "PtdS";fill:#23261f;opacity:.8}.a{position:absolute;font-family:"PtdS"}.t1{left:64px;top:57px;font-weight:700;font-size:38px;line-height:50px;letter-spacing:-.02em;color:#11120e}.t2{right:74px;bottom:36px;font-weight:700;font-size:28px;color:#f3f1e6}'
write('p-lineup-missing-letter',css,svg+'<p class="a t1">그날 밤 열한 시,<br>한 사람만 자리에 없었다</p><p class="a t2">2월 개봉</p>',[face('Pretendard',700,t+t2+'0123456789')])
