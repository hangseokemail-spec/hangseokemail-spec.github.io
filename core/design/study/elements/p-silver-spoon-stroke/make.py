import os,sys;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../teams/P/tools'))
from title_lib import *
import colorsys
# 은수저: 획이 모두 은 막대다. ㅜ의 세로획은 숟가락, ㅓ의 세로획은 젓가락 한 벌.
def mix(t):
    K=[(0,(52,56,62)),(.10,(120,126,132)),(.22,(196,200,203)),(.34,(150,155,160)),(.46,(104,110,117)),(.58,(188,192,196)),(.72,(238,240,240)),(.86,(255,255,255)),(1,(255,255,255))]
    for (p,c),(q,e) in zip(K,K[1:]):
        if t<=q:
            u=(t-p)/(q-p);return '#%02x%02x%02x'%tuple(round(c[i]+(e[i]-c[i])*u) for i in range(3))
RAMP=[(1-i/18*.95,mix(i/18)) for i in range(19)]
def pts(d):
    """길을 촘촘한 점으로: M C H V L"""
    o=[];x=y=0
    for op,q in re.findall(r'([MCHVL])([^MCHVL]*)',d):
        n=[float(v) for v in re.findall(r'-?[\d.]+',q)]
        if op=='M':x,y=n;o=[(x,y)];continue
        if op=='C':
            p=(x,y,*n);o+=[tuple((1-t)**3*p[i]+3*t*(1-t)**2*p[2+i]+3*t*t*(1-t)*p[4+i]+t**3*p[6+i] for i in(0,1)) for t in np.linspace(0,1,40)[1:]];x,y=n[4:];continue
        e=(n[0],y) if op=='H' else (x,n[0]) if op=='V' else tuple(n)
        o+=[(x+(e[0]-x)*t,y+(e[1]-y)*t) for t in np.linspace(0,1,24)[1:]];x,y=e
    return np.array(o)
from shapely.geometry import Point,MultiPoint
from shapely.ops import unary_union
def rod(d,w0,w1):
    """두드려 뽑은 은 막대: 처음 굵기에서 끝 굵기로 가늘어진다"""
    P=pts(d);s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];s/=s[-1];w=w0+(w1-w0)*s**.85
    def body(k):
        C=[Point(x,y).buffer(max(.4,r*k/2),12) for (x,y),r in zip(P,w)]
        return unary_union([unary_union(q).convex_hull for q in zip(C,C[1:])]).simplify(.12)
    o=f'<path d="{path(body(1.08))}" fill="#2a0704" opacity=".55" filter="url(#sh)" transform="translate(12 16)"/>'
    for k,c in RAMP:
        m=(w0+w1)/2*(1-k)*-.24;o+=f'<path d="{path(body(k))}" fill="{c}" transform="translate({m:.1f} {m:.1f})"/>'
    return o
def ring(cx,cy,r,w):
    o=f'<circle cx="{cx+12}" cy="{cy+16}" r="{r}" fill="none" stroke="#2a0704" stroke-width="{w+3}" opacity=".55" filter="url(#sh)"/>'
    for k,c in RAMP:
        m=w*(1-k)*-.24;o+=f'<circle cx="{cx+m:.1f}" cy="{cy+m:.1f}" r="{r}" fill="none" stroke="{c}" stroke-width="{w*k:.1f}"/>'
    return o
RAMP=[(1-i/13*.94,mix(i/13)) for i in range(14)]
b=''
# 은
b+=ring(298,262,92,30)
b+=rod('M126 430H470',36,22)
b+=rod('M182 508V690H452',36,20)
# 수
b+=rod('M690 140C682 226 634 292 540 340',36,17)+rod('M694 214C722 272 768 312 838 338',34,17)
b+=rod('M520 430H856',36,22)
# 저
b+=rod('M922 178H1116',34,22)+rod('M1020 184C1014 286 974 366 892 420',35,17)+rod('M1026 290C1048 344 1078 382 1124 410',33,17)
b+=rod('M1112 304H1190',22,30)
# 젓가락 한 벌: 위가 굵고 아래로 가늘다
def stick(x0,y0,x1,y1,w0,w1):
    o='';dx,dy=x1-x0,y1-y0;L=math.hypot(dx,dy);nx,ny=-dy/L,dx/L
    def quad(k,ox,c,ex=''):
        a,b_=w0*k/2,w1*k/2
        return f'<path d="M{x0+nx*a+ox:.1f} {y0+ny*a:.1f}L{x1+nx*b_+ox*.6:.1f} {y1+ny*b_:.1f}A{b_:.1f} {b_:.1f} 0 0 0 {x1-nx*b_+ox*.6:.1f} {y1-ny*b_:.1f}L{x0-nx*a+ox:.1f} {y0-ny*a:.1f}A{a:.1f} {a:.1f} 0 0 0 {x0+nx*a+ox:.1f} {y0+ny*a:.1f}Z" fill="{c}" {ex}/>'
    o+=quad(1.08,0,'#2a0704','opacity=".55" filter="url(#sh)" transform="translate(12 16)"')
    for k,c in RAMP:o+=quad(k,-w0*(1-k)*.24,c)
    for q in(.035,.05,.065):
        X,Y=x0+dx*q,y0+dy*q;o+=f'<path d="M{X-w0*.46:.1f} {Y:.1f}H{X+w0*.46:.1f}" stroke="#3a3f45" stroke-width="3" opacity=".75"/>'
    return o
b+=stick(1243,136,1222,806,27,12)+stick(1212,124,1208,822,28,12)
# 숟가락: 자루를 짧게, 술은 넓게. '수'가 한 글자로 모인다
b+='<g transform="translate(687 446) scale(1.02 .8) translate(-687 -434)">'
sp='M668 434C668 432 706 432 706 434L700 640C700 668 712 676 730 694C768 730 782 776 772 832C762 888 730 926 687 926C644 926 612 888 602 832C592 776 606 730 644 694C662 676 674 668 674 640Z'
b+=f'<path d="{sp}" fill="#2a0704" opacity=".6" filter="url(#sh)" transform="translate(14 20)"/><path d="{sp}" fill="url(#hd)"/>'
b+='<path d="M687 690C648 706 618 758 618 812C618 872 648 910 687 910C726 910 756 872 756 812C756 758 726 706 687 690Z" fill="url(#bowl)"/><path d="M687 690C648 706 618 758 618 812C618 872 648 910 687 910C726 910 756 872 756 812C756 758 726 706 687 690Z" fill="url(#tar)" />'
b+='<path d="M640 742C628 768 624 800 630 838" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".75" filter="url(#s1)"/><path d="M745 780C750 820 742 862 718 888" fill="none" stroke="#9fb6e8" stroke-width="3.5" stroke-linecap="round" opacity=".55" filter="url(#s1)"/>'
b+='</g>'
svg='''<svg class="art" viewBox="0 0 1366 1024"><defs><radialGradient id="g" cx=".46" cy=".30" r=".95"><stop offset="0" stop-color="#c22a17"/><stop offset=".5" stop-color="#971509"/><stop offset="1" stop-color="#4a0703"/></radialGradient><filter id="sh" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="8"/></filter><filter id="lg" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="70"/></filter><filter id="s1"><feGaussianBlur stdDeviation="2"/></filter>
<linearGradient id="hd" x1="600" x2="776" y1="0" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#8b9197"/><stop offset=".38" stop-color="#9ba0a5"/><stop offset=".43" stop-color="#f7f8f8"/><stop offset=".49" stop-color="#ffffff"/><stop offset=".56" stop-color="#b9bdc1"/><stop offset=".62" stop-color="#5a5f65"/><stop offset="1" stop-color="#e2e4e6"/></linearGradient>
<linearGradient id="bowl" x1=".1" y1="0" x2=".8" y2="1"><stop offset="0" stop-color="#6c7278"/><stop offset=".45" stop-color="#c6cacd"/><stop offset="1" stop-color="#f3f4f4"/></linearGradient>
<linearGradient id="tar" x1=".45" y1="0" x2=".55" y2="1"><stop offset=".30" stop-color="#5b616b" stop-opacity="0"/><stop offset=".52" stop-color="#3c4356" stop-opacity=".8"/><stop offset=".7" stop-color="#1b2033"/><stop offset=".86" stop-color="#0d0f18"/><stop offset="1" stop-color="#07080c"/></linearGradient>
<filter id="gr"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="3" seed="8"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .55 -.18"/></filter></defs><rect width="1366" height="1024" fill="url(#g)"/><rect width="1366" height="1024" filter="url(#gr)" opacity=".10"/><ellipse cx="420" cy="-60" rx="760" ry="330" fill="#ff8a66" opacity=".22" filter="url(#lg)"/>'''+b+'</svg>'
t='임금보다 먼저 한 술 뜨는 사람';t2='기미상궁의 마지막 겨울'; t3='설날 첫 방송, 밤 열 시'
css='.a{position:absolute;font-family:"Song Myung";color:#f3d9b8}.t1{left:112px;top:796px;font-size:46px;line-height:1.36;letter-spacing:.01em}.t3{right:112px;top:876px;font-size:32px;color:#e9b892}'
write('p-silver-spoon-stroke',css,svg+f'<p class="a t1">임금보다 먼저<br>한 술 뜨는 사람</p><p class="a t3">{t3}</p>',[face('Song Myung',400,t+t3)])
p=S+'/elements/p-silver-spoon-stroke/demo.html';h=open(p).read().replace('<title>견본','<title>은수저');open(p,'w').write(h)
