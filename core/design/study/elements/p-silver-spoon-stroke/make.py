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
def rod(d,w,n=0,lt=(-.24,-.24)):
    f='fill="none" stroke-linecap="round" stroke-linejoin="round"'
    o=f'<path d="{d}" {f} stroke="#2a0704" stroke-width="{w+3}" opacity=".55" filter="url(#sh)" transform="translate(12 16)"/>'
    for k,c in RAMP:
        o+=f'<path d="{d}" {f} stroke="{c}" stroke-width="{w*k:.1f}" transform="translate({w*(1-k)*lt[0]:.1f} {w*(1-k)*lt[1]:.1f})"/>'
    return o
W=29;b=''
# 은
b+=rod('M302 168A84 84 0 1 1 301.9 168Z',W)
b+=rod('M146 412H460',W)
b+=rod('M194 496V622H428',W)
# 수
b+=rod('M686 160C678 238 634 296 556 336',W)+rod('M690 226C716 278 756 312 812 334',W)
b+=rod('M528 418H846',W)
# 저
b+=rod('M930 186H1112',W)+rod('M1022 188C1016 282 976 350 902 398',W)+rod('M1026 280C1048 330 1072 366 1112 390',W)
b+=rod('M1118 300H1192',W)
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
b+=stick(1236,150,1216,884,25,12)+stick(1210,140,1206,900,25,12)
# 숟가락
sp='M668 434C668 432 706 432 706 434L700 640C700 668 712 676 730 694C768 730 782 776 772 832C762 888 730 926 687 926C644 926 612 888 602 832C592 776 606 730 644 694C662 676 674 668 674 640Z'
b+=f'<path d="{sp}" fill="#2a0704" opacity=".6" filter="url(#sh)" transform="translate(14 20)"/><path d="{sp}" fill="url(#hd)"/>'
b+='<path d="M687 690C648 706 618 758 618 812C618 872 648 910 687 910C726 910 756 872 756 812C756 758 726 706 687 690Z" fill="url(#bowl)"/><path d="M687 690C648 706 618 758 618 812C618 872 648 910 687 910C726 910 756 872 756 812C756 758 726 706 687 690Z" fill="url(#tar)" />'
b+='<path d="M640 742C628 768 624 800 630 838" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".75" filter="url(#s1)"/><path d="M745 780C750 820 742 862 718 888" fill="none" stroke="#9fb6e8" stroke-width="3.5" stroke-linecap="round" opacity=".55" filter="url(#s1)"/>'
svg='''<svg class="art" viewBox="0 0 1366 1024"><defs><radialGradient id="g" cx=".46" cy=".30" r=".95"><stop offset="0" stop-color="#c22a17"/><stop offset=".5" stop-color="#971509"/><stop offset="1" stop-color="#4a0703"/></radialGradient><filter id="sh" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="8"/></filter><filter id="lg" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="70"/></filter><filter id="s1"><feGaussianBlur stdDeviation="2"/></filter>
<linearGradient id="hd" x1="600" x2="776" y1="0" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#8b9197"/><stop offset=".38" stop-color="#9ba0a5"/><stop offset=".43" stop-color="#f7f8f8"/><stop offset=".49" stop-color="#ffffff"/><stop offset=".56" stop-color="#b9bdc1"/><stop offset=".62" stop-color="#5a5f65"/><stop offset="1" stop-color="#e2e4e6"/></linearGradient>
<linearGradient id="bowl" x1=".1" y1="0" x2=".8" y2="1"><stop offset="0" stop-color="#6c7278"/><stop offset=".45" stop-color="#c6cacd"/><stop offset="1" stop-color="#f3f4f4"/></linearGradient>
<linearGradient id="tar" x1=".45" y1="0" x2=".55" y2="1"><stop offset=".22" stop-color="#c9a35a" stop-opacity="0"/><stop offset=".36" stop-color="#b9853c" stop-opacity=".75"/><stop offset=".48" stop-color="#7b3a55" stop-opacity=".94"/><stop offset=".62" stop-color="#2b3566"/><stop offset=".8" stop-color="#11131f"/><stop offset="1" stop-color="#07080c"/></linearGradient>
<filter id="gr"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="3" seed="8"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .55 -.18"/></filter></defs><rect width="1366" height="1024" fill="url(#g)"/><rect width="1366" height="1024" filter="url(#gr)" opacity=".10"/><ellipse cx="420" cy="-60" rx="760" ry="330" fill="#ff8a66" opacity=".22" filter="url(#lg)"/>'''+b+'</svg>'
t='임금보다 먼저 한 술 뜨는 사람';t2='기미상궁의 마지막 겨울'; t3='설날 첫 방송, 밤 열 시'
css='.a{position:absolute;font-family:"Song Myung";color:#f3d9b8}.t1{left:130px;top:748px;font-size:35px;line-height:1.5;letter-spacing:.01em}.t3{left:130px;top:884px;font-size:22px;color:#e9b892}'
write('p-silver-spoon-stroke',css,svg+f'<p class="a t1">임금보다 먼저<br>한 술 뜨는 사람</p><p class="a t3">{t3}</p>',[face('Song Myung',400,t+t3)])
