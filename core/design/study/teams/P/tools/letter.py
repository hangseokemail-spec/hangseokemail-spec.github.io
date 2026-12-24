"""글자를 직접 그리는 연장(P11). 뼈대(점 줄)에 붓을 입혀 면을 만든다. shapely·numpy·fontTools.
 brush(점들)       점마다 (x,y,굵기). 둥근 붓, 누르는 힘이 굵기로
 nib(점들,각,폭)    넓은 펜. 각도는 고정, 굵기는 방향이 정한다
 flare(p,q,가운데,끝) 끝이 벌어진 끌 글씨 획
 syl(글자)          홀자·닿자·받침 자리를 나눈 뼈대(100×100 칸)
 block(면,dx,dy)    입체 옆면을 빛 방향별 조각으로 / font(이름,굵기,글) 구글 글꼴 윤곽을 면으로"""
import math,re,io,sys,os,base64,urllib.request,urllib.parse
import numpy as np
from shapely.geometry import Polygon,MultiPolygon,Point,LineString,MultiPoint
from shapely.ops import unary_union
from shapely import affinity as A
U=unary_union
def spline(p,n=14):
    p=np.array(p,float)
    if len(p)<3:
        t=np.linspace(0,1,n)[:,None];return p[0]*(1-t)+p[-1]*t
    q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]);o=[]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1:i+3];t0=0;f=lambda u,v:max(1e-6,np.hypot(*(v-u)[:2])**.5)
        t1=t0+f(a,b);t2=t1+f(b,c);t3=t2+f(c,d)
        for t in np.linspace(t1,t2,n,endpoint=False):
            A1=(t1-t)/(t1-t0)*a+(t-t0)/(t1-t0)*b;A2=(t2-t)/(t2-t1)*b+(t-t1)/(t2-t1)*c;A3=(t3-t)/(t3-t2)*c+(t-t2)/(t3-t2)*d
            B1=(t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2;B2=(t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3
            o.append((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    o.append(p[-1]);return np.array(o)
def brush(p,n=14,k=1):
    s=spline(p,n);c=[Point(x,y).buffer(max(.15,w*k/2),16) for x,y,w in s]
    return U([c[i].union(c[i+1]).convex_hull for i in range(len(c)-1)])
def nib(p,ang=40,w=16,th=1.6,curve=False,n=10):
    s=spline(p,n) if curve else np.array(p,float);a=math.radians(-ang);dx,dy=math.cos(a)*w/2,math.sin(a)*w/2
    N=LineString([(-dx,-dy),(dx,dy)]).buffer(th/2,cap_style=2)
    c=[A.translate(N,x,y) for x,y in s]
    return U([c[i].union(c[i+1]).convex_hull for i in range(len(c)-1)]) if len(c)>1 else c[0]
def flare(p,q,m,e,e2=None,dip=.12):
    e2=e if e2 is None else e2;p,q=np.array(p,float),np.array(q,float);L=np.hypot(*(q-p));d=(q-p)/L;v=np.array([-d[1],d[0]])
    t=np.linspace(0,1,25);W=np.where(t<.5,m+(e-m)*(np.abs(2*t-1))**3.2,m+(e2-m)*(np.abs(2*t-1))**3.2)/2
    a=[p+d*L*x+v*w for x,w in zip(t,W)];b=[p+d*L*x-v*w for x,w in zip(t,W)][::-1]
    return Polygon(a+[q-d*e2*dip]+b+[p+d*e*dip]).buffer(0)
CHO='ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ';JUNG='ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ';JONG=['']+list('ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ')
def split(c):
    k=ord(c)-0xAC00;return CHO[k//588],JUNG[k%588//28],JONG[k%28]
# 닿자 뼈대: 0~1 칸 안의 획. ('o',cx,cy,rx,ry)는 고리
C={'ㄱ':[[(0,0),(1,0),(1,1)]],'ㄴ':[[(0,0),(0,1),(1,1)]],'ㄷ':[[(1,0),(0,0),(0,1),(1,1)]],'ㄹ':[[(0,0),(1,0),(1,.5)],[(1,.5),(0,.5),(0,1),(1,1)]],
 'ㅁ':[[(0,0),(0,1)],[(0,0),(1,0),(1,1)],[(0,1),(1,1)]],'ㅂ':[[(0,0),(0,1)],[(1,0),(1,1)],[(0,.5),(1,.5)],[(0,1),(1,1)]],
 'ㅅ':[[(.52,0),(0,1)],[(.5,.32),(1,1)]],'ㅇ':[('o',.5,.5,.5,.5)],'ㅈ':[[(0,0),(1,0)],[(.52,0),(0,1)],[(.5,.4),(1,1)]],
 'ㅊ':[[(.35,-.2),(.65,-.2)],[(0,.1),(1,.1)],[(.52,.1),(0,1)],[(.5,.45),(1,1)]],'ㅋ':[[(0,0),(1,0),(1,1)],[(0,.5),(1,.5)]],
 'ㅌ':[[(1,0),(0,0),(0,1),(1,1)],[(0,.5),(1,.5)]],'ㅍ':[[(0,0),(1,0)],[(.27,0),(.27,1)],[(.73,0),(.73,1)],[(0,1),(1,1)]],'ㅎ':[[(.3,-.12),(.7,-.12)],[(0,.14),(1,.14)],('o',.5,.68,.42,.32)]}
def syl(c,w=14,H=100,bt=None):
    """[(갈래,획)] : 갈래는 c(첫소리) v(홀자) b(받침). 너비 100, 높이 H, bt는 받침이 시작하는 높이(없으면 .62H)"""
    i,v,b=split(c);h=w/2;o=[];bt=(bt or .62*H)+h;k=H/100
    def put(j,x0,y0,x1,y1,g):
        for s in C[j]:
            f=lambda p:(x0+p[0]*(x1-x0),y0+p[1]*(y1-y0))
            if s[0]=='o':o.append((g,('o',*f(s[1:3]),s[3]*(x1-x0),s[4]*(y1-y0))))
            else:o.append((g,[f(p) for p in s]))
    L=lambda *p:o.append(('v',list(p)))
    if v in 'ㅗㅛㅜㅠㅡ':
        up=v in 'ㅗㅛ'
        if b:T,a,z=(22,h,78,bt*.40),bt*.52,bt*.74
        else:T,a,z=(16,h+2,84,50*k),62*k,88*k
        if b and v=='ㅡ':T,a=(22,h,78,bt*.46),bt*.7
        if not b and v=='ㅡ':T,a=(16,h+2,84,56*k),80*k
        if i in 'ㅎㅊ':T=(T[0],T[1]+5*k,*T[2:])
        put(i,*T,'c');xs={'ㅗ':[50],'ㅛ':[33,67],'ㅜ':[50],'ㅠ':[33,67],'ㅡ':[]}[v]
        y=z if up else a;L((3,y),(97,y))
        for x in xs:L((x,T[3]+h*.6 if up else y),(x,y if up else (bt-h-1 if b else 98*k)))
        if b:put(b,20,bt,80,H-h,'b')
    else:
        bot=bt-h-3 if b else H-2;m=bot*.46;ty=h+4+(6*k if i in 'ㅎㅊ' else 0)
        if v in 'ㅢㅚㅟㅘㅝ':
            put(i,14,ty,58,bot*.5,'c');y=bot*.8;L((3,y),(70,y));L((87,0),(87,bot))
            if v in 'ㅚㅘ':L((36,y-17*k),(36,y))
            if v in 'ㅟㅝ':L((36,y),(36,y+16*k))
            if v=='ㅘ':L((87,m),(103,m))
            if v=='ㅝ':L((62,y+11*k),(87,y+11*k))
        else:
            put(i,9,ty,48 if v in 'ㅐㅔㅒㅖ' else 52,bot*(.84 if b else .86),'c')
            g=11*k
            if v=='ㅣ':L((82,0),(82,bot))
            if v in 'ㅏㅑ':
                L((74,0),(74,bot))
                for y in([m] if v=='ㅏ' else [m-g,m+g]):L((74,y),(100,y))
            if v in 'ㅓㅕ':
                L((85,0),(85,bot))
                for y in([m] if v=='ㅓ' else [m-g,m+g]):L((62,y),(85,y))
            if v=='ㅐ':L((66,3),(66,bot-3));L((93,0),(93,bot));L((66,m),(93,m))
            if v=='ㅔ':L((71,3),(71,bot-3));L((94,0),(94,bot));L((53,m),(71,m))
        if b:put(b,20,bt,86,H-h,'b')
    return o
def polys(g):return [] if g.is_empty else [g] if g.geom_type=='Polygon' else [x for x in getattr(g,'geoms',[]) if x.geom_type=='Polygon']
def d(g,tol=.12,nd=1):
    o=[]
    for p in polys(g.simplify(tol) if tol else g):
        for r in [p.exterior,*p.interiors]:o.append('M'+'L'.join(f'{x:.{nd}f} {y:.{nd}f}' for x,y in list(r.coords)[:-1])+'Z')
    return ''.join(o)
def path(g,fill,tol=.12,**k):
    return f'<path d="{d(g,tol)}" fill="{fill}" fill-rule="evenodd"'+''.join(f' {a.replace("_","-")}="{b}"' for a,b in k.items())+'/>'
def sweep(g,dx,dy):
    o=[g,A.translate(g,dx,dy)]
    for p in polys(g):
        for r in [p.exterior,*p.interiors]:
            c=list(r.coords)
            for a,b in zip(c,c[1:]):
                q=Polygon([a,b,(b[0]+dx,b[1]+dy),(a[0]+dx,a[1]+dy)])
                if q.area>1e-6:o.append(q.buffer(0) if q.is_valid else q.convex_hull)
    return U(o)
def block(g,dx,dy,shade,steps=9,tol=.25):
    """옆면 조각을 밝기 steps칸으로 묶어 돌려준다. shade(t)->색, t는 0 어둠~1 밝음(빛은 왼쪽 위)"""
    B={}
    for p in polys(g.simplify(tol)):
        for r in [p.exterior,*p.interiors]:
            c=list(r.coords);cc=r.is_ccw
            for a,b in zip(c,c[1:]):
                ex,ey=b[0]-a[0],b[1]-a[1];L=math.hypot(ex,ey)
                if L<1e-6:continue
                nx,ny=(ey/L,-ex/L) if cc else (-ey/L,ex/L)
                if p.exterior is not r:nx,ny=(ey/L,-ex/L) if not cc else (-ey/L,ex/L);nx,ny=-nx,-ny
                if nx*dx+ny*dy<=0:continue
                t=(nx*-.35+ny*-.94+1)/2
                q=Polygon([a,b,(b[0]+dx,b[1]+dy),(a[0]+dx,a[1]+dy)])
                if q.is_valid and q.area>.01:B.setdefault(round(t*(steps-1)),[]).append(q.buffer(.12,join_style=2))
    return ''.join(path(U(v),shade(k/(steps-1)),.05) for k,v in sorted(B.items()))
def font(name,w,text,size=100,track=0,tf=None):
    """글자마다 면 하나씩 [(글자,면,시작x,나비)]. 기준선 y=0"""
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
    g=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read()
    css=g('https://fonts.googleapis.com/css2?family=%s:wght@%s&text=%s'%(urllib.parse.quote_plus(name),w,urllib.parse.quote(''.join(sorted(set(text+' ')))))).decode()
    f=TTFont(io.BytesIO(g(re.search(r'url\((https:[^)]+)\)',css)[1])));gs=f.getGlyphSet();cm=f.getBestCmap();k=size/f['head'].unitsPerEm;x=0;out=[]
    for ch in text:
        n=cm[ord(ch)];pen=DecomposingRecordingPen(gs);gs[n].draw(pen);rs=[];cur=[]
        for op,a in pen.value:
            if op=='moveTo':cur=[a[0]]
            elif op=='lineTo':cur.append(a[0])
            elif op=='curveTo':
                p0=np.array(cur[-1],float);p1,p2,p3=map(np.array,a)
                for t in np.linspace(0,1,13)[1:]:cur.append(tuple((1-t)**3*p0+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*p3))
            elif op=='qCurveTo':
                pts=[np.array(q,float) for q in a];p0=np.array(cur[-1],float)
                for i in range(len(pts)-1):
                    c=pts[i];e=pts[-1] if i==len(pts)-2 else (pts[i]+pts[i+1])/2
                    for t in np.linspace(0,1,9)[1:]:cur.append(tuple((1-t)**2*p0+2*(1-t)*t*c+t*t*e))
                    p0=e
            elif op in('closePath','endPath') and len(cur)>2:rs.append(cur)
        ge=Polygon()
        sgn=[(1 if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(r,r[1:]+r[:1]))>0 else -1,Polygon(r).buffer(0)) for r in rs]
        if sgn:
            m=max(sgn,key=lambda s:s[1].area)[0];ge=U([q for s,q in sgn if s==m]);ot=[q for s,q in sgn if s!=m];ge=ge.difference(U([q for q in ot if ge.buffer(1).contains(q)])).union(U([q for q in ot if not ge.buffer(1).contains(q)]))
        adv=gs[n].width*k;out.append((ch,A.translate(A.scale(ge,k,-k,origin=(0,0)),x,0),x,adv));x+=adv+track
    return out
def arc(g,cx,r,y0=0):
    """기준선을 반지름 r의 활로 휘기(가운데 cx)"""
    from shapely.ops import transform
    def f(x,y):
        x,y=np.array(x),np.array(y);a=(x-cx)/r;R=r-(y-y0);return cx+R*np.sin(a),y0+r-R*np.cos(a)
    return transform(f,g.segmentize(3))
def page(svg,css='',w=1366,h=1024,title='',bg='#000'):
    return f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{title}</title><style>*{{margin:0}}html,body{{height:100%;background:{bg}}}svg{{display:block;width:100vw;height:100vh}}{css}</style><svg viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{title}">{svg}</svg></html>'
def silk(p,sig=16,step=3,k=1):
    """brush와 같되 고르게 다시 찍고 가우스로 다려 굵기와 굽이가 매끈하다. 끝점은 그대로"""
    s=spline(p,40);L=np.r_[0,np.cumsum(np.hypot(*np.diff(s[:,:2],axis=0).T))];keep=np.r_[True,np.diff(L)>1e-6];s,L=s[keep],L[keep]
    t=np.arange(0,L[-1],step);t=np.r_[t,L[-1]];q=np.c_[[np.interp(t,L,s[:,i]) for i in range(3)]].T
    m=int(3*sig/step);pad=np.r_[[2*q[0]-q[min(i,len(q)-1)] for i in range(m,0,-1)],q,[2*q[-1]-q[max(-1-i,-len(q))] for i in range(1,m+1)]]
    w=np.exp(-.5*(np.arange(-m,m+1)*step/sig)**2);w/=w.sum();r=np.c_[[np.convolve(pad[:,i],w,'valid') for i in range(3)]].T
    return brush([(x,y,max(z,1)) for x,y,z in r],2,k)
def chop(g,x,y,ang,side=-1,R=400):
    """(x,y)를 지나는 ang도 선으로 끝을 납작하게 자르기. side -1은 위쪽을 버린다"""
    b=Polygon([(-R,0),(R,0),(R,side*R),(-R,side*R)]);return g.difference(A.translate(A.rotate(b,ang,origin=(0,0)),x,y))
