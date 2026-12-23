"""더 소셜 허브 틀: 화면 끝까지 넘치는 진짜 원그래프 하나와 그 가운데의 열두 잎 도장.
각도가 곧 숫자다. 원그래프는 화면보다 크게 놓아 네 변에서 잘리고, 글은 부채꼴 하나 안에만 놓인다."""
import math
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.util import Emu, Inches, Pt

W, H = 13.333, 7.5
C = lambda h: RGBColor.from_string(h.lstrip('#').upper())
P = Presentation(); P.slide_width, P.slide_height = Inches(W), Inches(H)


def text(s, x, y, w, h, lines, size, color, face='Pretendard SemiBold', gap=1.0, spc=-0.03, align='l', anchor='t', rot=0):
    b = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); f = b.text_frame
    f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0; f.word_wrap = True
    f.vertical_anchor = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE, 'b': MSO_ANCHOR.BOTTOM}[anchor]; b.rotation = rot
    for i, t in enumerate(lines if isinstance(lines, list) else [lines]):
        p = f.paragraphs[0] if i == 0 else f.add_paragraph()
        p.alignment = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}[align]; p.line_spacing = gap
        r = p.add_run(); r.text = t; r.font.size = Pt(size); r.font.color.rgb = C(color); r.font.name = face
        r.font.bold = True if face == 'Pretendard' and size > 60 else None
        rp = r._r.get_or_add_rPr(); rp.set('spc', str(int(size * spc * 100)))
        rp.append(parse_xml(f'<a:ea xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" typeface="{face}"/>'))
    return b


def dial(s, cx, cy, start, parts):
    """parts = [(이름, 값, 색)], start = 첫 조각이 시작하는 각(12시 기준, 시계 방향). 화면 네 모서리까지 닿는 반지름으로"""
    r = max(math.hypot(cx - x, cy - y) for x in (0, W) for y in (0, H)) + .25
    d = CategoryChartData(); d.categories = [p[0] for p in parts]; d.add_series('몫', [p[1] for p in parts])
    g = s.shapes.add_chart(XL_CHART_TYPE.PIE, Inches(cx - r), Inches(cy - r), Inches(2 * r), Inches(2 * r), d); c = g.chart
    c.has_legend = False; c.has_title = False; g.name = '넘치는 원그래프'
    for i, p in enumerate(parts):
        f = c.plots[0].series[0].points[i].format; f.fill.solid(); f.fill.fore_color.rgb = C(p[2]); f.line.fill.background()
    ns = 'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"'
    pie = c._chartSpace.find('.//{*}pieChart')
    for e in pie.findall('{*}firstSliceAng'): pie.remove(e)
    pie.append(parse_xml(f'<c:firstSliceAng {ns} val="{int(start) % 360}"/>'))
    pa = c._chartSpace.find('.//{*}plotArea')
    for e in pa.findall('{*}layout'): pa.remove(e)
    pa.insert(0, parse_xml(f'<c:layout {ns}><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/>'
                           '<c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))


def seal(s, cx, cy, r, lines, size, fill='#FFFFFF', ink='#252122'):
    """잎 열둘. 골의 깊이는 반지름의 11%(원본 포스터에서 잰 값 10% 안팎)"""
    pts = []
    for i in range(12):
        for j in range(8):
            u = j / 8; k = r * (.89 + .11 * math.sqrt(1 - (2 * u - 1) ** 2)); t = (i + u) * math.pi / 6
            pts.append((cx + k * math.sin(t), cy - k * math.cos(t)))
    b = s.shapes.build_freeform(int(pts[0][0] * 914400), int(pts[0][1] * 914400), scale=1.0)
    b.add_line_segments([(int(x * 914400), int(y * 914400)) for x, y in pts[1:]], close=True)
    o = b.convert_to_shape(); o.fill.solid(); o.fill.fore_color.rgb = C(fill); o.line.fill.background(); o._element.remove(o._element.find('{*}style')); o.name = '열두 잎 도장'
    text(s, cx - r, cy - r, 2 * r, 2 * r, lines, size, ink, 'Pretendard SemiBold', .95, -.02, 'c', 'm')


def page(): return P.slides.add_slide(P.slide_layouts[6])


INK, LIME, GREEN, DARK = '#252122', '#E8EB78', '#267300', '#003308'
SKY, NAVY, PINK, RED, BLUE, SAND, WINE = '#97B7E0', '#002B5F', '#FECDD4', '#FA3F3E', '#3970DC', '#F2CCA1', '#891638'

# 1. 실적: 매출 전체가 한 바퀴. 47%까지가 1년 전, 그다음 33%p가 새로 는 몫, 나머지가 비용
s = page(); cx, cy = 8.35, 5.0
dial(s, cx, cy, 206, [('1년 전에도 남기던 몫', 47, LIME), ('1년 새 더 남긴 몫', 33, GREEN), ('비용', 20, DARK)])
text(s, .6, .55, 7.4, 3.6, ['100원을 팔아', '80원을 남겼다.'], 66, INK)
text(s, .6, 5.75, 4.6, 1.2, ['1년 전에 남기던 47원이 연두,', '새로 더해진 33원이 초록이다.'], 19, INK, 'Pretendard Medium', 1.2, -.02)
text(s, 9.75, 1.05, 3.1, 1.3, '+33원', 60, LIME)
text(s, 9.75, 2.15, 3.0, .9, ['1년 새 더 남긴 몫.', '영업이익률 47% → 80%'], 17, '#FFFFFF', 'Pretendard Medium', 1.2, -.02)
text(s, 7.2, 6.45, 2.3, .8, ['비용 20원', '21.3조 원'], 17, '#FFFFFF', 'Pretendard SemiBold', 1.15, -.02, 'c')
text(s, 9.9, 6.72, 3.0, .5, ['SK하이닉스 2026년 3분기 보도자료,', '잠정 값. 비용은 매출에서 뺀 계산값'], 10.5, '#FFFFFF', 'Pretendard', 1.15, 0, 'r')
seal(s, cx, cy, 1.02, ['매출', '104.6조'], 21)

# 2. 설명: 하룻밤이 한 바퀴. 이야기의 주인공(깊은 잠)이 가장 큰 글을 갖는다
s = page(); cx, cy = 4.6, 2.85
dial(s, cx, cy, 90, [('깊은 잠', 23, NAVY), ('꿈꾸는 잠', 24, RED), ('얕은 잠', 53, SKY)])
text(s, 6.0, 3.5, 7.0, 2.4, ['깊은 잠에서', '낮일이 다시 켜진다.'], 58, '#FFFFFF')
text(s, 6.05, 5.62, 6.2, 1.3, ['쥐의 해마 세포는 달릴 때와 같은 차례로, 약 20배 빠르게', '다시 켜졌다. 하룻밤의 13~28%인 이 시간에 기억이', '겉질에 자리 잡는다고 본다.'], 17, SKY, 'Pretendard Medium', 1.25, -.02)
text(s, .6, .55, 3.4, .5, '얕은 잠', 30, NAVY); text(s, .6, 1.08, 3.4, .5, '45~60%', 18, NAVY, 'Pretendard Medium')
text(s, .6, 5.6, 3.0, .5, '꿈꾸는 잠', 30, '#FFFFFF'); text(s, .6, 6.13, 3.4, .5, '19~25%', 18, '#FFFFFF', 'Pretendard Medium')
text(s, 6.7, .62, 6.05, .9, ['각도는 범위 안의 한 예. 단계별 몫은 나이와 잔 시간에 따라 다르다.', '되풀이: Lee·Wilson 2002(쥐). 단계: Kishi 외 2017, Garg 외 2026'], 10.5, NAVY, 'Pretendard', 1.25, 0, 'r')
seal(s, cx, cy, 1.02, ['하룻밤'], 24)

# 3. 제안: 한 바퀴가 60분. 조각의 폭이 기다리는 시간이다
s = page(); cx, cy = 3.3, 5.75
dial(s, cx, cy, 0, [('개편 뒤 기다림', 7.9, LIME), ('줄어드는 기다림', 2.7, '#FE872C'), ('나머지', 49.4, WINE)])
text(s, 4.15, .55, 6.0, 1.7, '7.9분', 96, INK)
text(s, 4.2, 2.2, 3.2, .8, ['개편 뒤 한 번 나가서', '기다리는 시간의 합'], 16, INK, 'Pretendard Medium', 1.2, -.02)
a = math.radians(55.5); L = 6.4; t = 6.35  # 줄어드는 조각 안, 두 선의 가운데를 따라 눕힌 글
mx, my = cx + math.sin(a) * t, cy - math.cos(a) * t
text(s, mx - L / 2, my - .45, L, .9, '2.7분 덜 기다린다', 40, INK, align='r', anchor='m', rot=-34.5)
text(s, 6.0, 4.72, 6.75, 1.9, ['버스는 180대 그대로,', '기다림만 줄인다.'], 50, '#FFFFFF', align='r')
text(s, 5.4, 6.5, 7.35, .6, ['지금은 10.6분. 노선 24개를 20개로 곧게 펴서 같은 버스가 더 자주 온다.', '지어낸 예: 한빛시와 모든 숫자는 지어낸 것이다.'], 13, PINK, 'Pretendard Medium', 1.3, -.01, 'r')
seal(s, cx, cy, 1.02, ['60분'], 27)

P.save('demo.pptx')
