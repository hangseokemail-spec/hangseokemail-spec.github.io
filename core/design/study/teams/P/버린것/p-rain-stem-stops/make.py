import os,sys;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../teams/P/tools'))
from title_lib import *
rng=random.Random(5)
W=13;base=742
# (x) 줄 목록: 직접 그린 가는 글자
top={'비':-20,'가':150,'치':330,'면':470}
V=[];Hh=[];O=[]
def v(x,y0,y1):V.append((x,y0,y1))
def p(d):O.append(d)
# 비 x 120~300
v(122,-20,base-70);v(214,-20,base-70);p(f'M122 {base-70}H214');p(f'M122 {base-150}H214');v(292,-20,base+40)
# 가 x 370~560
p(f'M372 {base-222}H462C462 {base-150} 432 {base-85} 366 {base-46}');v(520,168,base+40);p(f'M520 {base-120}H572')
# 그 x 680~880
p(f'M692 {base-222}H834C834 {base-160} 830 {base-110} 818 {base-62}');p(f'M654 {base-6}H874')
# 치 x 940~1100
p(f'M984 {base-262}H1030');p(f'M946 {base-204}H1070');p(f'M1008 {base-204}C1004 {base-130} 976 {base-76} 928 {base-40}');p(f'M1010 {base-138}C1022 {base-98} 1044 {base-68} 1080 {base-48}');v(1122,338,base+40)
# 면
p(f'M1204 {base-222}H1268V{base-126}H1204Z');v(1322,452,base-58);p(f'M1268 {base-196}H1322');p(f'M1268 {base-150}H1322');p(f'M1214 {base-54}V{base+34}H1330')
shift=-38
d=''.join(O)+''.join(f'M{x} {a}V{b}' for x,a,b in V)
rain=''
for i in range(330):
    x=rng.random()**1.75*1180;dens=1-x/1180
    y=rng.uniform(-120,base+60-60*rng.random());l=rng.uniform(60,340)*(0.35+dens);y1=min(y+l,base+40)
    if any(abs(x-vx)<11 and y1>va for vx,va,vb in V):continue
    rain+=f'<path d="M{x:.0f} {y:.0f}V{y1:.0f}" stroke-width="{rng.choice([1,1.4,2.2])}" opacity="{(.16+.5*rng.random()*dens):.2f}"/>'
rip=''
for i in range(26):
    x=rng.random()**1.6*980+20;y=rng.uniform(base+75,1000);r=rng.uniform(14,70)*(.6+(y-base)/300)
    o=(1-x/1100)*.65
    for k in(1,.62,.3): rip+=f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{r*k:.0f}" ry="{r*k*.2:.1f}" opacity="{o*(1.15-k*.6):.2f}"/>'
svg=f'''<svg class="art" viewBox="0 0 1366 1024"><defs><linearGradient id="s" x1="0" y1=".2" x2="1" y2=".55"><stop offset="0" stop-color="#2f4a63"/><stop offset=".38" stop-color="#5b7f97"/><stop offset=".66" stop-color="#b6bcb6"/><stop offset=".84" stop-color="#f3c79c"/><stop offset="1" stop-color="#f7a86f"/></linearGradient><linearGradient id="r" x1="0" y1=".2" x2="1" y2=".4"><stop offset="0" stop-color="#1f3549"/><stop offset=".45" stop-color="#4d6d82"/><stop offset=".75" stop-color="#b79f8e"/><stop offset="1" stop-color="#e98f58"/></linearGradient><linearGradient id="m" x1="0" y1="{base+44}" x2="0" y2="1010" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff" stop-opacity=".62"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="mk"><rect y="{base+44}" width="1366" height="300" fill="url(#m)"/></mask><filter id="w" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".006 .09" numOctaves="2" seed="4"/><feDisplacementMap in="SourceGraphic" scale="26" xChannelSelector="R" yChannelSelector="G"/></filter></defs>
<rect width="1366" height="1024" fill="url(#s)"/><rect y="{base+46}" width="1366" height="300" fill="url(#r)"/>
<g fill="none" stroke="#fff">{rain}</g><g mask="url(#mk)"><path filter="url(#w)" d="{d}" transform="translate(0 {2*base+92}) scale(1 -1)" fill="none" stroke="#fff" stroke-width="{W}"/></g><g fill="none" stroke="#fff" stroke-width="1.6">{rip}</g>
<path d="{d}" fill="none" stroke="#fffdf8" stroke-width="{W}" stroke-linejoin="miter" stroke-linecap="square"/></svg>'''
t='우산을 접는 데 여섯 해가 걸렸다';t2='4월, 비 오는 날 먼저 봅니다'
css='.a{position:absolute;font-family:"Gowun Dodum";color:#4a2a1c}.t1{right:44px;top:62px;font-size:27px;line-height:1.55;text-align:right;letter-spacing:-.01em}.t2{right:44px;bottom:48px;font-size:22px;color:#4a2413}'
write('p-rain-stem-stops',css,svg+f'<p class="a t1">우산을 접는 데<br>여섯 해가 걸렸다</p><p class="a t2">{t2}</p>',[face('Gowun Dodum',400,t+t2)])
