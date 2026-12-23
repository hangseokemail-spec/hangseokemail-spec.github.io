"""「파도칩」 낱말 전체를 물결 틀에 넣어 휜 과자 봉지 제목. 색 둘, 빛 없음, 떨어진 그림자. python3 make.py"""
import os, sys, math, random, numpy as np, shapely
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H+'/../../teams/P/tools')
from logolib import *
def fl(x1, y1, x2, y2, w, a, b):
    """나팔 획: 끝 a, b배로 벌어지고 허리가 잘록하다"""
    l = math.hypot(x2-x1, y2-y1); ux, uy = (x2-x1)/l, (y2-y1)/l; nx, ny = -uy, ux; L, R = [], []
    for i in range(41):
        t = i/40; k = 1+(a-1)*max(0, 1-t/.55)**2.2+(b-1)*max(0, (t-.45)/.55)**2.2; h = w/2*k; x, y = x1+(x2-x1)*t, y1+(y2-y1)*t
        L.append((x+nx*h, y+ny*h)); R.append((x-nx*h, y-ny*h))
    return Polygon(L+R[::-1]).buffer(0)
# 곧은 틀 0..1000 x 0..340 에서 짜고 나중에 휜다
pa = [fl(4, 50, 228, 44, 58, 1.22, 1.15), fl(-6, 268, 236, 256, 62, 1.25, 1.1), fl(78, 60, 82, 262, 54, 1, 1.1), fl(156, 60, 150, 262, 54, 1, 1.1), fl(292, -14, 292, 350, 70, 1.35, 1.25), fl(300, 158, 372, 158, 56, 1, 1.3)]
do = [fl(412, 38, 650, 38, 60, 1, 1.25), box(412, 20, 68, 170), fl(412, 180, 660, 180, 58, 1, 1.3), fl(536, 196, 536, 300, 66, 1, 1.1), fl(376, 306, 700, 306, 64, 1.4, 1.4)]
ch = [fl(796, -42, 846, -26, 44, 1.25, 1.1), fl(724, 40, 906, 34, 52, 1.25, 1.2), fl(826, 40, 730, 160, 58, 1, 1.25), fl(806, 84, 890, 158, 54, 1, 1.25), fl(976, -40, 976, 174, 70, 1.3, 1.2),
      fl(764, 206, 764, 357, 60, 1.3, 1), fl(962, 200, 962, 357, 60, 1.3, 1), box(764, 238, 198, 44), box(734, 306, 258, 51)]
word = rnd(U(pa+do+ch), 7)
def bend(s, amp=64, tilt=-60, k=1.0):
    """위 가장자리와 아래 가장자리가 서로 다른 물결을 탄다"""
    s = shapely.segmentize(s, 7)
    def f(c):
        x, y = c[:, 0], c[:, 1]; t = x/1000
        top = 120-amp*np.sin(t*2*math.pi*.98+.35)+tilt*t; bot = 520-amp*1.15*np.sin(t*2*math.pi*.98+.05)+tilt*t+40*np.sin(t*math.pi)
        return np.c_[183+x*k, top+(bot-top)*(y+0)/340]
    return shapely.transform(s, f)
W = translate(bend(word), 0, 92)
gap, sh = 9, 26
drop = translate(out(W, 3), 25, 29).difference(out(W, gap)).buffer(-5).buffer(5)
drop = U([g for g in polys(drop) if g.area > 1500])      # 떨어진 그림자: 틈 13(획의 20%)
mul = '<linearGradient id="mu" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#e8b26a"/><stop offset=".1" stop-color="#fff"/><stop offset=".84" stop-color="#fff"/><stop offset="1" stop-color="#e6ae62"/></linearGradient>'
defs = mul+grad('bag', (0, '#ffd21f'), (1, '#ffb800'))+'<linearGradient id="lt" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".08" stop-color="#fff" stop-opacity=".3"/><stop offset=".2" stop-color="#fff" stop-opacity="0"/></linearGradient>'
bagp = 'M96-30C120 90 84 260 92 470C100 700 82 860 104 1060H1262C1286 860 1264 700 1274 470C1282 260 1246 90 1270-30Z'
bg = '<rect width="1366" height="1024" fill="#ff8fa8"/><path d="%s" fill="#c9506e" transform="translate(26 14)" opacity=".5"/><clipPath id="bc"><path d="%s"/></clipPath><path d="%s" fill="url(#bag)"/>' % (bagp, bagp, bagp)
# 봉지 아래: 파도 두 장(남색, 흰 거품)
def sea(y, a, n, ph, c):
    w = 1500/n; p = 'M-60 1100V%d' % y
    for i in range(n): x = -60+i*w+ph; p += 'C%.0f %.0f %.0f %.0f %.0f %.0fS%.0f %.0f %.0f %.0f' % (x+w*.2, y, x+w*.3, y-a, x+w*.5, y-a, x+w*.8, y, x+w, y)
    return '<path d="%sV1100Z" fill="%s"/>' % (p, c)
# 감자칩: 골이 진 타원
def chip(x, y, r, t, k=1):
    o = '<g transform="translate(%d %d) rotate(%d) scale(%s)"><path id="c" d="M-150 12C-150-60-70-104 10-100S152-50 150 12S70 104-12 98S-150 74-150 12Z" fill="#d98412"/><path d="M-150 0C-150-72-70-116 10-112S152-62 150 0S70 92-12 86S-150 62-150 0Z" fill="#ffd970"/>' % (x, y, t, k)
    for i, xx in enumerate(range(-120, 130, 34)):
        h = 98*math.sqrt(max(0, 1-(xx/152)**2)); o += '<path d="M%d %.0fQ%d -10 %d %.0f" fill="none" stroke="#f0a62e" stroke-width="13" stroke-linecap="round"/>' % (xx, -h+4-8, xx+16, xx, h-22)
    for a, b in ((-70, -40), (30, 40), (74, -30), (-26, 30), (6, -64)): o += '<circle cx="%d" cy="%d" r="5.5" fill="#3a9b57"/>' % (a, b)
    return o+'</g>'
low = sea(800, 62, 3, 40, '#fff')+sea(824, 62, 3, 40, '#123c9c')+chip(430, 884, 0, -14, 1.0)+chip(930, 876, 0, 11, 1.06)+chip(684, 830, 0, -3, 1.12)+sea(936, 40, 5, -60, '#fff')+sea(954, 40, 5, -60, '#e6332a')
red = '#e6332a'; blue = '#123c9c'
seal = '<g fill="none" stroke="%s" stroke-width="5" opacity=".55">%s</g>' % ('#d98a00', ''.join('<path d="M80 %dH1290"/>' % y for y in range(8, 58, 13)))
over = '<g clip-path="url(#bc)" style="isolation:isolate"><rect width="1366" height="1024" fill="url(#bag)"/>%s%s<path d="%s" fill="url(#mu)" style="mix-blend-mode:multiply"/><path d="%s" fill="url(#lt)"/></g>' % (low, seal, bagp, bagp)
crease = ''.join('<path d="%s" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" opacity=".45"/>' % p for p in ('M150 96C162 150 154 210 142 270', 'M150 640C160 690 156 730 146 770'))
logo = path(drop, red)+path(W, blue)
import subprocess
FF = subprocess.run(['python3', H+'/../../teams/P/tools/gf.py', 'Do Hyeon', '400', '바람에 말린 감자, 72그램'], capture_output=True, text=True, check=True).stdout
foot = '<text x="683" y="1002" text-anchor="middle" font-family="Do Hyeon" font-size="46" fill="#fff">바람에 말린 감자, 72그램</text>'
open(H+'/demo.html', 'w').write(page('파도칩', defs, bg+over+logo+foot, css=FF, bg='#ff8fa8'))
# 아이콘: '파' 한 글자를 같은 물결에서
w1 = shapely.segmentize(rnd(U(pa), 7), 7); w1 = shapely.transform(w1, lambda c: np.c_[c[:, 0], c[:, 1]*1.02+26*np.sin(c[:, 0]/372*math.pi*1.7)])
dr = translate(out(w1, 2), 20, 22).difference(out(w1, 13)); x0, y0, x1, y1 = U([w1, dr]).bounds; z = max(x1-x0, y1-y0)+60; X, Y = (x0+x1-z)/2, (y0+y1-z)/2
open(H+'/icon.svg', 'w').write(icon(defs, '<rect x="-300" y="-300" width="1200" height="1200" fill="#ffc915"/>'+path(dr, red)+path(w1, blue), '%.0f %.0f %.0f %.0f' % (X, Y, z, z)))
