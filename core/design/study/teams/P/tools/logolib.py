#!/usr/bin/env python3
"""한글 제목 로고를 길로 그리는 연장. 획을 직접 놓아 글자를 만들고 겹테·두께·깎은면·빛을 낸다. (shapely 필요)
 글꼴을 쓰지 않는다. 좌표는 y가 아래로 커진다."""
import math
from shapely.geometry import Polygon, Point, LineString, MultiPolygon
from shapely.ops import unary_union
from shapely.affinity import translate, scale, rotate, skew
U = unary_union

def cat(ps, n=14, closed=False):
    """점들을 매끈한 곡선으로(값이 셋이면 굵기도 함께 잇는다)"""
    if len(ps) < 3: return [tuple(p) for p in ps]
    P = [ps[-1]] + list(ps) + [ps[0], ps[1]] if closed else [ps[0]] + list(ps) + [ps[-1]]
    o = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i-1:i+3]
        for k in range(n):
            t = k / n
            o.append(tuple(.5*((2*b[j])+(-a[j]+c[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(-a[j]+3*b[j]-3*c[j]+d[j])*t**3) for j in range(len(b))))
    return o + [tuple(P[-2])]

def rs(ps, w=None, smooth=True, closed=False):
    """둥근 획. ps=(x,y,굵기) 또는 굵기 w 하나"""
    q = [(p[0], p[1], p[2] if len(p) > 2 else w) for p in ps]
    if smooth: q = cat(q, closed=closed)
    c = [Point(x, y).buffer(max(r, .5)/2, 24) for x, y, r in q]
    return U([U([a, b]).convex_hull for a, b in zip(c, c[1:])] or c)

def pl(*p): return Polygon(p).buffer(0)
def para(x1, y1, x2, y2, w, w2=None):
    """위아래가 수평으로 잘린 빗금 획"""
    w2 = w2 or w
    return pl((x1-w/2, y1), (x1+w/2, y1), (x2+w2/2, y2), (x2-w2/2, y2))
def box(x, y, w, h): return pl((x, y), (x+w, y), (x+w, y+h), (x, y+h))
def ring(x, y, r, w, ry=None):
    a = scale(Point(0, 0).buffer(r, 48), 1, (ry or r)/r); b = scale(Point(0, 0).buffer(r-w, 48), 1, ((ry or r)-w)/(r-w))
    return translate(a.difference(b), x, y)
def out(s, d, j='round'): return s.buffer(d, 16, join_style=j, mitre_limit=2.2)
def rnd(s, r): return s.buffer(-r, 16).buffer(2*r, 16).buffer(-r, 16)
def solid(s): return U([Polygon(p.exterior) for p in polys(s)])
def polys(s): return [g for g in (s.geoms if hasattr(s, 'geoms') else [s]) if g.geom_type == 'Polygon' and g.area > 2]
def ext(s, dx, dy):
    """두께: 모양을 (dx,dy)만큼 끌고 간 자리"""
    o = [s, translate(s, dx, dy)]
    for p in polys(s):
        for r in [p.exterior, *p.interiors]:
            c = list(r.coords)
            for a, b in zip(c, c[1:]):
                q = Polygon([a, b, (b[0]+dx, b[1]+dy), (a[0]+dx, a[1]+dy)])
                if q.area > .01: o.append(q.buffer(0))
    return U(o)
def shine(s, ins, dx, dy, op=2):
    """안쪽으로 ins 들인 모양에서 (dx,dy) 밀어 낸 나머지 = 초승달 빛"""
    a = s.buffer(-ins, 16); b = a.difference(translate(a, dx, dy))
    return b.buffer(-op, 12).buffer(op, 12)
def d(s, tol=.25):
    o = []
    for p in polys(s.simplify(tol)):
        for r in [p.exterior, *p.interiors]:
            o.append('M' + 'L'.join('%g %g' % (round(x, 1), round(y, 1)) for x, y in list(r.coords)[:-1]) + 'Z')
    return ''.join(o)
def path(s, fill, extra='', tol=.25): return '<path d="%s" fill="%s" %s/>' % (d(s, tol), fill, extra)
def facets(s, dep, lum):
    """모서리마다 비스듬한 면. lum(nx,ny)->색"""
    o = []
    for p in polys(s):
        p = Polygon(p.exterior.coords, [i.coords for i in p.interiors]).simplify(.5)
        from shapely.geometry.polygon import orient
        p = orient(p)
        for r in [p.exterior, *p.interiors]:
            c = list(r.coords)[:-1]; n = len(c); q = []
            for i in range(n):
                a, b, e = c[i-1], c[i], c[(i+1) % n]
                def u(m, k):
                    l = math.hypot(k[0]-m[0], k[1]-m[1]) or 1; return ((k[0]-m[0])/l, (k[1]-m[1])/l)
                t1, t2 = u(a, b), u(b, e); n1, n2 = (-t1[1], t1[0]), (-t2[1], t2[0])
                k = 1 + n1[0]*n2[0] + n1[1]*n2[1]; k = max(k, .35)
                q.append((b[0]+dep*(n1[0]+n2[0])/k, b[1]+dep*(n1[1]+n2[1])/k))
            for i in range(n):
                j = (i+1) % n; a, b = c[i], c[j]; l = math.hypot(b[0]-a[0], b[1]-a[1]) or 1
                nx, ny = (b[1]-a[1])/l, -(b[0]-a[0])/l
                f = Polygon([a, b, q[j], q[i]]).buffer(0).intersection(s)
                if f.area > 1: o.append(path(f, lum(nx, ny), 'stroke-width=".6" stroke="%s"' % lum(nx, ny)))
    return ''.join(o)
def grad(i, *st, x2=0, y2=1):
    return '<linearGradient id="%s" x1="0" y1="0" x2="%s" y2="%s">%s</linearGradient>' % (i, x2, y2, ''.join('<stop offset="%s" stop-color="%s"/>' % s for s in st))
def page(title, defs, body, css='', bg='#fff'):
    return '<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>%s</title><style>%s html,body{margin:0;height:100%%;background:%s}svg{display:block;width:100vw;height:100vh}</style><svg viewBox="0 0 1366 1024" preserveAspectRatio="xMidYMid slice" role="img" aria-label="%s"><defs>%s</defs>%s</svg></html>' % (title, css, bg, title, defs, body)
def icon(defs, body, vb): return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s"><defs>%s</defs>%s</svg>' % (vb, defs, body)
