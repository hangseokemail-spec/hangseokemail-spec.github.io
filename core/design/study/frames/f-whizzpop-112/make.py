#!/usr/bin/env python3
"""밤하늘 한 색, 동그라미가 글을 담고 오른쪽 띠는 해 보기: 같은 틀로 석 장. python3 make.py → demo.pptx (좌표는 1920×1080)"""
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE as CT, XL_LABEL_POSITION as LP, XL_MARKER_STYLE as MK
from pptx.enum.shapes import MSO_SHAPE as SH
from pptx.enum.text import PP_ALIGN as AL, MSO_ANCHOR as AN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from lxml import etree

U = 6350
E = lambda v: Emu(int(v * U))
C = lambda h: RGBColor.from_string(h.lstrip('#'))
FACE = {300: 'Pretendard Light', 400: 'Pretendard', 500: 'Pretendard Medium', 600: 'Pretendard SemiBold', 700: 'Pretendard'}


def face(run, px, col, w, sp, fn=None):
    f, fam = run.font, fn or FACE[w]
    f.size, f.color.rgb, f.bold, f.name = Pt(px / 2), C(col), w == 700, fam
    rp = run._r.get_or_add_rPr()
    rp.set('spc', str(int(sp * px * 50)))
    for t in ('a:ea', 'a:cs'):
        e = etree.SubElement(rp, qn(t)); e.set('typeface', fam if t == 'a:cs' or not fn or fn in ('Jua', 'Gaegu') else FACE[w])


def text(s, x, y, w, h, lines, px=24, col='#000000', wt=400, al='l', lh=1.15, sp=-.02, an='t', name=None, f=None):
    """lines: 글, 또는 줄의 목록. 줄은 글이거나 [(글, {px, col, wt}) …]"""
    b = s.shapes.add_textbox(E(x), E(y), E(w), E(h)); t = b.text_frame
    if name: b.name = name
    t.margin_left = t.margin_right = t.margin_top = t.margin_bottom = 0
    t.word_wrap, t.vertical_anchor = True, {'t': AN.TOP, 'm': AN.MIDDLE, 'b': AN.BOTTOM}[an]
    for i, l in enumerate(lines if isinstance(lines, list) else [lines]):
        p = t.paragraphs[0] if i == 0 else t.add_paragraph()
        p.alignment, p.line_spacing = {'l': AL.LEFT, 'c': AL.CENTER, 'r': AL.RIGHT}[al], lh
        for g, o in ([(l, {})] if isinstance(l, str) else l):
            r = p.add_run(); r.text = g
            face(r, o.get('px', px), o.get('col', col), o.get('wt', wt), o.get('sp', sp), o.get('f', f))
    return b


def box(s, x, y, w, h, fill, shape=SH.RECTANGLE, r=0, line=None, lw=2):
    b = s.shapes.add_shape(SH.ROUNDED_RECTANGLE if r else shape, E(x), E(y), E(w), E(h))
    if r: b.adjustments[0] = min(.5, r / min(w, h))
    if fill: b.fill.solid(); b.fill.fore_color.rgb = C(fill)
    else: b.fill.background()
    if line: b.line.color.rgb, b.line.width = C(line), Pt(lw / 2)
    else: b.line.fill.background()
    b._element.remove(b._element.find(qn('p:style')))
    return b


def chart(s, x, y, w, h, cats, vals, top, fmt='General', kind=CT.COLUMN_CLUSTERED, fill='#009746', gap=20, px=24, lab='#ffffff', pos=LP.INSIDE_END, low=0):
    """축과 격자 없는 진짜 차트. 그림 자리가 틀을 꽉 채워 칸 가운데가 x + w*(i+.5)/n 이 된다"""
    d = CategoryChartData(number_format=fmt); d.categories = cats; d.add_series('값', vals)
    c = s.shapes.add_chart(kind, E(x), E(y), E(w), E(h), d).chart
    c.has_legend = c.has_title = False
    c.font.name, c.font.size = 'Pretendard', Pt(px / 2)
    v, a = c.value_axis, c.category_axis
    v.visible = a.visible = v.has_major_gridlines = False
    v.minimum_scale, v.maximum_scale, v.major_unit = low, top, top - low
    pl = c.plots[0]
    if kind == CT.COLUMN_CLUSTERED:
        pl.gap_width = gap
        f = pl.series[0].format.fill; f.solid(); f.fore_color.rgb = C(fill)
    else:
        q = pl.series[0]; q.smooth = False
        q.format.line.color.rgb, q.format.line.width = C(fill), Pt(2.25)
        q.marker.style, q.marker.size = MK.CIRCLE, 8
        q.marker.format.fill.solid(); q.marker.format.fill.fore_color.rgb = C('#ffffff'); q.marker.format.line.color.rgb = C(fill)
    pl.has_data_labels = True; l = pl.data_labels
    l.number_format, l.number_format_is_linked, l.position = fmt, False, pos
    l.font.size, l.font.color.rgb, l.font.name = Pt(px / 2), C(lab), 'Pretendard'
    l._element.find(qn('c:txPr')).find(qn('a:bodyPr')).set('wrap', 'none')
    pa = c._chartSpace.find('.//' + qn('c:plotArea')); old = pa.find(qn('c:layout'))
    if old is not None: pa.remove(old)
    pa.insert(0, etree.fromstring('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))
    return c


# ---- 이 틀만의 것 ---- (글꼴 Jua와 Gaegu는 구글 폰트, OFL. 없으면 Pretendard로 바뀌어 보인다)
import math, random
NIGHT, DEEP, SUN, SKY, RED, TEAL, PEACH, GRAY, GREEN, ORANGE, CREAM = '#0e203d', '#1e356b', '#faf289', '#a9dcf0', '#d4232b', '#21c1d9', '#fcdcc0', '#909acb', '#8fc63f', '#fdb947', '#fff6d8'
WHITE, INK = '#ffffff', '#101c33'
P = Presentation(); P.slide_width, P.slide_height = E(1920), E(1358)
J, G = 'Jua', 'Gaegu'


def ball(s, x, y, r, col, title=None, body=None, tp=46, bp=25, tc=INK, bc=None, dy=0):
    """글을 담는 동그라미. x, y는 가운데"""
    box(s, x - r, y - r, 2 * r, 2 * r, col, SH.OVAL); HIT.append((x, y, r + 14)); w = r * 1.62
    n = len(title or []) * tp * 1.06; m = len(body or []) * bp * 1.34; y0 = y - (n + m + (24 if n and m else 0)) / 2 + dy
    if title: text(s, x - r, y0, 2 * r, n, title, px=tp, col=tc, al='c', lh=1.02, f=J, sp=-.01)
    if body: text(s, x - r, y0 + n + (24 if n else 0), 2 * r, m, body, px=bp, col=bc or tc, wt=500, al='c', lh=1.12)


def free(s, x, y, w, lines, px, col=WHITE, f=None, wt=500, al='c', lh=1.16):
    h = len(lines) * px * 1.3; text(s, x, y, w, h, lines, px=px, col=col, wt=wt, al=al, lh=lh, f=f, sp=-.01)
    for i in range(int(w // 60) + 1): HIT.extend([(x + min(i * 60, w), y + j * 50, 44) for j in range(int(h // 50) + 2)])


def badge(s, x, y, lines, col=TEAL):
    b = box(s, x, y, 116, 108, DEEP, SH.HEXAGON, line=WHITE, lw=2); b.rotation = -5; HIT.append((x + 58, y + 54, 74))
    t = text(s, x, y, 116, 108, lines, px=31, col=col, al='c', an='m', f=G, wt=700, lh=.95); t.rotation = -5


def quiz(s, x, y, q):
    b = box(s, x, y, 262, 190, DEEP, SH.OCTAGON, line='#dfe6f5', lw=2.5); HIT.append((x + 131, y + 95, 150))
    for k, (t, yy) in enumerate((('참?', y + 16), ('거짓?', y + 124))):
        text(s, x + 40, yy, 130, 48, t, px=44, col=TEAL, al='c', f=J); box(s, x + 178, yy + 8, 32, 32, WHITE)
    text(s, x + 10, y + 64, 242, 60, q, px=28, col=ORANGE, al='c', an='m', f=G, wt=700, lh=.95)


def say(s, x, y, w, h, lines, to, px=33):
    """말풍선. to는 꼬리가 닿는 자리"""
    b = box(s, x, y, w, h, WHITE, SH.OVAL_CALLOUT); b.adjustments[0], b.adjustments[1] = (to[0] - x - w / 2) / w, (to[1] - y - h / 2) / h
    HIT.append((x + w / 2, y + h / 2, max(w, h) / 2 + 16)); text(s, x, y, w, h, lines, px=px, col=INK, al='c', an='m', f=G, wt=700, lh=.98)


def pal(s, x, y, k=1, col=GREEN, look=1):
    """안내하는 친구: 콩알 머리에 더듬이 하나"""
    b = lambda dx, dy, w, h, c, sh=SH.OVAL, **o: box(s, x + dx * k, y + dy * k, w * k, h * k, c, sh, **o)
    b(-5, -128, 10, 60, col, SH.RECTANGLE); b(-20, -156, 40, 40, ORANGE)
    b(-62, 40, 124, 150, TEAL, SH.ROUNDED_RECTANGLE); b(-104, 66, 60, 26, col).rotation = 28; b(44, 40 if look > 0 else 66, 72, 26, col).rotation = -34
    b(-84, -84, 168, 150, col); b(-44, -44, 42, 50, WHITE); b(8, -44, 42, 50, WHITE)
    b(-30 + 8 * look, -30, 20, 26, INK); b(22 + 8 * look, -30, 20, 26, INK); b(-26, 20, 54, 24, INK, SH.CHORD).rotation = 0
    HIT.append((x, y + 20 * k, 150 * k))


def stars(s, seed):
    r, made = random.Random(seed), 0
    for _ in range(900):
        x, y = r.uniform(20, 1540), r.uniform(20, 1330); q = r.choice([5, 6, 8, 10, 17, 21])
        if any(math.hypot(x - a, y - b) < c + q + 6 for a, b, c in HIT): continue
        HIT.append((x, y, 46)); made += 1
        c = r.choice(['#ffd9e2', '#cdeaf7', CREAM, WHITE])
        if q > 12: box(s, x - q, y - q, 2 * q, 2 * q, r.choice([CREAM, '#a9dcf0', '#fbe39a']), SH.STAR_6_POINT).rotation = r.uniform(0, 50)
        else: box(s, x - q / 1.4, y - q / 1.4, q * 1.4, q * 1.4, c, SH.OVAL)
        if made > 62: break


def strip(s, col, tc, title, need, do, find, last, tag='#fdd31c'):
    """오른쪽 끝 띠: 읽던 자리 옆에서 바로 해 본다"""
    box(s, 1570, 0, 350, 1358, col); z = box(s, 1556, 20, 400, 132, WHITE); z.rotation = 1.6
    text(s, 1590, 22, 320, 130, title, px=50, col=INK, al='c', an='m', f=J, lh=1)
    b = box(s, 1500, 34, 120, 112, DEEP, SH.HEXAGON, line=WHITE, lw=2.5); t = text(s, 1500, 34, 120, 112, ['해', '보기'], px=36, col='#b9e986', al='c', an='m', f=G, wt=700, lh=.86); t.rotation = b.rotation = -6; HIT.append((1560, 90, 80))
    y = 192; h = 66 + 38 * len(need); z = box(s, 1594, y, 302, h, tag); z.rotation = -1.4
    text(s, 1594, y + 2, 302, 44, '준비물', px=39, col=INK, al='c', f=G, wt=700)
    text(s, 1614, y + 54, 276, 38 * len(need), ['• ' + n for n in need], px=25, col=INK, wt=500, lh=1.2)
    y += h + 34
    for head, items in (('이렇게 해요', do), ('이런 걸 알게 돼요', find)):
        w = 200 if len(head) < 8 else 262; z = box(s, 1745 - w / 2, y, w, 50, tag); z.rotation = -2.5; t = text(s, 1745 - w / 2, y - 6, w, 50, head, px=37, col=INK, al='c', an='m', f=G, wt=700); t.rotation = -2.5
        y += 68
        for i, l in enumerate(items):
            if head[0] == '이' and items is do: text(s, 1592, y, 30, 34, f'{i+1}.', px=26, col=tc, wt=700)
            text(s, 1622 if items is do else 1594, y, 284 if items is do else 302, 34 * len(l), l, px=25, col=tc, wt=500, al='l' if items is do else 'c', lh=1.18); y += 33 * len(l) + 13
        y += 22
    box(s, 1584, y, 322, 1290 - y, WHITE, r=30); text(s, 1584, y, 322, 1290 - y, last, px=34, col=INK, al='c', an='m', f=G, wt=700, lh=1.02)


def page(l, name):
    s = P.slides.add_slide(P.slide_layouts[6]); HIT.clear(); HIT.extend([(60 * i, 1318, 40) for i in range(27)])
    s.background.fill.solid(); s.background.fill.fore_color.rgb = C(NIGHT)
    text(s, 46, 1302, 700, 34, [[(str(l), {}), ('   ' + name, {})]], px=25, col=WHITE, f=J); s._n = l
    return s


def foot(s, r, note, col=WHITE):
    text(s, 1594, 1302, 302, 34, str(r), px=25, col=col, al='r', f=J); text(s, 440, 1306, 1100, 30, note, px=17, col='#b8c4dc', al='r', sp=0)


def orbit(s, pts, col=TEAL):
    b = s.shapes.build_freeform(int(pts[0][0]), int(pts[0][1]), scale=U); b.add_line_segments([(int(x), int(y)) for x, y in pts[1:]], close=False)
    f = b.convert_to_shape(); f._element.remove(f._element.find(qn('p:style'))); f.fill.background(); f.line.color.rgb, f.line.width = C(col), Pt(1.25)


HIT = []
# 1 실적: 동그라미의 넓이가 판 돈의 크기다
s = page(2, '석 달 장사'); K = 17.4
orbit(s, [(x, 1000 - 560 * math.sin((x + 40) / 1650 * math.pi / 2) ** 1.5) for x in range(-20, 1560, 20)])
free(s, 60, 60, 760, ['반도체 회사는', '석 달에 얼마를 팔까?'], 84, f=J, wt=400, lh=1.02)
free(s, 90, 270, 640, ['동그라미의 넓이가 판 돈이에요.', '한 해 사이에 네 배 넘게 커졌어요!'], 31, wt=600)
for x, y, v, q, c in ((170, 880, 24.4, '25년 여름', GRAY), (430, 868, 32.8, '25년 가을', PEACH), (712, 760, 52.6, '26년 겨울', SKY), (1010, 590, 79.3, '26년 봄', ORANGE), (1352, 432, 104.6, '26년 여름', SUN)):
    ball(s, x, y, K * math.sqrt(v), c, [f'{v}조'], [q], tp=round(24 + v * .5), bp=22 + round(v / 20))
badge(s, 810, 296, ['알아', '두기']); free(s, 940, 296, 230, ['1조 원은', '1만 원짜리로', '1억 장이에요'], 26, TEAL, wt=700)
ball(s, 1290, 990, 218, RED, ['100원 팔면', '80원이 남아'], ['만들고 파는 데 든 돈을', '빼고도 이만큼이에요.', '한 해 전에는 47원이었어요'], tp=54, bp=26, tc=WHITE)
quiz(s, 590, 1050, ['마지막에 남은 돈도', '봄보다 늘었다']); free(s, 610, 1246, 230, ['답은 7쪽 아래에'], 20, '#b8c4dc')
pal(s, 172, 1108, .9); say(s, 276, 1010, 270, 150, ['나도 용돈', '장부 쓸래!'], (240, 1096)); stars(s, 4)
strip(s, '#fde006', INK, ['동전 백 개로', '세어 보기'], ['바둑돌이나 동전 100개', '종이 두 장', '연필'], [['종이에 "든 돈"과', '"남은 돈"을 써요.'], ['돌 100개를 판 돈이라', '생각하고 20개를', '"든 돈"에 놓아요.'], ['나머지를 모두 "남은', '돈"에 놓아요.']], [['남은 돈 더미가', '네 배예요. 회사는', '이것을 영업이익이라고 해요.']], ['한 해 전이라면', '돌을 몇 개씩', '놓아야 할까?', '(53개와 47개)'], tag='#ffffff')
foot(s, 3, 'SK하이닉스 분기 매출, 조 원. 회사가 발표한 잠정 값. 여름은 7~9월, 가을은 10~12월, 겨울은 1~3월, 봄은 4~6월이다', INK)

# 2 수면
s = page(4, '밤의 뇌'); orbit(s, [(520 + 620 * math.cos(t / 40), 40 + 560 * math.sin(t / 40)) for t in range(-10, 136)])
ball(s, 300, 330, 252, SUN, ['잠든 뇌는', '뭘 하고 있을까?'], ['낮에 배운 것을 다시 돌려 봐요.', '그래서 똑같은 시간이', '지나도 깨어 있을 때보다', '자고 났을 때 덜 잊어요.'], tp=60, bp=27)
badge(s, 590, 110, ['알아', '두기']); ball(s, 880, 220, 166, ORANGE, ['해마'], ['새 일을 빨리 적고', '잠깐 갖고 있는', '뇌의 한 부분'], tp=52, bp=26)
free(s, 560, 400, 300, ['겉질은 천천히', '적지만 오래', '갖고 있어요'], 30, TEAL, wt=700)
quiz(s, 70, 640, ['자는 동안', '뇌는 푹 쉰다']); free(s, 86, 838, 230, ['답은 7쪽 아래에'], 20, '#b8c4dc')
free(s, 360, 640, 300, ['깊은 잠이', '오면?'], 62, f=J, wt=400, lh=1.02); free(s, 360, 788, 300, ['아주 느린 물결이', '뇌를 훑고 지나가요'], 26)
ball(s, 830, 740, 200, GRAY, ['20배 빠르게'], ['쥐의 해마를 재 보니', '낮에 걸었던 길을', '같은 차례로 다시', '달리고 있었어요'], tp=54, bp=27)
ball(s, 390, 1090, 204, SKY, ['밤의 앞쪽'], ['깊은 잠이 많아요', '느린 물결이 가장 커요', '새벽으로 갈수록 줄어요'], tp=54, bp=28)
free(s, 1090, 90, 420, ['하룻밤은', '몇 토막일까?'], 62, f=J, wt=400, lh=1.02); free(s, 1090, 240, 420, ['얕은 잠, 깊은 잠, 꿈꾸는 잠이', '차례로 오는 한 바퀴를', '밤새 되풀이해요.'], 26)
ball(s, 1180, 470, 112, '#fdd31c', ['96분'], ['한 바퀴의', '가운데값'], tp=46, bp=24); ball(s, 1430, 520, 104, '#ee7a30', ['4~6번'], ['꿈꾸는 잠이', '오는 횟수'], tp=40, bp=23)
ball(s, 1130, 720, 84, RED, ['369명'], ['이 잔 밤을 모아'], tp=36, bp=19, tc=WHITE); ball(s, 1370, 790, 140, '#45c3b4', None, ['네가 어젯밤 꾼', '꿈은 몇 번째', '바퀴였을까?'], bp=28)
HIT.append((1000, 1190, 170)); HIT.append((1170, 1190, 170)); HIT.append((1330, 1190, 170)); b = box(s, 860, 1100, 620, 180, '#d9c58a', SH.OVAL); pal(s, 1010, 1020, .95); pal(s, 1330, 1040, .8, ORANGE, -1)
say(s, 1060, 862, 200, 128, ['쉿, 지금', '적는 중!'], (1040, 985)); say(s, 690, 1000, 190, 120, ['자야', '외우지!'], (924, 1030)); stars(s, 9)
strip(s, RED, WHITE, ['자고 나서', '떠올리기'], ['낱말 카드 스무 장', '연필과 종이', '알람 시계'], [['저녁에 카드 열 장을', '외우고 바로 적어요.'], ['자고 일어나 다시 적어', '맞힌 수를 세요.'], ['다음 날은 아침에', '새로 열 장을 외우고', '저녁에 적어요.']], [['보통은 자고 난 쪽이', '덜 잊어요. 다만 차이는', '크지 않아요.']], ['한 번으로는 몰라요.', '친구 다섯 명과', '함께 해 보고', '모아서 세요!'])
foot(s, 5, '근거: Berres·Erdfelder 2021, Lee·Wilson 2002(쥐), Cajochen 외 2024')

# 3 버스
s = page(6, '버스 길 그리기 (지어낸 예)'); orbit(s, [(x, 640 + 210 * math.sin(x / 235 + .5)) for x in range(-20, 1580, 16)])
free(s, 60, 56, 720, ['버스 길을', '다시 그리면?'], 96, f=J, wt=400, lh=1)
free(s, 90, 286, 600, ['한빛시는 지어낸 도시예요. 굽은 길을 펴서', '버스가 더 자주 오게 해 봤어요.'], 29, wt=600)
ball(s, 330, 620, 214, SUN, ['16분이', '10분 반으로'], ['버스와 버스 사이가', '평균 이만큼 줄어요.', '오래 안 기다려도 돼요'], tp=58, bp=27)
ball(s, 940, 250, 190, SKY, ['180대 그대로'], ['차를 더 사지 않아요.', '한 바퀴가 짧아져서', '같은 차가 더 자주 와요'], tp=48, bp=26)
badge(s, 640, 486, ['왜', '그럴까'], ORANGE); free(s, 770, 470, 290, ['굽은 길을 펴면', '한 바퀴가 203분에서', '135분이 돼요(100번)'], 27, TEAL, wt=700)
ball(s, 850, 800, 160, '#ee7a30', ['38m 더 걷기'], ['정류장 748곳을', '636곳으로 합쳐서', '조금 멀어져요'], tp=43, bp=26)
free(s, 1190, 120, 350, ['그런데', '싫은 사람도 있어!'], 48, f=J, wt=400, lh=1.04); free(s, 1190, 250, 350, ['의견 1,240개를 모아 보니', '까닭이 저마다 달랐어요.', '동그라미 넓이가 의견 수예요.'], 25)
for x, y, n, l, c, t in ((1300, 520, 392, ['자주', '갈아탄다'], RED, WHITE), (1160, 742, 318, ['정류장이', '멀어진다'], '#45c3b4', INK), (1420, 770, 241, ['번호가', '바뀐다'], GRAY, INK), (1220, 962, 173, ['돈이 든다'], '#fdd31c', INK), (1440, 985, 116, ['헷갈린다'], GREEN, INK)):
    ball(s, x, y, 6.5 * math.sqrt(n), c, [f'{n}개'], l, tp=round(20 + n / 16), bp=19 if n < 200 else 24, tc=t)
quiz(s, 70, 900, ['차를 더 사야', '버스가 자주 온다']); free(s, 86, 1098, 230, ['답은 이 쪽 안에!'], 20, '#b8c4dc')
b = box(s, 380, 1110, 720, 176, '#7fb56a', SH.OVAL); HIT.extend([(480, 1200, 130), (640, 1200, 150), (800, 1200, 150), (980, 1200, 130)]); pal(s, 560, 1050, .85, GREEN); pal(s, 900, 1080, .75, ORANGE, -1); say(s, 330, 846, 230, 130, ['갈아타기는', '귀찮은데…'], (510, 990)); say(s, 975, 1010, 225, 112, ['대신 덜', '기다려!'], (960, 1070), 31); stars(s, 15)
strip(s, TEAL, INK, ['우리 동네', '배차 재기'], ['시계', '수첩과 연필', '버스 정류장 한 곳'], [['버스 하나를 골라', '온 때를 적어요.'], ['같은 번호가 또 올', '때까지 기다려 적어요.'], ['세 번 되풀이하고', '사이를 빼서 구해요.']], [['버스 사이가 길수록', '오래 기다려요. 평균은', '사이의 절반쯤이에요.']], ['어른과 함께 가요!', '차도에서 한 걸음', '물러나서', '적어야 해요.'])
foot(s, 7, '3쪽 답 거짓: 93.9조에서 39.8조로 줄었다 · 4쪽 답 거짓: 낮의 일을 되풀이한다 · 이 쪽은 지어낸 예. 도시, 숫자, 의견 모두 지어낸 것', INK)
P.save(__file__.replace('make.py', 'demo.pptx'))
