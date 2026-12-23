"""「번개섬」 모서리마다 면을 깎은 모험 제목. ㅐ의 둘째 기둥이 번개다. python3 make.py"""
import os, sys, math, random
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H+'/../../teams/P/tools')
from logolib import *
def slab(x1, y1, x2, y2, w, a=0, b=0, fa=1.12, fb=1.12):
    """끝이 살짝 벌어지는 판자 획. a, b는 끝을 비스듬히 자르는 양"""
    l = math.hypot(x2-x1, y2-y1); ux, uy = (x2-x1)/l, (y2-y1)/l; nx, ny = -uy, ux; h = w/2; f = h*fa; g = h*fb
    return pl((x1+nx*f+ux*a, y1+ny*f+uy*a), (x1+nx*h+ux*w*.6, y1+ny*h+uy*w*.6), (x2+nx*h-ux*w*.6, y2+ny*h-uy*w*.6), (x2+nx*g-ux*b, y2+ny*g-uy*b),
              (x2-nx*g+ux*b, y2-ny*g+uy*b), (x2-nx*h-ux*w*.6, y2-ny*h-uy*w*.6), (x1-nx*h+ux*w*.6, y1-ny*h+uy*w*.6), (x1-nx*f-ux*a, y1-ny*f-uy*a))
W = 62
# 번 (0..370, 0..430)
beon = U([pl((4, -16), (80, 2), (73, 82), (165, 82), (158, 6), (234, -10), (227, 96), (297, 96), (296, -40), (368, -14), (364, 304), (292, 282), (297, 148), (227, 148), (227, 238), (11, 238), (11, 82)).difference(box(73, 134, 92, 50)),
          pl((26, 262), (98, 286), (95, 368), (384, 368), (366, 436), (33, 436))])
# 개 (0..380)
bolt = pl((330, -58), (420, -58), (384, 128), (440, 128), (322, 470), (346, 220), (292, 220))
gae = U([pl((-4, -12), (0, -2), (194, -2), (208, -14), (188, 66), (138, 342), (62, 322), (120, 58), (0, 58), (-8, 72)), slab(248, -10, 248, 396, 60, 12, 10), slab(248, 172, 336, 172, 50, 0, 0, 1, 1)])
# 섬 (0..380)
seom = U([pl((112, -44), (192, -26), (174, 60), (268, 218), (206, 262), (138, 142), (66, 246), (-4, 212), (92, 40)), slab(338, -26, 338, 262, 66, 12, 6), slab(240, 112, 338, 112, 50, 0, 0, 1.12, 1),
          box(26, 276, 348, 160).difference(box(90, 330, 220, 50))])
def warp(s, f):
    from shapely.ops import transform
    return transform(lambda x, y: tuple(zip(*[f(a, b) for a, b in zip(x, y)])) if hasattr(x, '__iter__') else f(x, y), s)
X0, X1 = 120, 1246
def env(x, y):
    """위는 활처럼 솟고 아래는 가운데가 올라간 배 모양. 가장자리 글자가 1.18배 크다"""
    t = (x-683)/563; k = 1+.20*t*t
    return 683+(x-683)*1.0, 400+(y-400)*k - 34*(1-t*t)
def put(s, ox): return warp(translate(scale(s, .94, .96, origin=(0, 0)), ox, 186), env)
L = [put(beon, 120), put(gae, 503), put(seom, 904)]; B = put(bolt, 503)
al = U(L); full = U([al, B])
r1 = out(full, 12, 'mitre'); r1e = ext(r1, 0, 44); r2 = out(r1e, 11, 'mitre'); 
def mix(a, b, t): return '#'+''.join('%02x' % round(int(a[i:i+2], 16)*(1-t)+int(b[i:i+2], 16)*t) for i in (1, 3, 5))
def lum(pal):
    def f(nx, ny):
        v = max(-1, min(1, -(nx*.42+ny*.91)))   # 빛은 위에서 조금 왼쪽
        i = (v+1)/2*(len(pal)-1); k = min(int(i), len(pal)-2); return mix(pal[k], pal[k+1], i-k)
    return f
gold = ['#7a3a08', '#b4610f', '#e6951c', '#ffd23e', '#fff6c2']; ice = ['#1466c9', '#2f9cf0', '#7fdcff', '#d6fbff', '#ffffff']
top = lambda s, D: s.buffer(-D, join_style='mitre', mitre_limit=2.2)
defs = grad('face', (0, '#ffe574'), (.5, '#ffc02a'), (1, '#f08a12'))+grad('sea', (0, '#0f5f6e'), (1, '#06303f'))+grad('sk', (0, '#0b2b4a'), (.55, '#1b6f86'), (1, '#f3b765'))+grad('side', (0, '#4c1f0a'), (1, '#220c06'))+grad('bf', (0, '#fff'), (1, '#9fe9ff'))+'<radialGradient id="gl"><stop offset="0" stop-color="#eafcff" stop-opacity=".95"/><stop offset="1" stop-color="#7fdcff" stop-opacity="0"/></radialGradient>'
def body(ls, b, D=17):
    o = path(r2, '#fff1cf')+path(r1e, 'url(#side)')+path(r1, '#33130a')
    for s in ls:
        o += facets(s, D, lum(gold))+'<path d="%s" fill="url(#face)"/>' % d(top(s, D))
        t = top(s, D)
        o += path(t.difference(translate(t, 2.5, 4)), '#fffbe0')       # 깎은 턱의 실빛
    # 나뭇결 같은 정 자국: 글자마다 넷만
    random.seed(5)
    for s in ls:
        t = top(s, D+2); a, y0, c, y1 = t.bounds; n = 0
        for _ in range(60):
            x, y = random.uniform(a, c), random.uniform(y0+100, y1); q = pl((x, y), (x+26, y-5), (x+30, y), (x+4, y+5))
            if t.contains(q): o += path(q, '#c96c10', 'opacity=".75"')+path(translate(q, 0, 4).difference(q), '#fff0a0', 'opacity=".8"'); n += 1
            if n > 4: break
    rb = out(b, 9, 'mitre'); o += path(rb, '#0b2b4a')+facets(b, 13, lum(ice))+'<path d="%s" fill="url(#bf)"/>' % d(top(b, 13)); return o
bg = '<rect width="1366" height="1024" fill="url(#sk)"/>'
# 먹구름: 각진 덩어리 셋
def cloud(x, y, k, c): return '<path transform="translate(%d %d) scale(%s)" d="M0 60L40 10L110 22L150-30L250-22L290 14L380 0L430 60L390 84L300 76L240 96L150 80L70 92Z" fill="%s"/>' % (x, y, k, c)
bg += cloud(-90, 90, 1.5, '#0d3a57')+cloud(880, 40, 1.5, '#0d3a57')+cloud(300, 26, 1.7, '#124b67')+cloud(-60, 24, 1.1, '#1a5d78')+cloud(1010, 130, 1.1, '#1a5d78')
bg += '<path d="M640-20L700 120L664 128L742 262L620 150L662 140L600-20Z" fill="#dff9ff" opacity=".0"/><circle cx="800" cy="330" r="430" fill="url(#gl)" opacity=".55"/>'
# 섬과 바다
bg += '<path d="M330 760L430 640L500 668L590 560L668 610L720 500L812 610L880 588L960 690L1050 700L1130 770Z" fill="#134a5b"/><path d="M590 560L668 610L720 500L700 640L640 700L560 690Z" fill="#1f6f7b"/>'
def wave(y, amp, n, c, ph, foam):
    p = 'M-40 1040V%d' % y; f = 'M-40 %d' % y; w = 1460/n
    for i in range(n+2):
        x = -40+i*w+ph; seg = 'C%.0f %.0f %.0f %.0f %.0f %.0fL%.0f %.0f' % (x+w*.35, y, x+w*.55, y-amp, x+w*.8, y-amp, x+w, y); p += seg; f += seg
    return '<path d="%sV1040Z" fill="%s"/><path d="%s" fill="none" stroke="%s" stroke-width="7" stroke-linejoin="round"/>' % (p, c, f, foam)
sea = wave(770, 34, 9, '#14707b', 0, '#7fd8d0')+wave(842, 46, 7, '#0e5566', -60, '#4fb6b6')+wave(926, 56, 6, '#083a4c', -20, '#2d8d97')
# 돛단배 하나: 크기를 알려 준다
boat = '<g transform="translate(250 846) rotate(-6) scale(1.12)" stroke="#220c06" stroke-width="7" stroke-linejoin="round"><path d="M0 4V-168" stroke-width="10"/><path d="M8-160C86-122 96-62 84-22Q44-8 8-20Z" fill="#fff1cf"/><path d="M38-132C74-98 78-58 70-20L46-17C54-58 52-98 38-132Z" fill="#e6432e" stroke="none"/><path d="M8-160C86-122 96-62 84-22Q44-8 8-20Z" fill="none"/><path d="M-8-138Q-24-70-70-24Q-34-14-8-20Z" fill="#fff1cf"/><path d="M0-168l-34-12l34-14z" fill="#e6432e"/><path d="M-96-8Q0 10 104-14Q96 34 62 50H-52Q-84 34-96-8Z" fill="#a04a18"/><path d="M-90 10Q0 28 98 6" fill="none" stroke="#e6951c" stroke-width="6"/></g>'
rain = ''.join('<path d="M%d %dl-16 52" stroke="#bfeef5" stroke-width="4" stroke-linecap="round" opacity=".28"/>' % (random.randint(0, 1400), random.randint(0, 760)) for _ in range(46))
open(H+'/demo.html', 'w').write(page('번개섬', defs, bg+rain+sea.split('<path d="M-40 1040V842')[0]+body(L, B)+'<path d="M-40 1040V842'+sea.split('<path d="M-40 1040V842')[1].replace('<path d="M-40 1040V926', boat+'<path d="M-40 1040V926'), bg='#06303f'))
# 아이콘: 가운데 글자(개)와 번개만, 깎은 면을 두껍게
r1 = out(U([L[1], B]), 18, 'mitre'); r1e = ext(r1, 0, 40); r2 = out(r1e, 18, 'mitre')
open(H+'/icon.svg', 'w').write(icon(defs, '<rect x="380" y="0" width="700" height="800" fill="#17657d"/><circle cx="780" cy="330" r="330" fill="url(#gl)"/>'+body([L[1]], B, 20), '432 60 590 590'))
