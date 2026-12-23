"""「몽실목장」 양털 뭉치로 부푼 글자. ㅇ 둘이 양 얼굴이다. python3 make.py"""
import os, sys, math, random
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H+'/../../teams/P/tools')
from logolib import *
random.seed(21)
W = 60
def wool(s, r=21, step=27):
    """윤곽을 따라 크고 작은 털 뭉치를 붙인다"""
    o = [s]
    for p in polys(s.buffer(-r*.45)):
        for c in [p.exterior, *p.interiors]:
            inner = c is not p.exterior; n = max(5, round(c.length/(step*(1.15 if inner else 1)))); R = r*(.72 if inner else 1)
            for i in range(n):
                q = c.interpolate((i+random.uniform(-.12, .12))/n, normalized=True); o.append(q.buffer(R*random.uniform(.84, 1.2), 20))
    return U(o)
# 뼈대(획)만 먼저. 자모마다 따로 두어 앞뒤로 겹친다
mong = [rs([(72, 4), (326, -2), (324, 132), (76, 136), (72, 4)], W, False), U([rs([(200, 190), (200, 240)], W), rs([(6, 250), (200, 240), (392, 252)], W)])]
sil = [U([rs([(134, -18), (112, 66), (22, 146)], W+4), rs([(120, 60), (160, 108), (222, 142)], W)]), rs([(332, -46), (334, 152)], W+6),
       rs([(66, 226), (328, 218), (330, 304), (72, 312), (72, 396), (352, 392)], W-12, False)]
mok = [rs([(76, -2), (330, 4), (326, 124), (80, 122), (76, -2)], W, False), U([rs([(200, 176), (200, 222)], W), rs([(4, 232), (200, 222), (396, 234)], W)]), rs([(72, 322), (326, 314), (322, 428)], W+2, False)]
jang = [U([rs([(18, 2), (232, -2)], W), rs([(132, 10), (108, 92), (20, 166)], W), rs([(118, 84), (156, 130), (226, 158)], W)]), U([rs([(318, -14), (318, 196)], W+6), rs([(330, 70), (396, 70)], W)])]
def tf(g, x, y, r, k): return translate(rotate(scale(g, k, k, origin=(200, 200)), r, origin=(200, 200)), x, y)
P = [(262, 78, -4, 1.06), (752, 102, 3, 1.06), (300, 600, 3, .82), (690, 610, -3, .82)]   # 첫 줄이 둘째 줄의 1.3배: 네 글자가 가로 두 줄로 읽힌다
G = [[wool(tf(l, *p), *((19, 31) if l is sil[2] else (28, 43))) for l in ls] for ls, p in zip((mong, sil, mok, jang), P)]
F = [((lambda q: (q.x, q.y))(tf(Point(200, 354), *P[0])), 92), ((lambda q: (q.x, q.y))(tf(Point(206, 318), *P[3])), 80)]
F = [(*c, r) for c, r in F]
R = [wool(scale(Point(x, y).buffer(r*.94, 32), 1.12, .92), 20, 30) for x, y, r in F]
full = U(sum(G, [])+R)
r1 = solid(out(full, 13)); r1e = ext(r1, 0, 16); r2 = out(r1e, 14)
coc = '#5a2d3f'
def tuft(s, col='#fff', sh='#e9c9e6', sh2='#c9a3d4'):
    o = path(s, sh2)+path(s.intersection(translate(s, -1, -8)), sh)+path(s.intersection(translate(s, -3, -15)).buffer(-3).buffer(3), col)
    return o
curl = lambda x, y, k, t: '<path transform="translate(%.0f %.0f) rotate(%d) scale(%.2f)" d="M-14 6C-16-12 12-14 12 2C12 14-4 13-3 3" fill="none" stroke="#dcb4dc" stroke-width="5.5" stroke-linecap="round"/>' % (x, y, t, k)
def face(x, y, r, look, mood):
    o = '<g transform="translate(%.0f %.0f) scale(%.3f)">' % (x, y+4, r/80)
    o += '<path d="M-58-16C-96-34-116-8-102 10C-90 24-66 12-54 0Z M58-16C96-34 116-8 102 10C90 24 66 12 54 0Z" fill="#7b4358" stroke="%s" stroke-width="7" stroke-linejoin="round"/>' % coc
    o += '<ellipse rx="60" ry="52" cy="4" fill="%s"/><ellipse rx="60" ry="50" cy="2" fill="#7b4358"/><ellipse cx="-14" cy="-22" rx="30" ry="12" fill="#97596f" opacity=".7"/>' % coc
    if mood == 2:   # 아이콘: 눈만 크게
        return o+''.join('<ellipse cx="%d" cy="4" rx="22" ry="25" fill="#fff"/><circle cx="%d" cy="8" r="14" fill="#2b1220"/>' % (s*28, s*28+3) for s in (-1, 1))+'</g>'
    if mood: o += '<path d="M-38 2q12-15 24 0M14 2q12-15 24 0" fill="none" stroke="#fff" stroke-width="7.5" stroke-linecap="round"/>'
    else:
        for s in (-1, 1): o += '<ellipse cx="%d" cy="-2" rx="14" ry="16" fill="#fff"/><circle cx="%.0f" cy="%.0f" r="9" fill="#2b1220"/><circle cx="%.0f" cy="%.0f" r="3.4" fill="#fff"/>' % (s*26, s*26+look[0], look[1], s*26+look[0]+3, look[1]-4)
    o += '<ellipse cx="-42" cy="20" rx="11" ry="7" fill="#ff8fa3"/><ellipse cx="42" cy="20" rx="11" ry="7" fill="#ff8fa3"/><path d="M-8 17q8 8 16 0q-8-9-16 0z" fill="#ffc2c9"/><path d="M0 22v7M0 29q-7 7-14 2M0 29q7 7 14 2" fill="none" stroke="#ffc2c9" stroke-width="4.5" stroke-linecap="round"/>'
    # 앞머리 털
    o += '<path d="M-34-44c-8-18 14-28 22-16c4-16 28-14 28 0c14-8 28 6 18 20c-10 12-22 4-26-2c-6 12-22 10-24 0c-6 8-16 6-18-2z" fill="#fff" stroke="%s" stroke-width="6" stroke-linejoin="round"/></g>' % coc
    return o
def logo(gs, rs_, f, moods):
    o = path(r2, '#fff')+path(r1e, coc)
    for l in [l for g in gs for l in g]+rs_:
        o += path(out(l, 11), coc)+tuft(l); n = 0
        for _ in range(160):
            q = Point(random.uniform(l.bounds[0], l.bounds[2]), random.uniform(l.bounds[1], l.bounds[3]))
            if l.buffer(-25).contains(q) and all(q.distance(Point(*u)) > 92 for u in used): used.append((q.x, q.y)); o += curl(q.x, q.y-4, .85, random.randint(-40, 40))
    for a, m in zip(f, moods): o += face(*a, *m)
    return o
used = []
defs = grad('sky', (0, '#7fd3f0'), (1, '#e6f8e2'))+grad('h1', (0, '#9ddc6c'), (1, '#6fbf4a'))+grad('h2', (0, '#7ccb50'), (1, '#4c9d3b'))
bg = '<rect width="1366" height="1024" fill="url(#sky)"/><circle cx="1190" cy="150" r="74" fill="#ffe27a"/><circle cx="1190" cy="150" r="104" fill="#ffe27a" opacity=".3"/>'
bg += ''.join('<g transform="translate(%d %d) scale(%s)" fill="#fff" opacity=".85"><circle r="40"/><circle cx="46" cy="-18" r="50"/><circle cx="104" cy="0" r="42"/><rect x="-36" y="0" width="180" height="42" rx="21"/></g>' % p for p in [(90, 170, 1), (1130, 330, .8), (60, 420, .6)])
bg += '<path d="M0 560C200 440 420 470 640 560S1160 470 1366 540V1024H0Z" fill="#bfe58f"/><path d="M0 700C260 560 560 640 760 700S1180 660 1366 620V1024H0Z" fill="url(#h1)"/><path d="M0 860C300 780 620 900 900 850S1240 800 1366 830V1024H0Z" fill="url(#h2)"/>'
bg += ''.join('<g transform="translate(%d %d)"><rect x="-9" y="-88" width="22" height="108" rx="8" fill="#fff6e2" stroke="%s" stroke-width="7"/></g>' % (x, y, coc) for x, y in [(40, 842), (150, 826), (1220, 812), (1330, 818)])
bg += '<g fill="#fff6e2" stroke="%s" stroke-width="7"><path d="M-20 782L200 756v22L-20 804zM-20 818L200 792v22L-20 840zM1180 752L1390 762v22L1180 774zM1180 788L1390 798v22L1180 810z"/></g>' % coc
fl = ''.join('<g transform="translate(%d %d) scale(%s)"><path d="M0 0v34" stroke="#3c8230" stroke-width="7" stroke-linecap="round"/><g fill="%s">%s</g><circle r="8" fill="#ffd23e"/></g>' % (x, y, k, c, ''.join('<circle cx="%.0f" cy="%.0f" r="10"/>' % (13*math.cos(t*1.257), 13*math.sin(t*1.257)) for t in range(5))) for x, y, k, c in [(96, 920, 1.1, '#fff'), (210, 962, .9, '#ff9fb5'), (1130, 948, 1, '#fff'), (1262, 906, 1.2, '#ff9fb5'), (1060, 990, .8, '#ffd9e1'), (320, 1000, .8, '#fff')])
open(H+'/demo.html', 'w').write(page('몽실목장', defs, bg+'<g transform="translate(48 14) scale(.935)">'+logo(G, R, F, [((4, 3), 0), ((0, 0), 1)])+'</g>'+fl, bg='#4c9d3b'))
# 아이콘: '몽' 한 글자
full = U(G[0]+[R[0]]); r1 = solid(out(full, 20)); r1e = ext(r1, 0, 14); r2 = out(r1e, 20); used = []
x0, y0, x1, y1 = r2.bounds; z = max(x1-x0, y1-y0)+16
open(H+'/icon.svg', 'w').write(icon(defs, '<rect x="0" y="-100" width="1366" height="1100" fill="#6cc24a"/><path d="M0-100H1366V300Q500 160 0 330Z" fill="#7fd3f0"/>'+logo([G[0]], [R[0]], [F[0]], [((4, 3), 2)]), '%.0f %.0f %.0f %.0f' % ((x0+x1-z)/2, (y0+y1-z)/2, z, z)))
