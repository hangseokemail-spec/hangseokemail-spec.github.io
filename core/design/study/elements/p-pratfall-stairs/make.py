import os,sys;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../teams/P/tools'))
from title_lib import *
from shapely.affinity import translate,scale,rotate,skew
from shapely.ops import unary_union,transform
f=ttf('Bagel Fat One',400,'엉덩방아')
svg='<svg class="art" viewBox="0 0 1366 1024"><rect width="1366" height="1024" fill="#ffc21f"/>'
# 계단
st=[(0,424),(352,602),(690,780),(1016,938)]
d=f'M0 {st[0][1]}'
for i,(x,y) in enumerate(st):
    if i:d+=f'H{x}V{y}'
d+='H1366V1024H0Z';svg+=f'<path d="{d}" fill="#0c7a6b"/>'
S=345
def squash(P,k,floor,cx,bul=.22):
    """아래로 갈수록 납작하고 옆으로 퍼지게"""
    def fn(x,y,z=None):
        x,y=np.asarray(x),np.asarray(y);t=np.clip(1-(floor-y)/(S*.95),0,1)
        return cx+(x-cx)*(1+bul*k*t**2.2),floor-(floor-y)*(1-.16*k)-0
    return [transform(fn,p.segmentize(6)) for p in P]
INK='#5a0d1c'
def put(ch,cx,floor,k,rot,fill,cheek=True):
    global svg
    P,a=polys(f,ch);b=unary_union(P).bounds;s=S/(b[3]-b[1])
    P=[translate(scale(p,s,s,origin=(0,0)),cx-s*(b[0]+b[2])/2,floor-s*b[3]) for p in P]
    P=squash(P,k,floor,cx);P=[rotate(p,rot,origin=(cx,floor)) for p in P]
    U=unary_union(P);svg+=f'<path d="{path(U)}" fill="{INK}" stroke="{INK}" stroke-width="26" stroke-linejoin="round"/>'
    P.sort(key=lambda p:p.bounds[1]);res=P
    for i,p in enumerate(P): svg+=f'<path d="{path(p)}" fill="{fill if not(cheek and i==len(P)-1) else "#ff7a59"}"/>'
    r=random.Random(int(cx));lo=min(q.bounds[0] for q in P);hi=max(q.bounds[2] for q in P)
    for j in range(int(k*2.6)+1):
        x=cx+(j-(int(k*2.6))/2)*46+r.uniform(-10,10);y=floor+15;q=[(x-7,y)];z=[(x+7,y)];n=2+int(k*1.6);X=x
        for m in range(n):
            X+=r.uniform(-26,26)+(x-cx)*.10;y+=r.uniform(15,25);wd=7*(1-(m+1)/n);q.append((X-wd,y));z.append((X+wd,y))
        svg+='<path d="M'+'L'.join(f'{u:.0f} {v:.0f}' for u,v in q+z[::-1])+f'Z" fill="{INK}"/>'
    return P
put('엉',186,424-13,.3,0,'#fff6e4')
put('덩',528,602-13,1.0,-7,'#fff6e4')
put('방',850,780-13,1.8,5,'#fff6e4')
put('아',1150,938-13,2.6,-3,'#fff6e4',False)
svg+='</svg>'
t='이 집 계단은 내려가는 법이 없다';t2='설 연휴, 온 가족이 구릅니다'
css='.a{position:absolute;font-family:"Jua"}.t1{right:64px;top:62px;font-size:44px;line-height:1.28;color:#5a0d1c;text-align:right}.t2{left:60px;bottom:64px;font-size:32px;color:#fff6e4}'
write('p-pratfall-stairs',css,svg+f'<p class="a t1">이 집 계단은<br>내려가는 법이 없다</p><p class="a t2">{t2}</p>',[face('Jua',400,t+t2)])
