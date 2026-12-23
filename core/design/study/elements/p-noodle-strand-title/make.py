"""「호로록」 면발 네 가닥으로 쓴 요리 놀이 제목. 획 하나가 그릇에서 올라와 젓가락에 걸린다. python3 make.py"""
import os, sys, math, random
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H+'/../../teams/P/tools')
from logolib import *
from shapely.ops import substring
from shapely.geometry import Polygon
random.seed(7)
N, S = 4, 15.5          # 가닥 수, 가닥 사이
def fil(ps, r=46):
    """꺾인 곳을 반지름 r로 굴린 선"""
    o = [ps[0]]
    for a, b, c in zip(ps, ps[1:], ps[2:]):
        la, lc = math.dist(a, b), math.dist(b, c); q = min(r, la*.49, lc*.49)
        p1 = (b[0]+(a[0]-b[0])*q/la, b[1]+(a[1]-b[1])*q/la); p2 = (b[0]+(c[0]-b[0])*q/lc, b[1]+(c[1]-b[1])*q/lc)
        for i in range(15):
            t = i/14; o.append(tuple((1-t)**2*p1[j]+2*t*(1-t)*b[j]+t*t*p2[j] for j in (0, 1)))
    return o+[ps[-1]]
ink, noo = '#5b1a12', ['#fff3c9', '#ffe7a6', '#ffdf92', '#ffd277']
def ln(l, c, w, o=''): return '<path d="M%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round" %s/>' % (' '.join('%g %g' % (round(x, 1), round(y, 1)) for x, y in l.simplify(.15).coords), c, w, o)
def bundle(ps, loose=16, closed=None):
    """가닥 네 줄. 끝은 저마다 길이가 다르다"""
    L = []
    for i in range(N):
        off = (i-(N-1)/2)*S
        if closed:
            x, y, r = closed; c = [(x+(r-off)*math.cos(t/60*math.tau-1.2), y+(r-off)*.94*math.sin(t/60*math.tau-1.2)) for t in range(61)]
            l = LineString(c)
        else:
            l = LineString(ps).offset_curve(off, quad_segs=16)
            if l.geom_type != 'LineString': l = max(l.geoms, key=lambda g: g.length)
            l = substring(l, random.uniform(0, loose), l.length-random.uniform(0, loose))
        L.append(l)
    body = U([l.buffer(S*.62) for l in L]); body = body.buffer(3).buffer(-3)
    return L, body
K = []
def st(*a, **k): K.append(bundle(*a, **k))
wave = lambda x0, y0, x1, y1, a=7: cat([(x0, y0), (x0+(x1-x0)*.28, y0+(y1-y0)*.28-a), (x0+(x1-x0)*.68, y0+(y1-y0)*.68+a*.8), (x1, y1)])
# 호
st(wave(244, 172, 372, 164, 3)); st(wave(168, 256, 446, 244)); st(None, closed=(308, 368, 64))
st([(306, 452), (306, 536)], loose=4); st(wave(140, 556, 474, 540))
# 로
st(fil([(548, 206), (800, 198), (804, 304), (560, 312), (556, 418), (822, 408)], 50))
st([(684, 440), (684, 530)], loose=4); st(wave(520, 546, 850, 536))
# 록
st(fil([(938, 168), (1180, 158), (1184, 246), (948, 254), (946, 342), (1204, 332)], 42))
st([(1068, 366), (1068, 424)], loose=4); st(wave(900, 440, 1238, 426))
st(fil([(930, 526), (1184, 516), (1192, 690), (1150, 880)], 60), loose=10)
allb = U([b for _, b in K])
r1 = out(allb, 9); r2 = out(r1, 13); r2 = U([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area > 700]) for p in getattr(r2, 'geoms', [r2])]); r3 = ext(r2, 12, 20)
s = '<clipPath id="wet"><path d="M0 0H1366V812Q1160 880 1000 830L0 830Z"/></clipPath><g clip-path="url(#wet)">'+path(r3, '#8e0f1c')+path(r2, '#fff')+path(r1, ink)
for L, b in K:
    s += path(out(b, 5), ink)
    for i, l in enumerate(L):
        s += ln(l, '#e59a3c', 14.4)+ln(translate(l, -.8, -1.4), noo[i], 11.4)+ln(translate(l, -2.4, -3.2), '#fffdf0', 3, 'opacity=".95"')
s += '</g>'
defs = '<radialGradient id="bg" cx=".5" cy=".45" r=".8"><stop offset="0" stop-color="#ff6b3d"/><stop offset="1" stop-color="#e0262b"/></radialGradient>'+grad('br', (0, '#ffb13d'), (1, '#e8730f'))+grad('bw', (0, '#1f7d8c'), (1, '#0f4757'))+grad('ch', (0, '#e9b36b'), (1, '#a4622a'), x2=0)
bg = '<rect width="1366" height="1024" fill="url(#bg)"/>'
for i in range(24):  # 뒤에 깔린 빗살: 채도 차이 6%만
    t = i*math.tau/24; bg += '<path d="M683 470L%.0f %.0fL%.0f %.0fZ" fill="#ffd0a0" opacity=".10"/>' % (683+1300*math.cos(t), 470+1300*math.sin(t), 683+1300*math.cos(t+.13), 470+1300*math.sin(t+.13))
# 그릇
bowl = '<path d="M30 820C40 960 180 1120 683 1120S1326 960 1336 820Z" fill="url(#bw)"/><ellipse cx="683" cy="820" rx="653" ry="104" fill="#0c3a47"/><ellipse cx="683" cy="814" rx="653" ry="100" fill="#f7f1df"/><ellipse cx="683" cy="820" rx="618" ry="84" fill="#0f4757"/><ellipse cx="683" cy="830" rx="606" ry="74" fill="url(#br)"/>'
for x, y, r in [(330, 850, 26), (400, 872, 14), (930, 868, 20), (1010, 846, 12), (560, 876, 10), (250, 822, 10), (1100, 850, 9)]: bowl += '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="#ffd36b" stroke="#fff0b0" stroke-width="3"/>' % (x, y, r, r*.42)
pat = ''.join('<path d="M%d %dq38-44 76 0" fill="none" stroke="#f7f1df" stroke-width="7"/><path d="M%d %dq20-24 40 0" fill="none" stroke="#f7f1df" stroke-width="6"/>' % (x, 978-abs(x-645)*.00012*abs(x-645), x+18, 984-abs(x-645)*.00012*abs(x-645)) for x in range(130, 1210, 86))
# 고명: 달걀, 파, 어묵
top = '<g transform="translate(560 822) rotate(-8)"><ellipse rx="112" ry="46" cy="8" fill="%s"/><ellipse rx="106" ry="41" fill="#fff"/><ellipse cx="4" cy="-2" rx="54" ry="23" fill="#ff9a1f"/><ellipse cx="-8" cy="-8" rx="24" ry="8" fill="#ffe08a"/></g>' % ink
top += '<g transform="translate(800 826) rotate(7)"><path d="M-84 0q14-15 28-20q14-14 34-12q22-10 40 0q24-4 34 12q20 4 28 20q-4 14-26 20q-12 14-36 12q-20 10-40 0q-24 2-34-12q-22-6-28-20Z" fill="#fff" stroke="%s" stroke-width="8"/><path d="M-34 2c0-24 62-24 62 0c0 18-44 16-42 2c2-9 22-8 22 0" fill="none" stroke="#ff5c8a" stroke-width="9" stroke-linecap="round"/></g>' % ink
for x, y, t in [(690, 862, 10), (440, 806, -20), (930, 812, 24), (986, 862, -8), (370, 830, 12)]: top += '<g transform="translate(%d %d) rotate(%d)"><ellipse rx="25" ry="13" fill="#3da24a" stroke="%s" stroke-width="5"/><ellipse rx="12" ry="5.5" fill="#d5f29c"/></g>' % (x, y, t, ink)
# 젓가락: 록의 첫 가닥을 집는다
cb = '<g stroke="%s" stroke-width="9" stroke-linejoin="round"><path d="M1410 -46L1066 178l10 20L1440 6z" fill="#e3a04f"/></g>' % ink
cf = '<g stroke="%s" stroke-width="9" stroke-linejoin="round"><path d="M1420 60L1062 122l4 24L1430 118z" fill="#f2bf74"/><path d="M1180 107l120-21M1322 82l60-10" stroke="#c4342c" stroke-width="13"/></g>' % ink
# 김: 면과 같은 굵기 대비로
steam = ''.join('<path d="M%d %dc-34-40 34-66 0-108s30-62 4-96" fill="none" stroke="#fff" stroke-width="16" stroke-linecap="round" opacity=".28"/>' % p for p in [(486, 760), (880, 760)])
# 국물 속에 누운 면과, ㄱ이 잠기는 자리의 물결
random.seed(11); lie = ''
for ps in ([(150, 836), (250, 858), (360, 842), (470, 868)], [(168, 850), (262, 874), (372, 858), (462, 884)], [(204, 820), (300, 838), (420, 826)], [(860, 880), (960, 872), (1050, 888)]):
    l = LineString(cat(ps)); lie += ln(l, ink, 19)+ln(l, '#e59a3c', 13)+ln(translate(l, 0, -1.5), noo[1], 9)
dip = '<path d="M1060 852q96 34 200-12" fill="none" stroke="#ffd98a" stroke-width="7" stroke-linecap="round"/><path d="M1084 872q76 14 150-12" fill="none" stroke="#ffd98a" stroke-width="5" stroke-linecap="round"/>'
front = '<path d="M30 820C40 960 180 1120 683 1120S1326 960 1336 820C1326 884 1040 920 683 920S40 884 30 820Z" fill="url(#bw)"/><path d="M30 814C40 880 326 918 683 918S1326 880 1336 814l-35 6C1290 868 1010 902 683 902S76 868 65 820z" fill="#f7f1df"/>'
open(H+'/demo.html', 'w').write(page('호로록', defs, bg+steam+bowl+lie+cb+s+dip+front+pat+cf+top, bg='#e0262b'))
b2 = '<rect width="1366" height="1024" fill="url(#bg)"/>'
# 아이콘: 가닥을 넷에서 둘로, 글자는 '록' 하나
N, S = 3, 23; K = []; random.seed(2)
st(wave(244, 168, 372, 160, 3)); st(wave(150, 262, 466, 248)); st(None, closed=(308, 386, 74)); st([(306, 476), (306, 560)], loose=4); st(wave(130, 580, 486, 564))
q = U([b for _, b in K]); q = out(q, 15); i = path(ext(out(q, 14), 10, 16), '#8e0f1c')+path(out(q, 14), '#fff')+path(q, ink)
for L, b in K:
    for k, l in enumerate(L): i += ln(l, '#e59a3c', 19)+ln(translate(l, -.8, -1.4), noo[k], 16)
i = '<ellipse cx="308" cy="640" rx="330" ry="66" fill="#f7f1df"/><ellipse cx="308" cy="646" rx="296" ry="48" fill="url(#br)"/>'+i+'<path d="M-22 650q20 190 330 190t330-190q-40 60-330 60t-330-60z" fill="url(#bw)"/>'
open(H+'/icon.svg', 'w').write(icon(defs, '<rect x="-60" y="40" width="760" height="800" fill="#ee3f30"/>'+i, '-22 84 660 660'))
