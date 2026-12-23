"""「도형마을」 테두리 없이 나무토막 여섯 가지로만 짠 두뇌 놀이 제목. 네 글자가 네모 넷에 꼭 맞는다. python3 make.py"""
import os, sys, math
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H+'/../../teams/P/tools')
from logolib import *
# 한 칸 = 6x6, 단위 u. 모든 조각이 단위의 배수다
u = 66; g = 5       # 조각 사이 틈 = 단위의 7.5%
def R(x, y, w, h): return box(x*u+g/2, y*u+g/2, w*u-g, h*u-g)
def C(x, y, r): return Point(x*u, y*u).buffer(r*u-g/2, 64)
def T(*p): return Polygon([(a*u, b*u) for a, b in p]).buffer(-g/2, join_style='mitre')
RED, YEL, BLU, GRN, NAVY, PNK = '#f0493e', '#ffbf1f', '#2b7de9', '#19a974', '#22305c', '#ff93b2'
soft = lambda s, r=7: s.buffer(-r, 12).buffer(r, 12)
# (모양, 색)
do = [(R(0, 0, 6, 3.5).difference(box(2*u, 1.2*u, 5*u, 1.1*u+0)).difference(Point(2*u, 1.75*u).buffer(.55*u)), RED), (R(2.1, 3.5, 1.8, 1.25), NAVY), (R(0, 4.75, 6, 1.25), YEL)]
hy = [(R(1.35, 0, 1.3, .8), NAVY), (T((2, .75), (4, 2.1), (0, 2.1)), GRN), (C(2, 3.05, .95).difference(C(2, 3.05, .45)), YEL),
      (R(4.75, 0, 1.25, 4), BLU), (R(3.35, 2.1, 1.4, .72), RED), (R(3.35, 3.1, 1.4, .72), RED),
      (C(3, 5, 1).difference(Point(3*u, 5*u).buffer(.4*u)), PNK)]
hy[-1] = (scale(C(3, 5, 1), 2.2, 1).difference(Point(3*u, 5*u).buffer(.42*u)), PNK)
ma = [(R(0, 0, 3.7, 6).difference(box(1.15*u, 1.55*u, 1.4*u, 2.9*u)), BLU), (R(3.7, 0, 1.3, 6), YEL), (Polygon([(5*u+g/2, 2*u), *[(5*u+g/2+(1*u-g)*math.sin(t/30*math.pi), 3*u-1*u*math.cos(t/30*math.pi)) for t in range(31)], (5*u+g/2, 4*u)]), RED)]
eul = [(C(3, 1.05, 1.05).difference(Point(3*u, 1.05*u).buffer(.44*u)), GRN), (R(0, 2.1, 6, .95), NAVY),
       (U([R(0, 3.05, 6, .82), box(4.95*u, 3.2*u, 1.05*u-g/2, 1.5*u), R(0, 4.12, 6, .8), box(g/2, 4.3*u, 1.05*u, 1.5*u), R(0, 5.18, 6, .82)]), RED)]
SIDE = {RED: '#b32a24', YEL: '#d48c00', BLU: '#1a55ad', GRN: '#0d7a53', NAVY: '#131b3a', PNK: '#d95f8b', '#ffffff': '#b9ccd6', '#a8703c': '#74481f'}   # 옆면은 검정을 섞지 않고 같은 색의 짙은 쪽으로
def shade(c, k): return SIDE.get(c) or '#'+''.join('%02x' % max(0, min(255, round(int(c[i:i+2], 16)*k))) for i in (1, 3, 5))
def tint(c, t): return '#'+''.join('%02x' % round(int(c[i:i+2], 16)*(1-t)+255*t) for i in (1, 3, 5))
D = 26  # 토막 두께 = 단위의 39%
def draw(gs, ox, oy, k=1, r=0, lift={}):
    a = b = c = ''
    for i, (s, col) in enumerate(gs):
        s = soft(s, 6); dx, dy, rt = lift.get(i, (0, 0, 0)); s = translate(rotate(scale(s, k, k, origin=(0, 0)), rt), ox+dx, oy+dy)
        far = 1.9 if i in lift else 1
        a += path(translate(ext(s, D*.5, D), 10*far, 14*far), '#2a4a55', 'opacity=".22"')
        b += path(ext(s, D*.5, D), shade(col, .62))+path(ext(s, D*.5, 1).intersection(translate(s, D*.5, 1)), shade(col, .5), 'opacity="0"')
        q = s.difference(translate(s, 3.5, 4.5))
        c += path(s, col)+path(q, tint(col, .55), 'opacity=".9"')
    return a, b, c
CW = 6*u; gap = 90; GX = 112; X = (1366-2*CW-GX)/2-10; Y = (1024-2*CW-gap)/2-14
defs = grad('fl', (0, '#dff1ea'), (1, '#c3e3da'))
A = B_ = C_ = ''
for gs, cx, cy, lf in ((do, 0, 0, {}), (hy, 1, 0, {}), (ma, 0, 1, {}), (eul, 1, 1, {})):
    a, b, c = draw(gs, X+cx*(CW+GX), Y+cy*(CW+gap), lift=lf); A += a; B_ += b; C_ += c
bg = '<rect width="1366" height="1024" fill="url(#fl)"/>'
# 바닥: 마을 지도. 길은 글자 사이 틈과 같은 폭
road = '#f7fbf5'
bg += '<path d="M%d 0V1024M0 %dH1366" stroke="%s" stroke-width="%d" fill="none"/>' % (683, 512, road, 62)
bg += '<path d="M683 0V1024M0 512H1366" stroke="#b9d8cf" stroke-width="4" stroke-dasharray="20 18" fill="none"/>'
def mini(x, y, k, *it):
    o = ''
    for s, c in it:
        s = translate(scale(s, k, k, origin=(0, 0)), x, y); o += path(translate(ext(s, 6, 12), 6, 8), '#2a4a55', 'opacity=".2"')+path(ext(s, 6, 12), shade(c, .62))+path(s, c)
    return o
hs = lambda a, b: [(box(0, 60, 90, 70).difference(box(32, 90, 26, 40)), a), (pl((-8, 60), (45, 8), (98, 60)), b)]
tr = lambda a: [(box(18, 62, 14, 50), '#a8703c'), (Point(25, 36).buffer(36), a)]
tr2 = lambda a: [(box(18, 82, 14, 34), '#a8703c'), (pl((-14, 84), (25, 0), (64, 84)), a)]
bg += mini(66, 96, 1, *hs(PNK, NAVY))+mini(48, 300, .9, *tr(GRN))+mini(124, 330, .8, *tr2(GRN))+mini(1220, 110, 1, *tr2(GRN))+mini(1200, 300, 1, *hs(YEL, RED))+mini(60, 640, 1, *hs('#ffffff', BLU))+mini(110, 850, .95, *tr(GRN))+mini(1216, 640, .95, *tr(GRN))+mini(1280, 676, .7, *tr2(GRN))+mini(1204, 830, 1, *hs(PNK, GRN))
open(H+'/demo.html', 'w').write(page('도형마을', defs, bg+A+B_+C_, bg='#c3e3da'))
W2 = 2*CW+gap; pad = 34
open(H+'/icon.svg', 'w').write(icon(defs, '<rect x="-200" y="-200" width="1800" height="1500" fill="#d5ece4"/>'+A+B_+C_, '%.0f %.0f %.0f %.0f' % (X-pad+6, Y-pad+12-(GX-gap)/2, W2+GX-gap+2*pad, W2+GX-gap+2*pad)))
