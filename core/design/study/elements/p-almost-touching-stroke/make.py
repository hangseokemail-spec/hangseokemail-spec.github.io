import os,sys;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../teams/P/tools'))
from title_lib import *
from shapely.affinity import translate,scale
from shapely.geometry import box,Polygon
from shapely.ops import unary_union
f=ttf('Song Myung',400,'사이')
S=560;base=830;INK='#2a0f2e'
A,_=polys(f,'사');B,_=polys(f,'이')
def fit(P,x):
    b=unary_union(P).bounds;return [translate(scale(p,S,S,origin=(0,0)),x-b[0]*S,base-b[3]*S) for p in P]
A=fit(A,70);b=unary_union(B).bounds;B=fit(B,1366-62-(b[2]-b[0])*S)
print([tuple(round(v) for v in p.bounds) for p in A+B])
Lft=unary_union(A);x0,y0,x1,y1=Lft.bounds
# ㅏ 세로획의 오른쪽 변을 찾는다
v=max(A,key=lambda p:p.bounds[2]);rows=v.intersection(box(x0-9,y0+(y1-y0)*.2,1400,y0+(y1-y0)*.25)).bounds;xr=rows[2]
bar=v.intersection(box(xr+3,y0,1400,y1));by0,by1=bar.bounds[1],bar.bounds[3];print('세로획',xr,'가로획',bar.bounds)
v=v.difference(box(xr,by0-4,1400,by1+4))
ring=min(B,key=lambda p:p.bounds[0]).bounds;ex=ring[0]-20;cy=(ring[1]+ring[3])/2
ty=(by0+by1)/2
# 늘어난 가로획: 뿌리는 굵고 끝은 머리카락 굵기, 가운데가 조금 처진다
N=80;up=[];dn=[]
for i in range(N+1):
    t=i/N;q=1-t;x=q**3*(xr-8)+3*q*q*t*(xr+120)+3*q*t*t*(ex-210)+t**3*ex;y=q**3*ty+3*q*q*t*(ty+2)+3*q*t*t*(cy+58)+t**3*cy
    w=13*(1-t)**1.5+.9+13*math.exp(-max(0,x-xr)/20)
    up.append((x,y-w));dn.append((x,y+w*.82))
L=Polygon(up+dn[::-1]).buffer(0)
G=unary_union([p for p in A if p.bounds[2]<x1-1]+[v,L])
svg=f'''<svg class="art" viewBox="0 0 1366 1024"><rect width="1366" height="1024" fill="#f2a79b"/><rect x="{ex+10:.1f}" width="700" height="1024" fill="#a3bfe0"/><path d="{path(G,1)}{path(unary_union(B),1)}" fill="{INK}"/></svg>'''
css='.a{position:absolute;font-family:"Nanum Myeongjo";font-weight:700;color:#2a0f2e;font-size:25px;line-height:1.75;letter-spacing:-.01em}.t1{left:76px;top:66px}.t2{right:70px;top:66px;text-align:right}.t3{left:76px;bottom:62px;font-size:21px}.t4{right:70px;bottom:62px;font-size:21px}'
a='엄마는 여덟 시에 저녁을 먹는다';c='나는 여덟 시에 전화를 건다';d='독립 장편, 5월 21일 작은 극장부터';e='여든여덟 분'
write('p-almost-touching-stroke',css,svg+f'<p class="a t1">엄마는 여덟 시에<br>저녁을 먹는다</p><p class="a t2">나는 여덟 시에<br>전화를 건다</p><p class="a t3">{d}</p><p class="a t4">{e}</p>',[face('Nanum Myeongjo',700,a+c+d+e)])
