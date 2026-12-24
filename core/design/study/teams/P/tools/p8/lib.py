import math
from shapely.geometry import LineString,Polygon,Point,box
from shapely.ops import unary_union
from shapely import affinity
def fillet(pts,r):
    """꺾은선 모서리를 반지름 r로 둥글린 중심선"""
    if len(pts)<3 or r<=0:return pts
    out=[pts[0]]
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        la=math.dist(a,b);lc=math.dist(b,c)
        ua=((a[0]-b[0])/la,(a[1]-b[1])/la);uc=((c[0]-b[0])/lc,(c[1]-b[1])/lc)
        th=math.acos(max(-1,min(1,ua[0]*uc[0]+ua[1]*uc[1])));d=min(r/math.tan(th/2),la*.5,lc*.5);rr=d*math.tan(th/2)
        p=(b[0]+ua[0]*d,b[1]+ua[1]*d);q=(b[0]+uc[0]*d,b[1]+uc[1]*d)
        m=(ua[0]+uc[0],ua[1]+uc[1]);lm=math.hypot(*m)
        cx,cy=b[0]+m[0]/lm*rr/math.sin(th/2),b[1]+m[1]/lm*rr/math.sin(th/2)
        a0=math.atan2(p[1]-cy,p[0]-cx);a1=math.atan2(q[1]-cy,q[0]-cx);da=(a1-a0+math.pi)%(2*math.pi)-math.pi
        out+=[(cx+rr*math.cos(a0+da*i/12),cy+rr*math.sin(a0+da*i/12)) for i in range(13)]
    return out+[pts[-1]]
def st(pts,w,r=0):
    return LineString(fillet(pts,r)).buffer(w/2,cap_style='flat',join_style='mitre' if not r else 'round')
def rr(x0,y0,x1,y1,r):
    return box(x0+r,y0+r,x1-r,y1-r).buffer(r,quad_segs=16) if r>0 else box(x0,y0,x1,y1)
def ring(x0,y0,x1,y1,w,r):
    return rr(x0,y0,x1,y1,r).difference(rr(x0+w,y0+w,x1-w,y1-w,max(r-w*.72,w*.12)))
def d(g,n=1):
    if g.is_empty:return ''
    gs=getattr(g,'geoms',[g]);o=''
    for p in gs:
        if p.geom_type!='Polygon':continue
        for c in [p.exterior,*p.interiors]:
            o+='M'+'L'.join(f'{x:.{n}f} {y:.{n}f}' for x,y in list(c.coords)[:-1])+'Z'
    return o
def P(g,f,x=''):return f'<path d="{d(g)}" fill="{f}" fill-rule="evenodd" {x}/>'
