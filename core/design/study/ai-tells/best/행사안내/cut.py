# 가위질 도구: 윤곽을 짧은 직선 가위질로 바꾸고, 종이 결을 입힌다
import numpy as np, random, cv2, glob, os
from PIL import Image
from shapely.geometry import Polygon, MultiPolygon, box, LineString
from shapely import affinity as A
from shapely.ops import unary_union
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
H=os.path.dirname(os.path.abspath(__file__))
PINK='#EE4B8B';BLUE='#1B3FD8';WHITE='#FFFFFF';LIME='#C9F24A';INK='#17122B';WAVE='#5C7BFF'
ROSE='#C2185F';BLUSH='#FFB7D3';RED='#FF4A1C';DEEP='#122CA6'
R=random.Random(7)
def polys(g):
    if g.is_empty: return []
    if g.geom_type=='Polygon': return [g]
    return [p for p in g.geoms if p.geom_type=='Polygon']
def ringcut(c,tol,bow,step,jit):
    ls=LineString(c).simplify(tol); p=list(ls.coords)[:-1]; out=[]
    n=len(p)
    for i in range(n):
        a=np.array(p[i]);b=np.array(p[(i+1)%n]);L=np.hypot(*(b-a))
        j=min(jit,L*.12)
        out.append(a+[R.uniform(-j,j),R.uniform(-j,j)])
        k=int(L/step)
        if k and L>1e-6:
            nrm=np.array([-(b-a)[1],(b-a)[0]])/L
            for q in range(1,k+1):
                t=(q+R.uniform(-.28,.28))/(k+1); out.append(a+(b-a)*t+nrm*R.uniform(-bow,bow))
    return out
def snip(g,tol=.014,bow=.014,step=.8,jit=.006):
    "가위로 다시 오린다"
    r=[]
    for p in polys(g):
        q=Polygon(ringcut(p.exterior.coords,tol,bow,step,jit),[ringcut(h.coords,tol,bow,step,jit) for h in p.interiors]).buffer(0)
        r+=polys(q)
    return MultiPolygon(r)
def curve(pts,closed=True,n=10):
    "점들을 지나는 곡선. ('c',x,y)는 모서리"
    P=[(np.array(p[1:],float),True) if p[0]=='c' else (np.array(p,float),False) for p in pts]
    N=len(P);out=[]
    for i in range(N if closed else N-1):
        p1,c1=P[i];p2,c2=P[(i+1)%N]
        p0=P[i-1][0] if (closed or i>0) else p1; p3=P[(i+2)%N][0] if (closed or i+2<N) else p2
        m1=np.zeros(2) if False else ((p2-p0)/2 if not c1 else (p2-p1)); m2=(p3-p1)/2 if not c2 else (p2-p1)
        for t in np.linspace(0,1,n,endpoint=False):
            out.append((2*t**3-3*t**2+1)*p1+(t**3-2*t**2+t)*m1+(-2*t**3+3*t**2)*p2+(t**3-t**2)*m2)
    if not closed: out.append(P[-1][0])
    return out
_f={}
def glyph(ch,font='BlackHanSans_400Regular'):
    f=_f.setdefault(font,TTFont(f'/root/.fonts/{font}.ttf'))
    gs=f.getGlyphSet();pen=DecomposingRecordingPen(gs);nm=f.getBestCmap()[ord(ch)];gs[nm].draw(pen)
    cs=[];cur=[]
    for op,a in pen.value:
        if op=='moveTo':cur=[a[0]]
        elif op=='lineTo':cur.append(a[0])
        elif op=='curveTo':
            p0,(p1,p2,p3)=cur[-1],a
            for t in np.linspace(0,1,13)[1:]:cur.append(tuple((1-t)**3*np.array(p0)+3*(1-t)**2*t*np.array(p1)+3*(1-t)*t*t*np.array(p2)+t**3*np.array(p3)))
        elif op=='qCurveTo':
            pts=list(a);p0=cur[-1]
            for i in range(len(pts)-1):
                c=np.array(pts[i]);e=np.array(pts[i+1]) if i==len(pts)-2 else (c+np.array(pts[i+1]))/2
                for t in np.linspace(0,1,9)[1:]:cur.append(tuple((1-t)**2*np.array(p0)+2*(1-t)*t*c+t*t*e))
                p0=e
        elif op in('closePath','endPath'):
            if len(cur)>2:cs.append(cur)
    # 감긴 방향으로 속을 비운다
    area=lambda c:sum(c[i-1][0]*c[i][1]-c[i][0]*c[i-1][1] for i in range(len(c)))
    big=max(cs,key=lambda c:abs(area(c)));s=np.sign(area(big))
    sol=unary_union([Polygon(c).buffer(0) for c in cs if np.sign(area(c))==s]);hol=[Polygon(c).buffer(0) for c in cs if np.sign(area(c))!=s]
    if hol: sol=sol.difference(unary_union(hol))
    return A.scale(sol,1/f['head'].unitsPerEm,-1/f['head'].unitsPerEm,origin=(0,0)),gs[nm].width/f['head'].unitsPerEm
def fit(g,x,y,w=None,h=None):
    a,b,c,d=g.bounds; sx=w/(c-a) if w else h/(d-b); sy=h/(d-b) if h else sx
    return A.translate(A.scale(g,sx,sy,origin=(a,b)),x-a,y-b)
_t={}
def trace(u,tol=.004):
    "실루엣 그림에서 윤곽을 뜬다. 높이 1, 발이 y=0, 위가 음수"
    if u not in _t:
        fn=glob.glob(f'{H}/raw/svg/{u}*.png')[0]
        im=cv2.threshold(cv2.imread(fn,0),128,255,cv2.THRESH_BINARY_INV)[1]
        cs,hi=cv2.findContours(im,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
        o=[Polygon(c[:,0,:]).buffer(0) for i,c in enumerate(cs) if hi[0][i][3]<0 and len(c)>60]
        k=[Polygon(c[:,0,:]).buffer(0) for i,c in enumerate(cs) if hi[0][i][3]>=0 and len(c)>40]
        g=unary_union(o)
        if k:g=g.difference(unary_union(k))
        a,b,c,d=g.bounds;h=d-b
        _t[u]=A.translate(A.scale(g,1/h,1/h,origin=(0,0)),-(a+c)/2/h,-d/h)
    return _t[u]
# 종이 결: 실제 종이를 스캔한 사진(ambientCG, CC0)에서 결만 뽑는다
def _hp(fn,s):
    a=cv2.imread(fn,0).astype(np.float32);a=a-cv2.GaussianBlur(a,(0,0),s);return a/a.std()
G1=_hp(f'{H}/raw/Paper001/Paper001_2K-JPG_Color.jpg',14);G5=_hp(f'{H}/raw/Paper005/Paper005_2K-JPG_Color.jpg',30)
GR=G1[:1200,:2048]*.6+cv2.resize(G5,(2048,2048))[:1200]*.75
GR=np.clip(GR,-3.2,3.2)
def tex(col,w,h,amp=1.0,dpi=130):
    W,Hh=max(8,int(w*dpi)),max(8,int(h*dpi)); W=min(W,2040);Hh=min(Hh,1190)
    x=R.randint(0,2048-W);y=R.randint(0,1200-Hh);g=GR[y:y+Hh,x:x+W]
    if R.random()<.5:g=g[:,::-1]
    if R.random()<.5:g=g[::-1]
    c=np.array([int(col[i:i+2],16) for i in(1,3,5)],np.float32)
    k=5.2*amp; k=k*.62 if col==WHITE else k
    if col==WHITE: im=np.minimum(255,c-4+g[...,None]*k)
    else: im=c+g[...,None]*k*(.55+.45*c/255)
    return Image.fromarray(np.clip(im,0,255).astype(np.uint8))
