"""케틀스 야드 70 틀: 동그라미로 찍은 큰 숫자가 변에서 잘리고, 낱말은 계단처럼 흩어진다. 한 장에 색 둘."""
import math
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml import parse_xml
from pptx.util import Inches, Pt

W, H = 13.333, 7.5; A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
C = lambda h: RGBColor.from_string(h.lstrip('#').upper())
P = Presentation(); P.slide_width, P.slide_height = Inches(W), Inches(H)
LILAC, NAVY, CORAL, OX, SKY, FOREST = '#CC8AFF', '#041B5A', '#F35549', '#640006', '#5CD6FB', '#046525'


def text(s, x, y, w, h, lines, size, color, face='Pretendard', bold=True, align='l', gap=1.0, spc=0, arch=None):
    b = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); f = b.text_frame; f.word_wrap = True
    f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0
    for i, t in enumerate(lines if isinstance(lines, list) else [lines]):
        p = f.paragraphs[0] if i == 0 else f.add_paragraph(); p.alignment = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}[align]; p.line_spacing = gap
        r = p.add_run(); r.text = t; r.font.size = Pt(size); r.font.color.rgb = C(color); r.font.name = face; r.font.bold = bold
        rp = r._r.get_or_add_rPr(); rp.set('spc', str(int(size * spc * 100))); rp.append(parse_xml(f'<a:ea {A} typeface="{face}"/>'))


def dots(s, pts, color):
    for x, y, d in pts:
        o = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x - d / 2), Inches(y - d / 2), Inches(d), Inches(d)); o._element.remove(o._element.find('{*}style'))
        o.fill.solid(); o.fill.fore_color.rgb = C(color); o.line.fill.background(); o.name = '점'


def ring(cx, cy, rx, ry, n, start=-90):
    """타원 둘레를 같은 걸음으로 n칸"""
    q = [(cx + rx * math.cos(math.radians(start + i / 2)), cy + ry * math.sin(math.radians(start + i / 2))) for i in range(721)]
    return walk(q, n + 1)[:-1]


def walk(q, n):
    """꺾은선을 같은 길이로 나눈 점 n개"""
    L = [0]
    for a, b in zip(q, q[1:]): L.append(L[-1] + math.dist(a, b))
    out, j = [], 0
    for i in range(n):
        t = L[-1] * i / (n - 1)
        while j < len(L) - 2 and L[j + 1] < t: j += 1
        k = (t - L[j]) / ((L[j + 1] - L[j]) or 1); out.append((q[j][0] + (q[j + 1][0] - q[j][0]) * k, q[j][1] + (q[j + 1][1] - q[j][1]) * k))
    return out


def two(x, y, w, h, n, m):
    """숫자 2: 위 활과 빗금에 점 n개, 밑줄에 m개. 모서리에서 점이 겹치지 않게 밑줄은 한 걸음 떨어져 시작한다"""
    r = w / 2; q = [(x + r + r * math.cos(math.radians(a)), y + r + r * math.sin(math.radians(a))) for a in range(-172, 34, 3)]
    return walk(q + [(x, y + h)], n) + [(x + w * i / m, y + h) for i in range(1, m + 1)]


def page(bg): s = P.slides.add_slide(P.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb = C(bg); return s
def stair(s, rows, color, size=54):  # 낱말마다 다른 자리: 왼쪽, 오른쪽 끝, 가운데
    for t, x, y, al in rows: text(s, x, y, 5.75, 1, t, size, color, align=al, spc=.01)


# 1. 실적: 점 마흔 개로 찍은 80. 점 하나가 2원
s = page(LILAC); D = .55
top, low = ring(1.95, 1.5, 1.22, 1.36, 9, 90), ring(1.95, 4.46, 1.42, 1.6, 12)
z = ring(5.75, 4.98, 1.75, 2.42, 20)
dots(s, [(x, y, D) for x, y in top + low[1:] + z], NAVY)
print('80을 찍은 점', len(top + low[1:] + z))
stair(s, [('100원을 팔아', 7.4, .6, 'l'), ('80원을', 7.13, 1.75, 'r'), ('남겼다', 8.6, 2.88, 'l')], NAVY)
text(s, 8.65, 5.35, 4.1, .9, ['점 하나가 2원.', '한 해 전에는 스물세 개 반만큼 남겼다.'], 17, NAVY, 'Noto Serif CJK KR', False, gap=1.15)
text(s, 8.65, 6.4, 4.1, .7, ['SK하이닉스 2026년 3분기', '영업이익률 80%, 한 해 전 47%. 회사 잠정 값'], 12, NAVY, gap=1.2, bold=False)

# 2. 설명: 뒤로 갈수록 커지는 점
s = page(OX)
q = two(.6, .75, 2.95, 4.0, 12, 4); z = ring(6.05, 5.0, 1.75, 2.2, 14, -112); al = q + z
dots(s, [(x, y, .12 + .7 * i / (len(al) - 1)) for i, (x, y) in enumerate(al)], CORAL)
stair(s, [('같은 차례로', 7.15, .62, 'r'), ('20배', 8.3, 1.75, 'l'), ('빠르게', 7.15, 2.88, 'r')], CORAL)
text(s, 8.65, 5.0, 4.1, 1.3, ['쥐의 해마 세포는 깊은 잠에서', '달릴 때와 같은 차례로 다시 켜졌다.', '빠르기는 약 20배였다.'], 17, CORAL, 'Noto Serif CJK KR', False, gap=1.15)
text(s, 8.65, 6.4, 4.1, .7, ['Lee·Wilson 2002, 달린 바로 뒤에 든 잠.', '점의 크기는 꾸밈이다'], 12, CORAL, gap=1.2, bold=False)

# 3. 제안: 2.7. 소수점이 가장 큰 점이고 그 안에 단위가 든다
s = page(SKY); D = .74
q = two(.2, .6, 2.85, 4.0, 9, 0) + [(1.55, 4.6), (2.65, 4.6)]; v = walk([(4.6, 2.5), (7.5, 2.5)], 4) + walk([(7.5, 2.5), (5.75, 7.45)], 6)[1:]
dots(s, [(x, y, D) for x, y in q + v], FOREST); dots(s, [(4.15, 6.0, 2.0)], FOREST)
text(s, 3.1, 5.5, 2.1, 1, '분', 54, SKY, align='c')
stair(s, [('버스는 그대로', 8.0, .6, 'l'), ('기다림은', 7.15, 1.75, 'r'), ('짧게', 8.6, 2.88, 'l')], FOREST)
text(s, 8.65, 5.0, 4.1, 1.3, ['한 번 나가서 기다리는 시간이', '10.6분에서 7.9분으로 준다.', '차는 180대 그대로다.'], 17, FOREST, 'Noto Serif CJK KR', False, gap=1.15)
text(s, 8.65, 6.4, 4.1, .7, ['지어낸 예', '한빛시와 모든 숫자는 지어낸 것이다'], 12, FOREST, gap=1.2, bold=False)
P.save('demo.pptx')
