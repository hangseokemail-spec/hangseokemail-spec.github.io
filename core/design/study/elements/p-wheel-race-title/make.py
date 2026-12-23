"""「쌩쌩! 골목 그랑프리」 받침 ㅇ이 바퀴인 경주 제목. 글꼴 없이 길로만. python3 make.py (teams/P/tools/logolib.py 필요)"""
import os, sys, math, random
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H+'/../../teams/P/tools')
from logolib import *
G = 640  # 바퀴가 닿는 땅
def ssaeng(ox, k, tail):
    """쌩: 위 획은 앞으로 18도 눕고 바퀴는 눕지 않는다"""
    s = U([para(88, 0, 24, 236, 58, 54), para(66, 92, 122, 236, 48, 60),
           para(246, 0, 182, 236, 58, 54), para(224, 92, 280, 236, 48, 60),
           box(326, -40, 52, 290), box(412, -40, 56, 330), box(370, 84, 50, 52)])
    if tail:  # 첫 획이 뒤로 길게 끌린다
        s = U([s, pl((20, 180), (60, 180), (50, 236), (-165, 236), (-70, 214))])
    s = skew(s, xs=-14, origin=(0, 300))
    s = scale(s, k, k, origin=(0, 0))
    R = 122*k; w = (ox+205*k, G-R)
    return translate(s, ox, G-R-R-232*k-6*k), w, R
a, wa, ra = ssaeng(196, .84, True)
b, wb, rb = ssaeng(640, 1.04, False)
bang = translate(skew(U([pl((0, 0), (92, 0), (66, 250), (16, 250)), ]), xs=-17), 1190, 190)
bang = scale(bang, .86, 1.05, origin=(1190, 190))
dot = Point(1152, 540).buffer(36)
L = U([a, b, bang])
W = [(wa, ra), (wb, rb)]
tires = U([Point(*w).buffer(r, 48) for w, r in W])
core = U([L, dot])
r1 = U([out(core, 15, 'mitre'), tires])            # 남색 첫 테: 획(60)의 25%
r1e = ext(r1, 0, 20)
r2 = out(r1e, 13)                                   # 흰 둘째 테 22%
r3 = ext(out(r2, 9), 10, 22)                        # 빨간 셋째 테 15% + 두께
horizon = lambda top, bot, y: ''
defs = (grad('sky', (0, '#1f7fe0'), (1, '#8fe0f5')) + '<linearGradient id="f" gradientUnits="userSpaceOnUse" x1="0" y1="190" x2="0" y2="520"><stop offset="0" stop-color="#fff9a8"/><stop offset=".42" stop-color="#ffd91c"/><stop offset=".56" stop-color="#ffb000"/><stop offset=".56" stop-color="#ff6a13"/><stop offset="1" stop-color="#ff3d2e"/></linearGradient>'
        + grad('rd', (0, '#4a4f6b'), (1, '#2d3049')) + '<clipPath id="cl"><path d="%s"/></clipPath>' % d(core))
def wheel(w, r):
    x, y = w; o = [path(Point(x, y).buffer(r), '#17193a')]
    for i in range(22):  # 홈
        t = i*math.tau/22; o.append(path(rotate(box(x-4, y-r, 8, r*.09), t, origin=(x, y), use_radians=True), '#4b5089'))
    o.append(path(ring(x, y, r*.84, r*.37), '#ffd91c'))                       # 읽히는 ㅇ: 글자와 같은 노랑
    o.append(path(ring(x, y, r*.84, r*.37).intersection(box(x-r, y+r*.05, 2*r, r)), '#ff6a13'))
    o.append(path(shine(ring(x, y, r*.84, r*.37), r*.07, r*.06, r*.09), '#fffbd0'))
    o.append(path(Point(x, y).buffer(r*.4), '#17193a'))
    for i in range(5):
        t = i*math.tau/5+.3; o.append(path(rotate(pl((x-r*.05, y-r*.36), (x+r*.05, y-r*.36), (x+r*.1, y), (x-r*.1, y)), t, origin=(x, y), use_radians=True), '#dfe6ff'))
    o.append(path(Point(x, y).buffer(r*.13), '#ff3d2e')); return ''.join(o)
logo = ''.join([path(r3, '#e01e37'), path(r2, '#fff'), path(r1e, '#0d0f2b'), path(r1, '#1b1e4b'), path(core, 'url(#f)'),
    path(shine(core, 6, 6, 8, 1.5), '#fff', 'opacity=".92"'),
    path(core.difference(translate(core, -5, -7)), '#b3132b', 'opacity=".55" clip-path="url(#cl)"'), wheel(*W[0]), wheel(*W[1])])
# 부제: 같은 길 방식으로 그린 골목 그랑프리
def small():
    T = 13; q = []
    def add(ps, x): q.append(translate(U([LineString(p).buffer(T/2, cap_style='flat', join_style='mitre') for p in ps]), x, 0))
    v = lambda x, y, X, Y: [(x, y), (X, Y)]
    gol = [[(8, 8), (64, 8), (64, 34)], v(36, 26, 36, 44), v(0, 44, 72, 44), [(8, 65), (64, 65), (64, 86), (10, 86), (10, 107), (68, 107)]]
    mok = [[(12, 8), (60, 8), (60, 34), (12, 34), (12, 0)], v(36, 34, 36, 50), v(0, 50, 72, 50), [(8, 68), (62, 68), (62, 100)]]
    geu = [[(8, 14), (62, 14), (60, 66)], v(0, 84, 74, 84)]
    rang = [[(4, 8), (42, 8), (42, 26), (6, 26), (6, 46), (46, 46)], v(62, 0, 62, 56), v(62, 26, 80, 26)]
    peu = [v(4, 10, 68, 10), v(4, 58, 68, 58), v(22, 10, 24, 58), v(50, 10, 48, 58), v(0, 84, 74, 84)]
    ri = [[(4, 10), (46, 10), (46, 40), (6, 40), (6, 74), (52, 74)], v(70, 0, 70, 100)]
    for ps, x in ((gol, 0), (mok, 88), (geu, 206), (rang, 296), (peu, 392), (ri, 484)): add(ps, x)
    q.append(translate(ring(40, 77, 24, 15), 296, 0))
    return U(q)
sm = translate(skew(scale(small(), 1.0, .95, origin=(0, 0)), xs=-17, origin=(0, 50)), 560, 728)
pb = skew(box(500, 702, 660, 142), xs=-17, origin=(800, 770))
pb = scale(pb, 1.16, 1.16, origin=(830, 702)); sm = scale(sm, 1.16, 1.16, origin=(830, 702))
plate = path(ext(out(pb, 10, 'mitre'), 6, 14), '#0d0f2b') + path(pb, '#fff') + path(pb.intersection(box(300, 841, 1000, 60)), '#ffd91c') + path(sm, '#1b1e4b')
random.seed(4)
bgs = '<rect width="1366" height="1024" fill="url(#sky)"/>'
for x, y, w, c in [(60, 120, 330, .5), (930, 70, 420, .55), (520, 40, 200, .35)]:
    bgs += '<g fill="#fff" opacity="%s"><rect x="%d" y="%d" width="%d" height="26" rx="13"/><rect x="%d" y="%d" width="%d" height="26" rx="13"/></g>' % (c, x, y, w, x+60, y+34, w*.6)
# 골목: 집 윤곽 두 겹, 한 색만(제목과 다투지 않게)
def town(seed, base, col, win, lo, hi, z):
    random.seed(seed); x, o = -30, ''
    while x < 1366:
        w = random.randint(int(110*z), int(190*z)); h = random.randint(lo, hi); y = base-h; k = random.randint(0, 2)
        top = 'M%d %dl%d-%d l%d %dV%dh-%dz' % (x, y, w/2, 52*z, w/2, 52*z, base+20, w) if k == 0 else 'M%d %dv-22h%dv22V%dh-%dz' % (x, y, w, base+20, w) if k == 1 else 'M%d %dv-60h40v60h%dV%dh-%dz' % (x, y, w-40, base+20, w)
        o += '<path d="%s" fill="%s"/>' % (top, col)
        for a in range(int(x+20*z), int(x+w-36*z), int(44*z)):
            for b in range(int(y+24*z), base-40, int(56*z)): o += '<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (a, b, 22*z, 28*z, win)
        x += w+random.choice([0, 0, 26])
    return o
bgs += town(3, 655, '#56b2ee', '#8fd3f7', 190, 330, .8)+town(9, 655, '#2f7fd0', '#ffe58a', 90, 190, 1.05)
bgs += '<rect y="655" width="1366" height="369" fill="url(#rd)"/>'
n = 0
for x in range(-80, 1400, 76): bgs += '<path d="M%d 655h76l-14 26h-76z" fill="%s"/>' % (x, '#fff' if n % 2 else '#ff3d2e'); n += 1
bgs += ''.join('<path d="M%d %dh%dl-18 %dh-%dz" fill="#fff" opacity=".%d"/>' % p for p in [(60, 940, 210, 20, 210, 85), (470, 940, 210, 20, 210, 85), (880, 940, 210, 20, 210, 85), (1270, 940, 210, 20, 210, 85)])
dust = ''.join('<circle cx="%d" cy="%d" r="%d" fill="#fff" opacity=".9"/>' % p for p in [(206, 632, 30), (168, 640, 24), (240, 640, 22), (120, 646, 15), (88, 640, 8), (640, 648, 24), (606, 650, 16), (672, 650, 18)])
open(H+'/demo.html', 'w').write(page('쌩쌩! 골목 그랑프리', defs, bgs+dust+logo+plate, bg='#2d3049'))
one = '<rect x="0" y="-100" width="1400" height="900" fill="#2a8fe6"/><rect y="640" width="1400" height="260" fill="#2d3049"/><path d="M500 330l800-140v90L500 450z" fill="#7fd6f7" opacity=".5"/>'
# 아이콘에는 한 글자(쌩)와 바퀴만 남긴다
ic = translate(b, 0, 0); r1i = U([out(ic, 17, 'mitre'), Point(*wb).buffer(rb)])
one += path(ext(out(ext(r1i, 0, 20), 24), 8, 16), '#e01e37') + path(out(ext(r1i, 0, 20), 16), '#fff') + path(ext(r1i, 0, 20), '#0d0f2b') + path(r1i, '#1b1e4b') + path(ic, 'url(#f)') + path(shine(ic, 6, 6, 8, 1.5), '#fff') + wheel(*W[1])
open(H+'/icon.svg', 'w').write(icon(defs, one, '596 60 680 680'))
