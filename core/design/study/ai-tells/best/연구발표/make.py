# 연구발표 네 장. 노랑은 볕, 먹 빗금은 그늘. 선 굵기 / 선 간격 = 그늘 비율
import sys, math
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import affinity as A
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
Y, K = 'FFD400', '14150F'
W, H = 13.3333, 7.5
F = {w: TTFont(f'/root/.fonts/Pretendard-{w}.otf') for w in ('Black', 'Bold', 'Medium')}

def glyphs(s, w='Black', track=0):
    """글자 윤곽 모음(글꼴 단위, y는 아래로). 낱글자 목록"""
    f = F[w]; gs = f.getGlyphSet(); cm = f.getBestCmap(); x = 0; out = []
    for ch in s:
        n = cm[ord(ch)]; p = DecomposingRecordingPen(gs); gs[n].draw(p)
        cs, c = [], []
        for op, a in p.value:
            if op == 'moveTo': c = [a[0]]
            elif op == 'lineTo': c.append(a[0])
            elif op == 'curveTo':
                p0 = c[-1]; p1, p2, p3 = a
                for i in range(1, 25):
                    t = i/24; u = 1-t
                    c.append(tuple(u**3*p0[k]+3*u*u*t*p1[k]+3*u*t*t*p2[k]+t**3*p3[k] for k in (0, 1)))
            elif op in ('closePath', 'endPath'): cs.append(c)
        g = Polygon()
        # 겉 윤곽과 구멍은 감는 방향이 반대다
        area = lambda c: sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(c, c[1:]+c[:1]))/2
        big = max(cs, key=lambda c: abs(area(c))); sg = area(big) > 0
        g = unary_union([Polygon(c).buffer(0) for c in cs if (area(c) > 0) == sg])
        h = [Polygon(c).buffer(0) for c in cs if (area(c) > 0) != sg]
        if h: g = g.difference(unary_union(h))
        out.append(A.affine_transform(g, [1, 0, 0, -1, x, 0]))
        x += f['hmtx'][n][0] + track
    return out

def fit(s, h, x, base, track=0, digits=None):
    """경계 상자 높이를 h인치로, 왼쪽 x, 밑선 base"""
    gs = glyphs(s, track=track); u = unary_union(gs if digits is None else gs[:digits]); b = u.bounds
    k = h/(b[3]-b[1]); ub = unary_union(gs).bounds
    return [A.translate(A.scale(g, k, k, origin=(0, 0)), x-ub[0]*k, base-b[3]*k) for g in gs]

def num(s, h, x, base, track=0):
    """숫자. 1의 높이를 h인치로, 글자 밑선을 base에. 둥근 숫자는 글꼴대로 조금 넘친다"""
    b = glyphs('1')[0].bounds; k = h/(b[3]-b[1]); gs = glyphs(s, track=track); x0 = unary_union(gs).bounds[0]
    return [A.translate(A.scale(g, k, k, origin=(0, 0)), x-x0*k, base) for g in gs]

def lines(region, pitch, ratio, ang=0, off=0):
    """세로에서 ang도 기운 선. 굵기 = 간격*ratio (둘 다 선에 수직으로 잰다)"""
    x0, y0, x1, y1 = -12, -12, 26, 20; t = pitch*ratio; L = []
    n0 = math.floor(x0/pitch); n1 = math.ceil(x1/pitch)
    for i in range(n0, n1): L.append(box(i*pitch+off-t/2, y0, i*pitch+off+t/2, y1))
    m = unary_union(L)
    if ang: m = A.rotate(m, ang, origin=(W/2, H/2))
    return m.intersection(region)

def polys(g):
    return [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > 1e-7]

prs = Presentation(); prs.slide_width = Inches(W); prs.slide_height = Inches(H)
_id = [1000]
class S:
    def __init__(s, note=''):
        s.s = prs.slides.add_slide(prs.slide_layouts[6]); s.s.background.fill.solid()
        s.s.background.fill.fore_color.rgb = RGBColor.from_string(Y)
        s.s.notes_slide.notes_text_frame.text = note
    def shape(s, g, col, name):
        """도형 하나에 여러 갈래를 담는다"""
        ps = polys(g); b = unary_union(ps).bounds; e = lambda v: int(round(v*914400))
        ox, oy = e(b[0]), e(b[1]); w, h = e(b[2])-ox, e(b[3])-oy; P = []
        for p in ps:
            for r in [p.exterior, *p.interiors]:
                c = list(r.coords)[:-1]
                pt = lambda q: f'<a:pt x="{e(q[0])-ox}" y="{e(q[1])-oy}"/>'
                P.append(f'<a:moveTo>{pt(c[0])}</a:moveTo>'+''.join(f'<a:lnTo>{pt(q)}</a:lnTo>' for q in c[1:])+'<a:close/>')
        _id[0] += 1
        s.s.shapes._spTree.append(parse_xml(f'''<p:sp xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:nvSpPr><p:cNvPr id="{_id[0]}" name="{name}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{ox}" y="{oy}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/><a:pathLst><a:path w="{w}" h="{h}">{''.join(P)}</a:path></a:pathLst></a:custGeom><a:solidFill><a:srgbClr val="{col}"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr></p:sp>'''))
    def text(s, x, base, rows, col=K, al='l', lead=1.32, w=None):
        """rows: [(글, pt, 굵기)]. x는 글자 잉크 끝, base는 첫 줄 밑선(인치)"""
        if isinstance(rows, tuple): rows = [rows]
        ws = [width(*r) for r in rows]; ww = w or max(ws)*1.03+.3
        f = F['Bold']['hhea']; asc = f.ascent/2048 if F['Bold']['head'].unitsPerEm == 2048 else f.ascent/F['Bold']['head'].unitsPerEm
        sz = rows[0][1]; lh = lead*sz
        # 고정 줄 높이에서 LibreOffice는 모자라거나 남는 높이를 글자 위에서 맞춘다
        desc = -f.descent/F['Bold']['head'].unitsPerEm
        top = base-(lh-desc*sz)/72
        X = x if al == 'l' else x-ww
        tb = s.s.shapes.add_textbox(Inches(X), Inches(top), Inches(ww), Inches(sum(lead*r[1] for r in rows)/72))
        tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        for i, (t, z, wt) in enumerate(rows):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.LEFT if al == 'l' else PP_ALIGN.RIGHT; p.line_spacing = Pt(round(lead*z, 1))
            r = p.add_run(); r.text = t; r.font.size = Pt(z); r.font.color.rgb = RGBColor.from_string(col)
            nm = 'Pretendard' if wt == 'Bold' else f'Pretendard {wt}'; r.font.bold = wt == 'Bold'
            rp = r._r.get_or_add_rPr(); rp.set('lang', 'ko-KR'); rp.set('spc', str(int(-z*2)))
            for tag in ('a:latin', 'a:ea', 'a:cs'):
                e = rp.makeelement(qn(tag), {'typeface': nm}); rp.append(e)
def width(t, z, wt):
    f = F[wt]; cm = f.getBestCmap(); return sum(f['hmtx'][cm[ord(c)]][0]/f['head'].unitsPerEm*z-.02*z for c in t)/72

G = W/60   # 간격. 화면 폭이 60칸이라 990px에서 16.5px, 390px에서 6.5px
full = box(0, 0, W, H)
T30 = math.tan(math.radians(30))

# ① 표지. 단단한 '그늘'이 지붕이 되고 그 아래 곧게 내린 그늘에 사람(ㅅ)이 모인다
import random
Z = W/3                                      # 볕 땅 : 그늘 땅 = 1 : 2
BOT = 4.86; T, Q = .72, .16; X0 = Z; MID = .3; LW = (W-X0-MID)/2; t2 = T/2
r1 = [BOT-T*(5-n)-Q*(4-n)+t2 for n in range(5)]
from shapely.geometry import LineString
band = lambda p: LineString(p).buffer(t2, cap_style='flat', join_style='mitre')
L1 = X0+LW; R0 = L1+MID; a0, a1, g0, g1 = R0+.3, W-.3, X0+.3, L1-.3
word = unary_union([band([(g0, t2), (g1-t2, t2), (g1-t2, BOT-T-Q)]), band([(X0, BOT-t2), (L1, BOT-t2)]),
    band([(a0+t2, 0), (a0+t2, r1[0]), (a1, r1[0])]), band([(R0, r1[1]), (W, r1[1])]),
    band([(a0, r1[2]), (a1-t2, r1[2]), (a1-t2, r1[3]), (a0+t2, r1[3]), (a0+t2, r1[4]), (a1, r1[4])])])
s = S("""큰 글자는 띠로 지은 도형이다. 글: 그늘
ㅅ 하나는 사람. 25도인 날을 100명으로 놓으면 33도 넘는 날 그늘 60% 넘는 길은 100-19=81명, 20% 아래인 길은 100-52=48명.
그늘 땅이 볕 땅의 두 배 넓이라 그늘에 81, 볕에 48/2=24를 세워 빽빽함을 81 대 48로 맞췄다.""")
s.shape(word, K, '그늘')
s.shape(box(X0, BOT+Q, W, H), K, '그늘진 땅')
PH, PW, PT = .45, .35, .1                  # 걷는 사람 ㅅ: 곧은 두 다리, 앞다리가 몸까지 한 획
def leg(x0, y0, x1, y1):
    return Polygon([(x0-PT/2, y0), (x0+PT/2, y0), (x1+PT/2, y1), (x1-PT/2, y1)])
man = unary_union([leg(-.03, -PH, .125, 0), leg(.02, -PH*.66, -.125, 0)])
def crowd(x0, x1, rows, seed, jm, flip):
    rnd = random.Random(seed); out = []
    for j, n in enumerate(rows):
        c = (x1-x0)/n; jx = min(jm, (c-PW)/2)
        for m in range(n):
            g = A.scale(man, -1, 1, origin=(0, 0)) if flip and rnd.random() < .5 else man
            out.append(A.translate(g, x0+c*(m+.5)+rnd.uniform(-jx, jx), 5.7+j*.52+rnd.uniform(-.025, .025)))
    return out
sun = crowd(.5, Z-.08, [6, 6, 6, 6], 3, .15, False); shd = crowd(X0+.12, W-.12, [20, 20, 20, 21], 5, .035, True); print('볕', len(sun), '그늘', len(shd))
s.shape(unary_union(sun), K, '볕의 사람 24'); s.shape(unary_union(shd), Y, '그늘의 사람 81')
s.text(.6, .98, [(t, 38, 'Bold') for t in ('도시 공원의', '나무 그늘이', '여름 낮 보행량에', '미치는 영향')], lead=1.24)
s.text(.6, 4.36, [('산책로 24곳', 20, 'Medium'), ('2025년 6월부터 8월까지 92일', 20, 'Medium')])

# ② 52와 19
s = S('숫자 높이는 1%에 0.097인치. 글: 52, 19'); X = G*42; M = X+.45
a = num('52', 52*.097, .6, 5.65, track=-60); b = num('19', 19*.097, M, 5.65, track=-40)
for n, z in (('52', a), ('19', b)): print(n, [round(v, 3) for v in unary_union(z).bounds])
s.shape(unary_union(a), K, '52')
sh = box(X, 0, W, 3.42)                      # 볕 줄은 숫자 위에서 멎는다. 숫자와 글 뒤는 먹 면
s.shape(unary_union([lines(sh, G, .8, 30), box(X, 0, W, H).difference(sh)]), K, '그늘 80%')
s.shape(unary_union(b), Y, '19')
s.text(.6, 6.42, ('그늘 20% 아래인 길', 30, 'Bold'))
s.text(.6, 6.98, ('33도 넘는 날, 25도인 날보다 걷는 사람이 52% 줄었다', 22, 'Medium'))
s.text(unary_union(a).bounds[2], 6.42, ('전체 평균은 38% 감소', 22, 'Medium'), al='r')
s.text(M, 6.42, ('그늘 60% 넘는 길', 30, 'Bold'), Y)
s.text(M, 6.98, ('19%만 줄었다', 22, 'Medium'), Y)

# ③ 그늘 계단. 화면 왼쪽 끝에서 오른쪽 끝, 아래 끝까지 한 덩어리
s = S('높이는 줄어든 폭(1%에 0.11인치), 빗금은 그늘 비율. 글: 52, 41, 30, 19'); q = W/4; U = .11
for i, (v, d, n) in enumerate([(52, .1, '20% 아래'), (41, .3, '20~40%'), (30, .5, '40~60%'), (19, .8, '60% 넘음')]):
    top = H-v*U; s.shape(lines(box(i*q, top, (i+1)*q, H), G, d, 0, G/2), K, f'{v}% 감소, 그늘 {d:.0%}')
    x = i*q+1.5*G-G*d/2                      # 둘째 선의 왼쪽 끝에 숫자를 맞춘다
    g = unary_union(num(str(v), 1.12, x, top-.2, track=-40)); s.shape(g, K, str(v))
    tp = top-.2-1.12+.2                      # 이름은 숫자 윗변에 맞춘다
    s.text(g.bounds[2]+.12, tp, [('그늘', 20, 'Bold'), (n, 20, 'Bold')] if i == 0 else (n, 20, 'Bold'), lead=1.3)
x3 = 2*q+1.5*G-G*.25
s.text(x3, .93, [('그늘이 10%포인트 늘면', 32, 'Bold'), ('더운 날 걷는 사람이 6.8% 많았다', 32, 'Bold')])
s.text(x3, 2.02, [('95% 신뢰구간 4.1~9.5, p<0.001', 20, 'Medium'), ('계단의 숫자는 33도 넘는 날 줄어든 보행량(%)', 20, 'Medium')])

# ④ 40%
s = S('먹 면은 화면의 꼭 40%. 경계의 기울기는 2장 빗금과 같은 30도다. 글: 40%')
d = 3.75*T30; m = W*.4
k = Polygon([(0, 0), (m+d, 0), (m-d, 7.5), (0, 7.5)]); print('먹 넓이', k.area/(W*H))
gs = fit('40%', 3.925, .6, 4.98, track=-40, digits=2); u = unary_union(gs); print('40%', u.bounds)
s.shape(k, K, '화면의 40%'); s.shape(u.intersection(k), Y, '40% 안쪽'); s.shape(u.difference(k), K, '40% 바깥쪽')
R = u.bounds[2]; x = 4.95
s.text(x, 6.0, ('그늘 40%를 공원 길의 기준으로 삼을까요', 34, 'Bold'))
s.text(x, 6.55, ('40% 넘는 길은 19~30%, 못 미친 길은 41~52% 줄었다', 20, 'Medium'))
s.text(x, 6.98, ('한 도시를 지켜본 결과다. 다음은 나무를 심기 전과 뒤를 견준다', 20, 'Medium'))
s.text(R, 6.98, ('지어낸 예', 11, 'Medium'), al='r')
s.text(.6, 6.55, [('검은 면이', 20, 'Medium'), ('이 화면의 40%', 20, 'Medium')], Y, lead=1.548)
prs.save('deck.pptx')
