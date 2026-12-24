#!/usr/bin/env python3
"""막대 하나만 남아 커지고 그 속이 갈라져 이유를 보여 주는 넘김. python3 make.py → demo.pptx"""
import copy, math, os, sys
from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

여기 = os.path.dirname(os.path.abspath(__file__))
글꼴 = 'Pretendard'          # 없는 컴퓨터에서는 '맑은 고딕'으로 바꿔 다시 만든다
W, H = 13.333, 7.5
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
C = 'http://schemas.openxmlformats.org/drawingml/2006/chart'
I = lambda v: Emu(int(round(v * 914400)))
색 = lambda h: RGBColor.from_string(h.lstrip('#'))


# ── 새 자료: 16:9, 테마 글꼴, 쓰지 않는 배치 틀 빼기 ──
def 새자료():
    d = Presentation()
    d.slide_width, d.slide_height = I(W), I(H)
    ls = d.slide_layouts
    for l in [l for l in ls if l.name not in ('Title Only',)]:
        ls.remove(l)
    for 틀 in (d.slide_master, ls[0]):
        for s in list(틀.placeholders):
            t = s.placeholder_format.type
            if 'TITLE' in str(t):
                s.left, s.top, s.width, s.height = I(.7), I(.6), I(11.9), I(1.5)
            elif 'BODY' in str(t):
                s.left, s.top, s.width, s.height = I(.7), I(2.4), I(11.9), I(4.4)
            else:
                s._element.getparent().remove(s._element)
    for r in d.slide_master.part.rels.values():
        if r.reltype.endswith('/theme'):
            t = etree.fromstring(r.target_part.blob)
            for f in t.iter('{%s}majorFont' % A, '{%s}minorFont' % A):
                f.find('{%s}latin' % A).set('typeface', 글꼴)
                f.find('{%s}ea' % A).set('typeface', 글꼴)
            r.target_part._blob = etree.tostring(t, xml_declaration=True, encoding='UTF-8', standalone=True)
    return d


def 새장(d, 바탕):
    s = d.slides.add_slide(d.slide_layouts[0])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = 색(바탕)
    return s


# ── 글. 줄 = [[(글, 크기, 색, 굵게)], …] ──
def 글짜기(tf, 줄들, 정렬='l', 자리='t', 줄높이=1.12):
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE, 'b': MSO_ANCHOR.BOTTOM}[자리]
    for i, 줄 in enumerate(줄들):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {'l': PP_ALIGN.LEFT, 'r': PP_ALIGN.RIGHT, 'c': PP_ALIGN.CENTER}[정렬]
        p.line_spacing = 줄높이
        p.space_before = Pt(0)
        for 글, 크기, 물, 굵게 in 줄:
            r = p.add_run()
            r.text = 글
            f = r.font
            f.size, f.bold, f.name = Pt(크기), 굵게, 글꼴
            f.color.rgb = 색(물)
            rp = r._r.get_or_add_rPr()
            rp.set('lang', 'ko-KR')
            ea = etree.SubElement(rp, qn('a:ea'))
            ea.set('typeface', 글꼴)


def 글상자(s, 이름, x, y, w, h, 줄들, **k):
    b = s.shapes.add_textbox(I(x), I(y), I(w), I(h))
    b.name = 이름
    글짜기(b.text_frame, 줄들, **k)
    return b


def 제목(s, 이름, x, y, w, h, 줄들, **k):
    b = s.shapes.title
    b.name = 이름
    b.left, b.top, b.width, b.height = I(x), I(y), I(w), I(h)
    글짜기(b.text_frame, 줄들, **k)
    bp = b.text_frame._txBody.bodyPr
    for c in list(bp):
        bp.remove(c)
    etree.SubElement(bp, qn('a:noAutofit'))
    # 제목을 맨 앞으로(그리는 차례는 뒤에 만든 것이 위)
    t = b._element.getparent()
    t.remove(b._element)
    t.append(b._element)
    return b


def 네모(s, 이름, x, y, w, h, 물):
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(x), I(y), I(w), I(h))
    r.name = 이름
    r.fill.solid()
    r.fill.fore_color.rgb = 색(물)
    r.line.fill.background()
    st = r._element.find(qn('p:style'))      # 기본 그림자와 테두리를 함께 뺀다
    if st is not None:
        r._element.remove(st)
    return r


# ── 그림. 점으로 짠 다각형 여러 개를 도형 하나(custGeom)로 넣는다 ──
def 타원(cx, cy, rx, ry, n=48, a0=0, a1=360):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + (0 if a1 - a0 == 360 else 1))]


def 고운(점, n=8):
    """점 사이를 매끄러운 곡선으로 채운다(캣멀롬)"""
    q, 끝 = [점[0]] + list(점) + [점[-1]], []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for k in range(n):
            t = k / n
            끝.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return 끝 + [점[-1]]


def 붓(점, 굵기):
    """점을 잇는 띠. 굵기는 숫자나 0~1을 받는 함수. 끝은 둥글다."""
    g = 굵기 if callable(굵기) else (lambda t: 굵기)
    n, 왼, 오른 = len(점), [], []
    for i, (x, y) in enumerate(점):
        a, b = 점[max(0, i - 1)], 점[min(n - 1, i + 1)]
        q = math.atan2(b[1] - a[1], b[0] - a[0])
        w = g(i / (n - 1)) / 2
        왼.append((x - w * math.sin(q), y + w * math.cos(q)))
        오른.append((x + w * math.sin(q), y - w * math.cos(q)))

    def 끝(p, q, w):
        return [(p[0] + w * math.cos(q + math.pi / 2 - math.pi * k / 8), p[1] + w * math.sin(q + math.pi / 2 - math.pi * k / 8)) for k in range(1, 8)]
    a = math.atan2(점[-1][1] - 점[-2][1], 점[-1][0] - 점[-2][0])
    b = math.atan2(점[0][1] - 점[1][1], 점[0][0] - 점[1][0])
    return 왼 + 끝(점[-1], a, g(1) / 2) + 오른[::-1] + 끝(점[0], b, g(0) / 2)


def 테(꼴들):
    X = [x for q in 꼴들 for x, _ in q]
    Y = [y for q in 꼴들 for _, y in q]
    return min(X), min(Y), max(X), max(Y)


def 다각형(s, 이름, 꼴들, 옮김, 물):
    """옮김 = (배율, dx, dy): 그림 좌표 → 인치"""
    k, dx, dy = 옮김
    x0, y0, x1, y1 = 테(꼴들)
    r = 네모(s, 이름, x0 * k + dx, y0 * k + dy, (x1 - x0) * k, (y1 - y0) * k, 물)
    U = 100
    길 = ''
    for q in 꼴들:
        for i, (x, y) in enumerate(q):
            t = 'moveTo' if i == 0 else 'lnTo'
            길 += f'<a:{t}><a:pt x="{round((x-x0)*U)}" y="{round((y-y0)*U)}"/></a:{t}>'
        길 += '<a:close/>'
    g = parse_xml(f'<a:custGeom xmlns:a="{A}"><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
                  f'<a:pathLst><a:path w="{round((x1-x0)*U)}" h="{round((y1-y0)*U)}">{길}</a:path></a:pathLst></a:custGeom>')
    old = r._element.spPr.find(qn('a:prstGeom'))
    old.addprevious(g)
    old.getparent().remove(old)
    return r


def 맞춤(꼴들, x, y, w, h):
    """꼴들을 상자 안에 비율대로 가운데 놓는 옮김"""
    x0, y0, x1, y1 = 테(꼴들)
    k = min(w / (x1 - x0), h / (y1 - y0))
    return k, x + (w - (x1 - x0) * k) / 2 - x0 * k, y + (h - (y1 - y0) * k) / 2 - y0 * k


# ── 넘김과 움직임 ──
def 넘김(s, 모핑=None):
    """모핑 = 걸리는 시간(ms). 없으면 겹쳐 바뀜."""
    ns = f'xmlns:p="{P}" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main"'
    mc = 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'
    if 모핑:
        x = (f'<mc:AlternateContent {mc}><mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
             f'<p:transition {ns} spd="slow" p14:dur="{모핑}"><p159:morph option="byObject"/></p:transition></mc:Choice>'
             f'<mc:Fallback><p:transition xmlns:p="{P}" spd="slow"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')
    else:
        x = (f'<mc:AlternateContent {mc}><mc:Choice xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" Requires="p14">'
             f'<p:transition xmlns:p="{P}" spd="med" p14:dur="500"><p:fade/></p:transition></mc:Choice>'
             f'<mc:Fallback><p:transition xmlns:p="{P}" spd="med"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')
    e = s._element
    앞 = e.find(qn('p:clrMapOvr'))
    if 앞 is None:
        앞 = e.find(qn('p:cSld'))
    앞.addnext(etree.fromstring(x))


def 나타남(s, 차례):
    """차례 = [(도형, '누르면'|'이어서'|'함께', 'fade'|'왼쪽부터'|'아래부터', ms)]. 이어서는 앞의 것이 끝난 뒤 저절로, 함께는 앞의 것과 같이."""
    n = [2]

    def 새():
        n[0] += 1
        return n[0]
    꼴 = {'fade': (10, 0, 'fade'), '왼쪽부터': (22, 8, 'wipe(left)'), '아래부터': (22, 4, 'wipe(down)')}
    # 누름마다 한 묶음. 첫 묶음이 '이어서'면 장이 열리자마자 돈다
    묶음 = []
    for d in 차례:
        if d[1] == '누르면' or not 묶음:
            묶음.append([])
        묶음[-1].append(d)
    겉, 지음 = '', []
    for 무리 in 묶음:
        a = 새()
        속, 때, 앞 = '', 0, 0
        for 도형, 언제, 방식, ms in 무리:
            pid, sub, 거름 = 꼴[방식]
            b, c, e, f = 새(), 새(), 새(), 새()
            마디 = {'누르면': 'clickEffect', '이어서': 'afterEffect', '함께': 'withEffect'}[언제]
            if 언제 != '함께':
                때, 앞 = 때 + 앞, 0
            속 += (f'<p:par><p:cTn id="{b}" fill="hold"><p:stCondLst><p:cond delay="{때}"/></p:stCondLst><p:childTnLst>'
                  f'<p:par><p:cTn id="{c}" presetID="{pid}" presetClass="entr" presetSubtype="{sub}" fill="hold" grpId="0" nodeType="{마디}">'
                  f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                  f'<p:set><p:cBhvr><p:cTn id="{e}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
                  f'<p:tgtEl><p:spTgt spid="{도형.shape_id}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
                  f'<p:to><p:strVal val="visible"/></p:to></p:set>'
                  f'<p:animEffect transition="in" filter="{거름}"><p:cBhvr><p:cTn id="{f}" dur="{ms}"/><p:tgtEl><p:spTgt spid="{도형.shape_id}"/></p:tgtEl></p:cBhvr></p:animEffect>'
                  f'</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')
            앞 = max(앞, ms)
            지음.append(도형)
        저절로 = '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>' if 무리[0][1] == '이어서' else ''
        겉 += (f'<p:par><p:cTn id="{a}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>{저절로}</p:stCondLst>'
              f'<p:childTnLst>{속}</p:childTnLst></p:cTn></p:par>')
    bld = ''
    for d in 지음:
        if d.has_chart if hasattr(d, 'has_chart') else False:
            bld += f'<p:bldGraphic spid="{d.shape_id}" grpId="0"><p:bldAsOne/></p:bldGraphic>'
        else:
            bld += f'<p:bldP spid="{d.shape_id}" grpId="0"/>'
    x = (f'<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
         f'<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>{겉}</p:childTnLst></p:cTn>'
         f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
         f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
         f'</p:childTnLst></p:cTn></p:par></p:tnLst><p:bldLst>{bld}</p:bldLst></p:timing>')
    s._element.append(etree.fromstring(x))


# ── 차트 손보기: 안쪽 그림 자리를 못 박아 막대 자리를 셈할 수 있게 ──
def 그림자리(ch, x, y, w, h):
    pa = ch._chartSpace.chart.plotArea
    for l in pa.findall(qn('c:layout')):
        pa.remove(l)
    pa.insert(0, parse_xml(
        f'<c:layout xmlns:c="{C}"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/>'
        f'<c:x val="{x:.6f}"/><c:y val="{y:.6f}"/><c:w val="{w:.6f}"/><c:h val="{h:.6f}"/></c:manualLayout></c:layout>'))


def 글꼴넣기(font, 크기, 물, 굵게=False):
    font.size, font.bold, font.name = Pt(크기), 굵게, 글꼴
    font.color.rgb = 색(물)
    rp = font._rPr
    if rp.find(qn('a:ea')) is None:
        ea = parse_xml(f'<a:ea xmlns:a="{A}" typeface="{글꼴}"/>')
        rp.find(qn('a:latin')).addnext(ea)


# ── 스스로 검사: id 겹침, 가리키는 도형, 차례, 모핑 짝 ──
def 검사(길, 폭넘침=True):
    d, 탈 = Presentation(길), []
    차례 = ['cSld', 'clrMapOvr', 'transition', 'timing', 'extLst']
    앞이름 = set()
    for n, s in enumerate(d.slides, 1):
        ids = [e.get('id') for e in s._element.iter(qn('p:cNvPr'))]
        if len(ids) != len(set(ids)):
            탈.append(f'{n}장 도형 id 겹침')
        t = [e.get('id') for e in s._element.iter(qn('p:cTn'))]
        if len(t) != len(set(t)):
            탈.append(f'{n}장 시간 id 겹침')
        for e in s._element.iter(qn('p:spTgt'), qn('p:bldP'), qn('p:bldGraphic')):
            if e.get('spid') not in ids:
                탈.append(f'{n}장 없는 도형 {e.get("spid")}을 가리킴')
        k = [etree.QName(e).localname.replace('AlternateContent', 'transition') for e in s._element]
        if k != sorted(k, key=차례.index):
            탈.append(f'{n}장 차례 틀림 {k}')
        이름 = [x.name for x in s.shapes if x.name.startswith('!!')]
        if len(이름) != len(set(이름)):
            탈.append(f'{n}장 !!이름 겹침')
        if b'morph option' in etree.tostring(s._element):
            홀 = [x for x in 이름 if x not in 앞이름]
            if 홀 or not 이름:
                탈.append(f'{n}장 짝 없는 이름 {홀}')
        앞이름 = set(이름)
        for x in s.shapes:
            if x.has_text_frame:
                for p in x.text_frame.paragraphs:
                    for r in p.runs:
                        if r.font.size and r.font.size.pt < 24:
                            탈.append(f'{n}장 24pt보다 작은 글: {r.text}')
            if not x.name.startswith('!!그림') and (x.left < -9 or x.top < -9 or x.left + x.width > d.slide_width + 9 or x.top + x.height > d.slide_height + 9):
                탈.append(f'{n}장 밖으로 나감: {x.name}')
    print('검사:', '문제 0' if not 탈 else 탈, f'({len(d.slides)}장)')
    return 탈


# ── 내용. 여기만 고치면 다른 자료가 된다. 값은 큰 것부터, 고른 것이 맨 앞 ──
묶음들 = [
    dict(그림='컵', 바탕='#3A1D14', 글='#FFE9DE', 옅은='#7A4A3A', 막대='#FFB3C7', 먹='#3A1D14', 속색=['#FFC9D7', '#FF96B1', '#F2648A'],
         단위='도', 값=[('머그컵', 36), ('종이컵', 25), ('뚜껑 덮은 컵', 16), ('보온병', 5)],
         하나='머그컵이 가장 많이 식었다', 풀이='뜨거운 코코아를 20분 둔 뒤\n떨어진 온도 (지어낸 값)',
         둘='36도는\n어디로\n갔을까?', 둘풀이='80도로 따른 코코아가\n44도가 됐다',
         속=[(20, '절반 넘게\n김으로 날아갔다', '뚜껑을 덮은 컵은 16도만 식었다.\n막은 김이 20도를 지킨 셈이다.'),
            (10, '옆으로 10도', '수건을 두르자 그만큼 덜 식었다.'), (6, '바닥으로 6도', '받침을 깔자 그만큼 덜 식었다.')]),
    dict(그림='우산', 가름='기둥', 바탕='#D3E6EC', 글='#0B1D6B', 옅은='#9FC0CC', 막대='#1238D6', 먹='#FFFFFF', 속색=['#1238D6', '#3F66F0', '#0B1D6B'],
         단위='억', 값=[('장우산', 62), ('접는 우산', 39), ('양산', 24), ('우비', 13)],
         하나='장우산이 가장 많이 팔렸다', 풀이='맑은날우산(지어낸 회사)의\n지난해 매출, 억 원',
         둘='62억 원은\n어디서\n왔을까?', 둘풀이='한 해 전 28억 원의\n두 배가 넘는다',
         속=[(34, '절반 넘게\n장맛비가 팔았다', '비 온 날 마흔하루의 매출만\n더한 값이다.'),
            (18, '둘이 쓰는 큰 우산', '맑은 날에도 꾸준히 나갔다.'), (10, '이름 새긴 손잡이', '선물로 사 간 우산만 셌다.')]),
    dict(그림='연못', 가름='켜', 바탕='#FFDC5E', 글='#063C46', 옅은='#D9AE22', 막대='#00808C', 먹='#FFFFFF', 속색=['#12909A', '#00707C', '#064B57'],
         단위='마리', 값=[('6월', 48), ('7월', 31), ('8월', 19), ('9월', 11)],
         하나='연못은 6월에 가장 붐볐다', 풀이='학교 연못에서 한 시간 동안\n센 동물 수 (지어낸 값)',
         둘='48마리는\n어디에\n있었을까?', 둘풀이='같은 자리에서 7월에는\n31마리를 셌다',
         속=[(26, '절반 넘게\n물 위에 떠 있었다', '소금쟁이다. 장마 전이라\n물이 잔잔했다.'),
            (14, '물속에는 올챙이', '뒷다리가 나오기 전이다.'), (8, '바닥에는 또아리물달팽이', '돌을 하나씩 뒤집어 찾았다.')]),
]
# 짜임(인치): 차트의 바닥줄, 가장 큰 막대의 키, 한 칸의 폭
바닥, 키, 왼쪽, 칸, 막대폭 = 6.62, 5.9, .62, 3.2, 2.5
큰판, 속판, 틈 = 7.3, 6.1, .09


# ── 그림: 이유 셋이 그대로 그림의 세 부분이다. [(부분, 색, 꼴들)] ──
def 그림들(이름):
    굽이 = lambda x, y0, y1, a, w: 붓([(x + a * math.sin((y0 - y) / (y0 - y1) * 6.6), y) for y in [y0 + (y1 - y0) * i / 40 for i in range(41)]], lambda t: w * (1 - .55 * abs(2 * t - 1) ** 2))
    if 이름 == '컵':
        컵 = [(70, 190), (330, 190), (300, 452), (296, 462), (286, 468), (114, 468), (104, 462), (100, 452)]
        속 = [(88, 236), (312, 236), (290, 438), (284, 448), (276, 450), (124, 450), (116, 448), (110, 438)]
        손잡이 = 붓(고운([(322, 240), (360, 238), (390, 258), (398, 300), (386, 346), (352, 372), (308, 378)]), 22)
        return [(1, '#FFFFFF', [굽이(130, 160, 0, 15, 24), 굽이(200, 160, -34, 15, 24), 굽이(270, 160, 0, 15, 24)]),
                (2, '#FFF4F0', [손잡이]), (2, '#FFF4F0', [컵]), (2, '#5A2A1B', [속]), (2, '#8A4A32', [타원(200, 238, 112, 13)]),
                (3, '#3A1D14', [[(-10, 476), (410, 476), (410, 502), (-10, 502)], [(24, 502), (52, 502), (46, 566), (30, 566)], [(348, 502), (376, 502), (370, 566), (354, 566)]])]
    if 이름 == '우산':
        방울 = lambda x, y, r: [(x, y - 2.5 * r)] + 타원(x, y, r, r, 24, -28, 208)
        비 = [방울(x, y, 13) for x, y in ((40, 40), (125, 78), (205, 34), (290, 80), (368, 44), (72, 128), (338, 134))]
        def 폭(i, j):   # 우산 천 한 폭
            가 = lambda u: (200 + 190 * u, 300)
            위 = [(200 + 190 * u * math.sin(q * math.pi / 2), 300 - 160 * math.cos(q * math.pi / 2)) for u, qs in ((i, [k / 16 for k in range(17)]),) for q in qs]
            아래 = [(200 + 190 * (i + (j - i) * k / 16), 300 - 17 * math.sin(math.pi * k / 16)) for k in range(1, 16)]
            도로 = [(200 + 190 * j * math.sin(q * math.pi / 2), 300 - 160 * math.cos(q * math.pi / 2)) for q in [k / 16 for k in range(16, -1, -1)]]
            return 위 + 아래 + 도로
        손 = [(200, 318), (200, 440)] + [(200 + 32 - 32 * math.cos(math.radians(a)), 440 + 32 * math.sin(math.radians(a))) for a in range(12, 181, 12)]
        return [(1, '#BFE4FF', 비), (2, '#FFD93B', [폭(-1, -.55), 폭(-.12, .34), 폭(.72, 1)]), (2, '#FFF3B8', [폭(-.55, -.12), 폭(.34, .72)]),
                (2, '#FFD93B', [붓([(200, 122), (200, 146)], 10)]), (3, '#FFFFFF', [붓(손, 15)])]
    # 연못
    다리 = []
    for z in (-1, 1):
        다리 += [붓([(200, 62), (200 + z * 60, 34), (200 + z * 128, 66)], 13), 붓([(196, 70), (196 + z * 76, 84), (196 + z * 150, 126)], 13),
               붓([(206, 56), (206 + z * 34, 30), (206 + z * 62, 14)], 13)]
    물결 = [타원(x, y, 30, 5.5) for x, y in ((72, 68), (328, 68), (46, 130), (346, 130))]
    def 올챙이(x, y, k, z):
        꼬리 = 붓([(x + z * k * (18 + t * 78), y + k * 11 * math.sin(t * 6.3)) for t in [i / 24 for i in range(25)]], lambda t: k * (26 * (1 - t) + 3))
        return [타원(x, y, 30 * k, 23 * k), 꼬리]
    소용돌이 = 붓([(222 + (8 + a / 15.5) * math.cos(math.radians(a)), 420 + (8 + a / 15.5) * math.sin(math.radians(a))) for a in range(0, 760, 14)], 9)
    몸 = 붓(고운([(120, 474), (136, 482), (200, 485), (270, 484), (318, 480)]), lambda t: 14 + 14 * math.sin(math.pi * min(1, t * 1.15)))
    떼 = [올챙이(96, 232, 1.15, 1), 올챙이(300, 208, .85, 1), 올챙이(270, 306, 1.2, 1)]
    return [(1, '#8FE0E2', 물결), (1, '#FFDC5E', 다리),
            (1, '#FFDC5E', [붓([(200, 14 + 5 * i) for i in range(22)], lambda t: 16 + 20 * math.sin(math.pi * t))]),
            (2, '#032A33', [q[1] for q in 떼]), (2, '#032A33', [q[0] for q in 떼]),
            (2, '#FFFFFF', [타원(x, y, r, r) for x, y, r in ((80, 225, 6), (288, 203, 5), (253, 299, 6))]),
            (3, '#FFDC5E', [몸, 붓([(124, 466), (106, 436)], 7), 붓([(138, 468), (134, 436)], 7)]), (3, '#FFDC5E', [타원(222, 420, 62, 60)]), (3, '#064B57', [소용돌이])]


def 그림놓기(s, 이름, 자리):
    """자리 = 상자 하나(온 그림) 또는 부분마다 상자 셋"""
    부분들 = 그림들(이름)
    온 = [q for _, _, qs in 부분들 for q in qs]
    for i, (n, 물, qs) in enumerate(부분들):
        기준 = 온 if isinstance(자리, tuple) else [q for m, _, r in 부분들 if m == n for q in r]
        다각형(s, f'!!그림{i + 1}', qs, 맞춤(기준, *(자리 if isinstance(자리, tuple) else 자리[n - 1])), 물)


def 큰수(s, b, x, y, w, h, 크기, 물):
    return 글상자(s, '!!큰 수', x, y, w, h, [[(str(b['값'][0][1]), 크기, 물, True), (b['단위'], round(크기 * .46), 물, True)]], 줄높이=.9, 자리='b')


def 전체(d, b):
    s = 새장(d, b['바탕'])
    값 = b['값']
    n, 최대 = len(값), 값[0][1]
    cd = CategoryChartData()
    cd.categories = [k for k, _ in 값]
    cd.add_series(b['풀이'].replace('\n', ' '), [v for _, v in 값])
    위 = 바닥 - 키
    fx, fy, fw, fh = 왼쪽 - (칸 - 막대폭) / 2, .4, 칸 * n, H - .45
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(fx), I(fy), I(fw), I(fh), cd)
    gf.name = '막대 차트'
    ch = gf.chart
    ch.has_legend = ch.has_title = False
    ch.font.name = 글꼴
    그림자리(ch, 0, (위 - fy) / fh, 1, 키 / fh)
    va, ca = ch.value_axis, ch.category_axis
    va.minimum_scale, va.maximum_scale, va.visible, va.has_major_gridlines = 0, 최대, False, False
    ca.format.line.fill.background()
    ca.has_major_gridlines = False
    글꼴넣기(ca.tick_labels.font, 28, b['글'], True)
    pl = ch.plots[0]
    pl.gap_width = round((칸 / 막대폭 - 1) * 100)
    pl.vary_by_categories = False
    se = pl.series[0]
    se.format.fill.solid()
    se.format.fill.fore_color.rgb = 색(b['옅은'])
    p0 = se.points[0].format.fill
    p0.solid()
    p0.fore_color.rgb = 색(b['막대'])
    pl.has_data_labels = True
    dl = pl.data_labels
    dl.show_value = True
    dl.number_format, dl.number_format_is_linked = '0', False
    글꼴넣기(dl.font, 36, b['글'], True)
    from pptx.enum.chart import XL_LABEL_POSITION
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    # 고른 막대의 숫자는 모핑할 글상자가 맡는다
    dLbls = pl._element.find(qn('c:dLbls'))
    dLbls.insert(0, parse_xml(f'<c:dLbl xmlns:c="{C}"><c:idx val="0"/><c:delete val="1"/></c:dLbl>'))
    ser = se._element
    옛 = ser.find(qn('c:dLbls'))
    if 옛 is None:                       # 줄(계열)에도 같은 것을 두어야 하나만 지워진다
        c = copy.deepcopy(dLbls)
        ser.find(qn('c:cat')).addprevious(c)
    폭 = 칸 / (1 + pl.gap_width / 100)
    x = fx + (칸 - 폭) / 2
    # 고른 막대 위에 겹쳐 둔 세 겹. 아래 줄은 같고 키만 달라 이음매가 없다
    남은 = 최대
    for i, (v, _, _) in enumerate(b['속']):
        네모(s, f'!!속{i + 1}', x, 바닥 - 키 * 남은 / 최대, 폭, 키 * 남은 / 최대, b['막대'])
        남은 -= v
    그림놓기(s, b['그림'], (x + .3, 바닥 - 2.75, 폭 - .6, 2.4))
    큰수(s, b, x + .22, 위 + .12, 폭 - .25, 1.05, 64, b['먹'])
    제목(s, '제목', 6.7, .62, 6.3, .8, [[(b['하나'], 40, b['글'], True)]])
    글상자(s, '풀이', 6.7, 1.5, 6.1, 1.0, [[(z, 24, b['글'], False)] for z in b['풀이'].split('\n')], 줄높이=1.2)
    넘김(s)
    return x, 폭


def 하나(d, b):
    s = 새장(d, b['바탕'])
    남은 = 최대 = b['값'][0][1]
    for i, (v, _, _) in enumerate(b['속']):
        네모(s, f'!!속{i + 1}', 0, H - H * 남은 / 최대, 큰판, H * 남은 / 최대, b['막대'])
        남은 -= v
    그림놓기(s, b['그림'], (1.6, 3.0, 큰판 - 3.2, 4.2))
    큰수(s, b, .62, .2, 큰판 - .7, 2.75, 190, b['먹'])
    말 = 제목(s, '제목', 큰판 + .6, 1.1, W - 큰판 - .9, 3.35, [[(z, 66, b['글'], True)] for z in b['둘'].split('\n')], 줄높이=1.08)
    풀 = 글상자(s, '풀이', 큰판 + .6, 5.05, W - 큰판 - .9, 1.2, [[(z, 30, b['글'], False)] for z in b['둘풀이'].split('\n')], 줄높이=1.2)
    넘김(s, 1200)
    나타남(s, [(말, '이어서', 'fade', 300), (풀, '이어서', 'fade', 300)])   # 글은 막대가 다 큰 뒤에 나와 앞 장 글과 겹치지 않는다


def 갈라짐(d, b):
    """가름: 없으면 왼쪽 판이 위아래로, '기둥'이면 옆으로 나란히(차례가 없는 몫), '켜'면 화면 끝까지 층층이(위아래가 진짜 있는 것).
    셋 다 네모의 크기가 값과 같은 비율이고 !!이름의 짝도 같다."""
    if b.get('가름') == '기둥':
        return 기둥가름(d, b)
    켜 = b.get('가름') == '켜'
    s = 새장(d, b['바탕'])
    합, 쓸 = b['값'][0][1], H - 틈 * 2
    글물 = b['먹'] if 켜 else b['글']
    assert sum(v for v, _, _ in b['속']) == 합, '속의 합이 막대와 다르다'
    y, 자리, 칸들 = 0, [], []
    for i, (v, _, _) in enumerate(b['속']):
        h = 쓸 * v / 합
        네모(s, f'!!속{i + 1}', 0, y, W if 켜 else 속판, h, b['속색'][i])
        칸들.append((y, h))
        여 = min(.28, h * .12)
        자리.append((2.75, y + 여, 속판 - 3.1, h - 여 * 2) if i else (3.35, y + .55, 속판 - 3.85, h - 1.1))
        y += h + 틈
    그림놓기(s, b['그림'], 자리)
    차례 = []
    for i, (v, 말, 근거) in enumerate(b['속']):
        y, h = 칸들[i]
        크 = (120, 72, 54)[i]
        밝 = '#FFFFFF' if b['먹'] == '#FFFFFF' else b['먹']
        수 = 글상자(s, f'값{i + 1}', .62, y, 2.6, h, [[(str(v), 크, 밝, True)]], 자리='m', 줄높이=.95)
        tx, tw = 속판 + .6, W - 속판 - .95
        if i == 0:
            말 = 제목(s, '제목', tx, .55, tw, 1.75, [[(z, 48, 글물, True)] for z in 말.split('\n')], 줄높이=1.05)
            근 = 글상자(s, '근거1', tx, 2.45, tw, 1.0, [[(z, 26, 글물, False)] for z in 근거.split('\n')], 줄높이=1.15)
            차례 += [(수, '이어서', 'fade', 250), (말, '이어서', 'fade', 300), (근, '이어서', 'fade', 300)]
        else:
            까 = 글상자(s, f'이유{i + 1}', tx, y - (0 if 켜 else .16 if i == 2 else .06), tw, h, [[(말, 32, 글물, True)], [(근거, 25, 글물, False)]], 자리='m', 줄높이=1.0)
            차례 += [(수, '누르면', 'fade', 200), (까, '이어서', 'fade', 300)]
    넘김(s, 1000)
    나타남(s, 차례)


def 기둥가름(d, b):
    s = 새장(d, b['바탕'])
    합, 쓸, 키 = b['값'][0][1], W - 틈 * 2, 3.95
    assert sum(v for v, _, _ in b['속']) == 합, '속의 합이 막대와 다르다'
    x, 자리, 칸들 = 0, [], []
    for i, (v, _, _) in enumerate(b['속']):
        w = 쓸 * v / 합
        네모(s, f'!!속{i + 1}', x, 0, w, 키, b['속색'][i])
        칸들.append((x, w))
        자리.append((x + .3, 1.6, w - .6, 키 - 1.9) if i else (3.5, .55, w - 3.9, 키 - 1.1))
        x += w + 틈
    그림놓기(s, b['그림'], 자리)
    차례 = []
    for i, (v, 말, 근거) in enumerate(b['속']):
        x, w = 칸들[i]
        안 = x + (.62, .3, .22)[i]
        수 = 글상자(s, f'값{i + 1}', 안, .3, w - .4, 키 - .6 if i == 0 else 1.2, [[(str(v), (120, 72, 54)[i], b['먹'], True)]], 자리='m', 줄높이=.95)
        if i == 0:
            말 = 제목(s, '제목', 안, 키 + .32, w - .7, 1.6, [[(z, 48, b['글'], True)] for z in 말.split('\n')], 줄높이=1.05)
            근 = 글상자(s, '근거1', 안, 키 + 2.12, w - .7, 1.0, [[(z, 26, b['글'], False)] for z in 근거.split('\n')], 줄높이=1.15)
            차례 += [(수, '이어서', 'fade', 250), (말, '이어서', 'fade', 300), (근, '이어서', 'fade', 300)]
        else:
            까 = 글상자(s, f'이유{i + 1}', 안, 키 + .42, w - .4, 2.7, [[(말, 32 if i == 1 else 28, b['글'], True)], [(근거, 25 if i == 1 else 24, b['글'], False)]], 줄높이=1.1)
            차례 += [(수, '누르면', 'fade', 200), (까, '이어서', 'fade', 300)]
    넘김(s, 1000)
    나타남(s, 차례)


def 만들기(길):
    d = 새자료()
    for b in 묶음들:
        x, 폭 = 전체(d, b)
        # 커지는 네모가 언제나 원래 막대를 덮어야 흐려지는 차트의 막대가 비치지 않는다
        assert 0 <= x and x + 폭 <= 큰판
        하나(d, b)
        갈라짐(d, b)
    d.core_properties.title = '막대 하나만 남아 속이 갈라지는 넘김'
    d.core_properties.author = ''
    d.save(길)


if __name__ == '__main__':
    길 = sys.argv[1] if len(sys.argv) > 1 else os.path.join(여기, 'demo.pptx')
    만들기(길)
    sys.exit(1 if 검사(길) else 0)
